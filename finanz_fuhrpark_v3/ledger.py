"""Typed record kinds, indexed dependencies and optimistic writes."""

from datetime import date
from decimal import Decimal
import re, secrets
from vault import check, raw, seal, unpack
from values import plausible

FIN = {"accounts", "tx", "categories", "matches", "rules"}
# field codes: text, date, euro cents, number, boolean, relation, list of relations
SCHEMA = {
    "cars": "name vin prCodes engineCode gearboxCode paintCode plate:@plates year:n km:n picker bought:d price:c fuel:b insurance:b",
    "plates": "name",
    "fuel": "car:@cars date:d km:n litres:n trip:n rate:n full:b note",
    "service": "car:@cars date:d km:n name type cost:c note next:d nextKm:n items:lines",
    "parts": "name oem info price:c aliases variants alternatives:choices cars:*cars screws:*parts stock:n minimum:n unit service contents:contents",
    "freight": "name shipping:c",
    "orders": "name date:d invoice reference shipping:c discount:c used:b items:lines",
    "accounts": "name start:d opening:c savings catalog:b bankColumns",
    "categories": "name parent approved:b",
    "tx": "account:@accounts date:d name amount:c category:@categories note bankId sourceRef importMain importSub importKey learned:b declined:b released:b",
    "rules": "name category:@categories",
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
    rules="name category",
    matches="tx target",
)
# What a set of screws contains. A quantity of 0 is unknown.
CONTENT = {"name": "s", "size": "s", "oem": "s", "qty": "n"}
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


def empty(t):
    if t in ("choices", "lines", "contents") or t.startswith("*"):
        return []
    return {"b": False, "c": 0, "n": 0}.get(t, "")


def decode(s, r):
    v = unpack(key(s, r["kind"]), r["payload"], f"{r['kind']}/{r['id']}/{r['rev']}")
    # Records written by an earlier version lack the fields added since.
    return {**{n: empty(t) for n, t in FIELDS[r["kind"]].items()}, **v, "id": r["id"], "rev": r["rev"]}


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
                    check(isinstance(item, dict) and set(item) <= {"maker", "number", "note"})
                    pair = fields(item, {"maker": "s", "number": "s", "note": "s"})
                    if not pair["note"]:
                        del pair["note"]
                    if (pair["maker"] or pair["number"]) and pair not in choices:
                        choices.append(pair)
                v = choices
            elif t == "contents":
                v = v or []
                check(isinstance(v, list) and len(v) <= 500)
                v = [fields(x, CONTENT) for x in v]
                v = [x for x in v if x["name"] or x["size"] or x["oem"]]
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


PAST = {
    "tx": {"date": "Datum"},
    "fuel": {"date": "Tankdatum"},
    "service": {"date": "Datum"},
    "orders": {"date": "Bestelldatum"},
    "accounts": {"start": "Startdatum"},
    "cars": {"bought": "Anschaffungsdatum"},
}


def fold(x):
    return " ".join(x.split()).casefold()


