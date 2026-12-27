"""Typed record kinds, indexed dependencies and optimistic writes."""

from datetime import date
from decimal import Decimal
import re, secrets
from vault import check, raw, seal, unpack

FIN = {"accounts", "tx", "categories", "matches"}
# field codes: text, date, euro cents, number, boolean, relation, list of relations
SCHEMA = {
    "cars": "name vin prCodes engineCode gearboxCode paintCode plate:@plates year:n km:n picker bought:d price:c fuel:b insurance:b",
    "plates": "name",
    "fuel": "car:@cars date:d km:n litres:n trip:n rate:n full:b note",
    "service": "car:@cars date:d km:n name type cost:c note next:d nextKm:n items:lines",
    "parts": "name oem info price:c aliases variants alternatives:choices cars:*cars screws:*parts stock:n minimum:n unit",
    "freight": "name shipping:c",
    "orders": "name date:d invoice shipping:c discount:c items:lines",
    "accounts": "name start:d opening:c savings catalog:b bankColumns",
    "categories": "name parent approved:b",
    "tx": "account:@accounts date:d name amount:c category:@categories note bankId sourceRef importMain importSub",
    "matches": "tx:@tx target:target",
}
FIELDS = {
    k: {f.split(":")[0]: f.split(":")[1] if ":" in f else "s" for f in v.split()}
    for k, v in SCHEMA.items()
}
REQUIRED = dict(
    cars="name",
    plates="name",
    fuel="car date litres rate",
    service="car date name",
    parts="name",
    freight="name",
    orders="name date items",
    accounts="name start",
    categories="name",
    tx="account date name",
    matches="tx target",
)
LINE = {
    "part": "@parts",
    "car": "@cars",
    "name": "s",
    "maker": "s",
    "number": "s",
    "friend": "s",
    "qty": "n",
    "price": "c",
}


def key(s, kind):
    check(kind in FIELDS, "Unbekannter Bereich.")
    scope = "finance" if kind in FIN else "garage"
    check(scope in s, "Finanz-PIN erforderlich.", 403)
    return s[scope]


def decode(s, r):
    v = unpack(key(s, r["kind"]), r["payload"], f"{r['kind']}/{r['id']}/{r['rev']}")
    return dict(v, id=r["id"], rev=r["rev"])


def rows(db, s, k):
    key(s, k)
    return [
        decode(s, r) for r in db.execute("SELECT * FROM records WHERE kind=?", (k,))
    ]


def one(db, s, id, kind):
    key(s, kind)
    r = db.execute("SELECT * FROM records WHERE id=? AND kind=?", (id, kind)).fetchone()
    check(r, "Eintrag fehlt oder wurde entfernt.", 409)
    return decode(s, r)


def normalize(db, k, value, id):
    check(isinstance(value, dict))
    refs = set()

    def ref(v, t):
        check(isinstance(v, str) and v != id, "Ungültige Verknüpfung.")
        r = db.execute("SELECT kind FROM records WHERE id=?", (v,)).fetchone()
        allowed = {"orders", "plates", "fuel", "service"} if t == "target" else {t}
        check(r and r[0] in allowed, "Verknüpfung nicht gefunden.")
        refs.add(v)
        return v

    def fields(obj, types):
        check(
            isinstance(obj, dict) and set(obj) <= set(types) | {"id", "rev"},
            "Unbekannte Felder.",
        )
        result = {}
        for n, t in types.items():
            v = obj.get(n)
            if t == "choices":
                if v is None:
                    v = []
                check(isinstance(v, list) and len(v) <= 500)
                choices = []
                for item in v:
                    check(isinstance(item, dict) and set(item) <= {"maker", "number"})
                    pair = fields(item, {"maker": "s", "number": "s"})
                    if any(pair.values()) and pair not in choices:
                        choices.append(pair)
                v = choices
            elif t == "lines":
                check(isinstance(v, list) and len(v) <= 500)
                v = [fields(x, LINE) for x in v]
                for x in v:
                    check(
                        x["qty"] > 0 and (x["part"] or x["name"]),
                        "Position mit Menge und Artikel angeben.",
                    )
                    check(
                        not x["friend"] or not (x["car"] or x["part"]),
                        "Fremdteile nur als freie Position eintragen.",
                    )
                    if k == "service":
                        check(x["part"] and not x["friend"], "Lagerteil auswählen.")
            elif t.startswith("*"):
                v = v or []
                check(isinstance(v, list) and len(v) <= 500)
                v = list(dict.fromkeys(ref(a, t[1:]) for a in v))
            elif t.startswith("@") or t == "target":
                v = ref(v, t.lstrip("@")) if v else ""
            elif t == "b":
                v = v is True
            elif t in ("c", "n"):
                if v in ("", None):
                    v = 0
                check(
                    type(v) in (float, int)
                    and abs(v) <= 10**12
                    and (t != "c" or type(v) is int)
                    and (n in ("amount", "opening") or v >= 0),
                    "Zahl oder Betrag prüfen.",
                )
            else:
                v = v or ""
                purpose = (k == "tx" and n == "note") or (k == "accounts" and n == "bankColumns")
                check(isinstance(v, str) and len(v) <= (32767 if purpose else 2000))
                if not purpose:
                    v = v.strip()
                if t == "d" and v:
                    check(date.fromisoformat(v).isoformat() == v, "Datum prüfen.")
            result[n] = v
        return result

    v = fields(value, FIELDS[k])
    check(
        all(v.get(f) for f in REQUIRED[k].split()),
        "Bitte alle Pflichtfelder ausfüllen.",
    )
    if k == "parts":
        check(
            v["oem"] or v["variants"] or any(a["maker"] and a["number"] for a in v["alternatives"]),
            "OEM-Nummer oder Hersteller mit Artikelnummer angeben.",
        )
    if k == "cars":
        check(
            not v["picker"] or re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", v["picker"]),
            "Pickerl-Monat prüfen.",
        )
        check(
            not v["year"] or 1880 <= v["year"] <= date.today().year + 1,
            "Baujahr prüfen.",
        )
    if k == "fuel":
        check(v["litres"] > 0 and v["rate"] > 0, "Liter und Preis angeben.")
    if k == "parts" and v["screws"]:
        check(
            not db.execute(
                "SELECT 1 FROM edges e JOIN records r ON r.id=e.src WHERE e.dst=? AND r.kind='parts'",
                (id,),
            ).fetchone(),
            "Verschachtelte Schraubensätze sind nicht erlaubt.",
        )
    if k == "parts" and v["screws"]:
        check(
            "schraub" in v["name"].lower(),
            "Nur Schraubensätze können Schrauben enthalten.",
        )
    if k == "tx":
        check(v["amount"] != 0, "Betrag darf nicht 0 sein.")
    return v, refs