def compact(x):
    return re.sub(r"[\s-]+", "", x.casefold())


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
    if not internal:
        previous = decode(s, old) if old else {}
        for field, label in PAST.get(k, {}).items():
            check(not v[field] or v[field] == previous.get(field) or plausible(v[field]),
                  f"{label} liegt zu weit in der Vergangenheit oder Zukunft.")
        if k == "fuel" and v["km"] != previous.get("km"):
            check(
                v["km"] > 0 and int(v["km"]) == v["km"],
                "Kilometerstand in ganzen Kilometern eingeben.",
            )
        if k == "orders":
            goods = sum(round(x["qty"] * x["price"]) for x in v["items"])
            check(v["discount"] <= goods + v["shipping"],
                  "Rabatt ist höher als Warenwert und Versand.")
        if k == "parts" and compact(v["oem"]) and compact(v["oem"]) != compact(previous.get("oem", "")):
            twin = next((p for p in rows(db, s, k)
                         if p["id"] != id and compact(p["oem"]) == compact(v["oem"])), None)
            check(not twin, "Diese OEM-Nummer gibt es bereits: " + (twin or v)["name"])
        if k == "rules":
            check(len(" ".join(v["name"].split())) >= 2, "Mindestens zwei Zeichen für die Regel eingeben.")
            category = one(db, s, v["category"], "categories")
            check(category.get("approved") and category["parent"].strip(), "Kategorien zuerst freigeben.")
            check(all(r["id"] == id or fold(r["name"]) != fold(v["name"]) for r in rows(db, s, k)),
                  "Für diesen Text gibt es bereits eine Regel.")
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
        # A lock applies to new assignments only.
        kept = old and decode(s, old)["category"] == v["category"]
        check(category["parent"].strip() and (category.get("approved") or kept), "Kategorien zuerst freigeben.")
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
        if rec.get("used"):  # An old invoice, the parts are built in already.
            continue
        for line in rec.get("items", []):
            if line["part"]:
                p = line["part"]
                delta[p] = delta.get(p, 0) + factor * line["qty"] * (
                    1 if k == "orders" else -1
                )
    for id, d in delta.items():
        p = one(db, s, id, "parts")
        p["stock"] = round(p["stock"] + d, 5)
        check(p["stock"] >= 0, "Lagerbestand reicht nicht aus: " + p["name"])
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
    if k == "matches":
        # Removed on purpose, so it is not offered ticked again.
        put(db, s, "tx", dict(one(db, s, item["tx"], "tx"), released=True), True)
    if k == "tx" and item.get("bankId", "").startswith("pair:"):
        partner = one(db, s, item["bankId"][5:], k)
        check(partner["bankId"] == "pair:" + item["id"])
        db.execute("DELETE FROM records WHERE id=?", (partner["id"],))
    db.execute("DELETE FROM records WHERE id=?", (v["id"],))
    return {"ok": True}


def unassign(db, s, changes, note=None):
    """Undo assignments, including the counter entry created for savings."""
    check(isinstance(changes, list) and changes, "Buchungen auswählen.")
    for change in changes:
        t = one(db, s, change["id"], "tx")
        check(t["rev"] == change["rev"], "Zwischenzeitlich geändert. Bitte neu laden.", 409)
        check(t["category"], "Buchung ist nicht zugeordnet.")
        if t["bankId"].startswith("pair:"):
            other = one(db, s, t["bankId"][5:], "tx")
            check(is_saving(one(db, s, t["category"], "categories")) 
                  and savings_target(rows(db, s, "accounts"), t["account"]) == other["account"],
                  "Umbuchungen als Paar löschen und neu anlegen.")
            db.execute("DELETE FROM records WHERE id=?", (other["id"],))
            t["bankId"], t["sourceRef"] = t["sourceRef"], ""
        t["category"], t["learned"] = "", False
        if note and note["id"] == t["id"]:
            t["note"] = note["text"]
        put(db, s, "tx", t, True)
    return {"updated": len(changes)}


def apply_rule(db, s, value):
    """Save a rule and assign the matching open transactions."""
    rule = put(db, s, "rules", value)
    text = fold(rule["name"])
    changed = []
    for t in rows(db, s, "tx"):
        if t["category"] or t["bankId"].startswith("pair:"):
            continue
        if text in fold(t["name"] + " " + t["note"]):
            saved = put(db, s, "tx", dict(t, category=rule["category"]))
            changed.append(saved["id"])
    return {"rule": rule, "changed": changed}


def is_savings_account(accounts, a):
    return "sparkonto" in a["name"].casefold() or any(x.get("savings") == a["id"] for x in accounts)


def check_transfer(accounts, source, target):
    """A savings account only exchanges money with the account it is linked to."""
    by_id = {a["id"]: a for a in accounts}
    check(source in by_id and target in by_id, "Konto auswählen.")
    check(source != target, "Anderes Zielkonto wählen.")
    for saving, other in ((source, target), (target, source)):
        if not is_savings_account(accounts, by_id[saving]):
            continue
        name = by_id[saving]["name"]
        owners = [a["id"] for a in accounts if a.get("savings") == saving]
        if owners:
            check(other in owners, f"„{name}“ kann nur mit dem verknüpften Konto umbuchen: "
                  + ", ".join(by_id[o]["name"] for o in owners))
        else:
            alone = sum(is_savings_account(accounts, a) for a in accounts) == 1
            check(alone and not by_id[other].get("savings"),
                  f"„{name}“ bitte zuerst in den Kontoeinstellungen des zugehörigen Kontos verknüpfen.")