def put(db, s, k, value, internal=False, *, allow_unassigned=False):
    secret = key(s, k)
    id = value.get("id") or secrets.token_hex(16)
    check(
        isinstance(id, str) and re.fullmatch("[0-9a-f]{32}", id), "Ungültige Kennung."
    )
    old = db.execute("SELECT * FROM records WHERE id=?", (id,)).fetchone()
    check(
        (not old and not value.get("rev"))
        or (old and old["kind"] == k and old["rev"] == value.get("rev")),
        "Zwischenzeitlich geändert. Bitte neu laden.",
        409,
    )
    if not internal:
        check(bool(old) == bool(value.get("id")), "Ungültiger Stand.", 409)
        if old and k == "tx":
            check(
                not value.get("bankId", "").startswith("pair:"),
                "Umbuchungen als Paar löschen und neu anlegen.",
            )
    v, refs = normalize(db, k, value, id)
    if k == "categories" and not internal:
        check(v["parent"].strip(), "Hauptkategorie angeben.")
        if not old and "approved" not in value:
            v["approved"] = True
        if v["approved"]:
            def pair_key(x):
                return tuple(" ".join(x[n].split()).casefold() for n in ("parent", "name"))
            check(not any(c["id"] != id and c.get("approved") and pair_key(c) == pair_key(v)
                          for c in rows(db, s, k)), "Diese Unterkategorie ist hier bereits freigegeben.")
    if k == "freight":
        v["name"] = " ".join(v["name"].casefold().split())
        check(all(x["id"] == id or x["name"] != v["name"] for x in rows(db, s, k)),
              "Versandkosten wurden bereits gespeichert. Bitte neu laden.", 409)
    if k == "orders" and not internal:
        v["name"] = " ".join(v["name"].split())
    if k == "fuel" and not internal and not old:
        check(
            v["km"] > 0 and int(v["km"]) == v["km"],
            "Kilometerstand in ganzen Kilometern eingeben.",
        )
    if k == "tx" and old and not internal:
        check(
            v["bankId"] == decode(s, old)["bankId"],
            "Bankreferenz darf nicht geändert werden.",
        )
    if k == "tx" and not internal:
        check(not v["bankId"].startswith("pair:"), "Ungültige Bankreferenz.")
    if k == "accounts" and not internal:
        if v["savings"]:
            check(v["savings"] != id, "Ein anderes Sparkonto auswählen.")
            one(db, s, v["savings"], "accounts")
        if old:
            v["catalog"] = decode(s, old).get("catalog", False)
    if k == "tx" and not internal and not v["category"]:
        check(allow_unassigned and not old, "Haupt- und Unterkategorie auswählen.")
    if k == "tx" and not internal and v["category"]:
        category = one(db, s, v["category"], "categories")
        check(category.get("approved") and category["parent"].strip(), "Kategorien zuerst freigeben.")
        if is_saving(category):
            target = savings_target(rows(db, s, "accounts"), v["account"])
            if target:
                return book_savings(db, s, {**v, "id":id, "rev":value.get("rev")}, target)
    if k == "matches":
        tx = one(db, s, v["tx"], "tx")
        check(
            tx["amount"] < 0 and not tx["bankId"].startswith("pair:"),
            "Nur Ausgaben verknüpfen.",
        )
        if not db.execute(
            "SELECT id FROM records WHERE kind='plates' AND id=?", (v["target"],)
        ).fetchone():
            check(
                not db.execute(
                    "SELECT 1 FROM edges e JOIN records r ON r.id=e.src WHERE e.dst=? AND r.kind='matches' AND e.src<>?",
                    (v["target"], id),
                ).fetchone(),
                "Ziel bereits verknüpft.",
            )
        check(
            not db.execute(
                "SELECT 1 FROM edges e JOIN records r ON r.id=e.src WHERE e.dst=? AND r.kind='matches' AND e.src<>?",
                (v["tx"], id),
            ).fetchone(),
            "Buchung bereits verknüpft.",
        )
    if k == "parts":
        for p in v["screws"]:
            sub = one(db, s, p, k)
            check(
                "schraub" in sub["name"].lower() and not sub["screws"],
                "Nur einzelne Schrauben sind erlaubt.",
            )
    if k in ("service", "orders") and not internal:
        movement(db, s, k, decode(s, old) if old else {}, v)
    rev = old["rev"] + 1 if old else 1
    payload = seal(secret, v, f"{k}/{id}/{rev}")
    db.execute(
        "INSERT INTO records VALUES (?,?,?,?) ON CONFLICT(id) DO UPDATE SET rev=excluded.rev,payload=excluded.payload",
        (id, k, rev, payload),
    )
    db.execute("DELETE FROM edges WHERE src=?", (id,))
    db.executemany("INSERT INTO edges VALUES(?,?)", [(id, d) for d in refs])
    return one(db, s, id, k)