def free_booking(db, s, item):
    t = one(db, s, item["id"], "tx")
    check(t["rev"] == item["rev"], "Zwischenzeitlich geändert. Bitte neu laden.", 409)
    check(not t["bankId"].startswith("pair:"), "Buchung gehört bereits zu einer Umbuchung.")
    check(not db.execute("SELECT 1 FROM edges e JOIN records r ON r.id=e.src "
                         "WHERE e.dst=? AND r.kind='matches'", (t["id"],)).fetchone(),
          "Zuerst den Fuhrparkabgleich dieser Buchung lösen.")
    return t


def mark_original(t):
    """Imported or entered bookings survive when a transfer is dissolved."""
    from bank_import import import_key
    t["importKey"] = t.get("importKey") or import_key(t["date"], t["amount"], t["name"])


def pair(db, s, body):
    """Turn a booking into a transfer, with an existing or a new counter entry."""
    t = free_booking(db, s, body["value"])
    check_transfer(rows(db, s, "accounts"), t["account"], body["to"])
    if body.get("partner"):
        other = free_booking(db, s, body["partner"])
        check(other["account"] == body["to"] and other["amount"] == -t["amount"],
              "Die Gegenbuchung passt nicht zu Konto und Betrag.")
        mark_original(other)
    else:
        other = dict(id=secrets.token_hex(16), account=body["to"], date=t["date"], name=t["name"],
                     amount=-t["amount"], note=t["note"], category=t["category"], bankId="")
    mark_original(t)
    for a, b in ((t, other), (other, t)):
        a["sourceRef"], a["partner"] = a["bankId"], b["id"]
    for a in (t, other):
        a["bankId"] = "pair:" + a.pop("partner")
        a["learned"] = False
        put(db, s, "tx", a, True)
    return [one(db, s, x["id"], "tx") for x in (t, other)]


def unpair(db, s, item):
    """Undo pair(). Counter entries that were only created for it are removed."""
    t = one(db, s, item["id"], "tx")
    check(t["rev"] == item["rev"], "Zwischenzeitlich geändert. Bitte neu laden.", 409)
    check(t["bankId"].startswith("pair:"), "Buchung ist keine Umbuchung.")
    sides = [t, one(db, s, t["bankId"][5:], "tx")]
    check(any(x["importKey"] or x["sourceRef"] for x in sides),
          "Diese Umbuchung wurde als Paar angelegt. Bitte löschen statt lösen.")
    for x in sides:
        if not (x["importKey"] or x["sourceRef"]):
            db.execute("DELETE FROM records WHERE id=?", (x["id"],))
            continue
        x["bankId"], x["sourceRef"] = x["sourceRef"], ""
        if x["category"] and is_saving(one(db, s, x["category"], "categories")):
            x["category"] = ""
        put(db, s, "tx", x, True)
    return {"ok": True}


def transfer(db, s, v):
    a, b = secrets.token_hex(16), secrets.token_hex(16)
    check_transfer(rows(db, s, "accounts"), v["account"], v["to"])
    amount = abs(v["amount"])
    check(plausible(v["date"]), "Datum prüfen.")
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
    # A linked savings account belongs to the account it is linked to.
    options = [a for a in accounts if savings(a) and not any(x.get("savings") == a["id"] for x in accounts)]
    check(len(options) == 1, "Bitte unter Kontoeinstellungen das Sparkonto für Sparen / Sparen auswählen.")
    return options[0]["id"]


def book_savings(db, s, source, target):
    check(not db.execute("SELECT 1 FROM edges e JOIN records r ON r.id=e.src "
                         "WHERE e.dst=? AND r.kind='matches'", (source["id"],)).fetchone(),
          "Zuerst den Fuhrparkabgleich dieser Buchung lösen.")
    other = secrets.token_hex(16)
    mark_original(source)
    source["sourceRef"] = source.get("bankId", "")
    source["bankId"] = "pair:" + other
    saved = put(db, s, "tx", source, True)
    put(db, s, "tx", dict(id=other, name=saved["name"], account=target,
        date=saved["date"], amount=-saved["amount"], category=saved["category"],
        note=saved["note"], bankId="pair:"+saved["id"]), True)
    return saved