def movement(db, s, k, old, new):
    delta = {}
    for rec, factor in [(old, -1), (new, 1)]:
        for line in rec.get("items", []):
            if line["part"]:
                p = line["part"]
                delta[p] = delta.get(p, 0) + factor * line["qty"] * (
                    1 if k == "orders" else -1
                )
    for id, d in delta.items():
        p = one(db, s, id, "parts")
        p["stock"] = round(p["stock"] + d, 5)
        check(p["stock"] >= 0, "Lagerbestand reicht nicht aus.")
        if (
            k == "service"
            and new.get("car")
            and any(x["part"] == id for x in new["items"])
            and new["car"] not in p["cars"]
        ):
            p["cars"].append(new["car"])
        put(db, s, "parts", p, True)


def remove(db, s, k, v):
    item = one(db, s, v["id"], k)
    check(item["rev"] == v["rev"], "Zwischenzeitlich geändert.", 409)
    if k == "accounts":
        check(not any(a.get("savings") == item["id"] for a in rows(db,s,k)),
              "Bitte zuerst die Sparkonto-Zuordnung lösen.")
    if k in ("orders", "service"):
        movement(db, s, k, item, {})
    if k == "tx" and item.get("bankId", "").startswith("pair:"):
        partner = one(db, s, item["bankId"][5:], k)
        check(partner["bankId"] == "pair:" + item["id"])
        db.execute("DELETE FROM records WHERE id=?", (partner["id"],))
    db.execute("DELETE FROM records WHERE id=?", (v["id"],))
    return {"ok": True}


def transfer(db, s, v):
    a, b = secrets.token_hex(16), secrets.token_hex(16)
    check(v["account"] != v["to"], "Anderes Zielkonto wählen.")
    amount = abs(v["amount"])
    for id, other, account, n in [
        (a, b, v["account"], -amount),
        (b, a, v["to"], amount),
    ]:
        put(
            db,
            s,
            "tx",
            dict(
                id=id,
                account=account,
                date=v["date"],
                name=v.get("name") or "Umbuchung",
                amount=n,
                bankId="pair:" + other,
            ),
            True,
        )
    return [one(db, s, id, "tx") for id in (a, b)]


def is_saving(category):
    return all(category[k].strip().casefold() == "sparen" for k in ("parent", "name"))


def savings_target(accounts, account):
    source = next(a for a in accounts if a["id"] == account)
    if source.get("savings"):
        check(any(a["id"] == source["savings"] and a["id"] != account for a in accounts),
              "Sparkonto in den Kontoeinstellungen prüfen.")
        return source["savings"]
    def savings(a):
        return "sparkonto" in a["name"].casefold()
    if savings(source) or any(a.get("savings") == account for a in accounts):
        return ""
    options = [a for a in accounts if savings(a)]
    check(len(options) == 1, "Bitte unter Kontoeinstellungen das Sparkonto für Sparen / Sparen auswählen.")
    return options[0]["id"]


def book_savings(db, s, source, target):
    check(not db.execute("SELECT 1 FROM edges e JOIN records r ON r.id=e.src "
                         "WHERE e.dst=? AND r.kind='matches'", (source["id"],)).fetchone(),
          "Zuerst den Fuhrparkabgleich dieser Buchung lösen.")
    other = secrets.token_hex(16)
    source["sourceRef"] = source.get("bankId", "")
    source["bankId"] = "pair:" + other
    saved = put(db, s, "tx", source, True)
    put(db, s, "tx", dict(id=other, name=saved["name"], account=target,
        date=saved["date"], amount=-saved["amount"], category=saved["category"],
        note=saved["note"], bankId="pair:"+saved["id"]), True)
    return saved
