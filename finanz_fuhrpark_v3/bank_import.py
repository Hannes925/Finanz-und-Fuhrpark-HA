"""Bank transactions: named columns, one shared category catalog and opt-in repair."""

from collections import defaultdict
from decimal import Decimal
import re, json
from vault import check
from ledger import rows, put, one

COLUMNS = {
    "date": ("datum", "date", "buchungsdatum", "buchungstag"),
    "name": ("buchungstext", "payee", "empfänger"),
    "amount": ("betrag", "betrag eur", "amount", "umsatz", "lastschrift"),
    "main": ("hauptkategorie", "category group", "kategorie"),
    "sub": ("unterkategorie", "subcategory", "category"),
    "note": ("verwendungszweck", "notes"),
    "id": ("id", "bank-id", "buchungs-id"),
}


def norm(x):
    return " ".join(x.split()).casefold()


def column(x):
    return re.sub(r"[\s_()./-]+", "", x.casefold())


def detect(header, strict=False):
    fields = {}
    for key, aliases in COLUMNS.items():
        names = {column(n) for n in aliases}
        cols = [i for i, h in enumerate(header) if column(h) in names]
        if len(cols) > 1 and key in ("name", "note", "main"):
            cols = [i for i in cols if column(header[i]) == column(aliases[0])]
            if strict:
                check(cols, "Mehrdeutige Spalten für " + aliases[0])
        if strict:
            check(len(cols) <= 1, "Doppelte Spalte: " + aliases[0])
        if len(cols) == 1:
            fields[key] = cols[0]
    return fields


def inspect_columns(db, s, header, table, body):
    account = one(db, s, body["target"], "accounts")
    fields = detect(header)
    profile = {}
    try:
        profile = json.loads(account.get("bankColumns") or "{}")
    except ValueError:
        pass
    reused = False
    if isinstance(profile, dict) and profile and set(profile) <= COLUMNS.keys():
        if all(isinstance(h, str) and h and header.count(h) == 1 for h in profile.values()):
            fields = {k: header.index(h) for k, h in profile.items()}
            reused = True
    example = next(table, [])
    return dict(header=header, fields=fields, reused=reused,
                example=[str(x)[:120] if x is not None else "" for x in example[:len(header)]])


class ImportedCategories:
    def __init__(self, db, s):
        self.catalog = defaultdict(list)
        self.parents = {}
        self.changes = []
        for c in rows(db, s, "categories"):
            if c["parent"].strip() and c["name"].strip():
                pair = norm(c["parent"]), norm(c["name"])
                self.catalog[pair].append(c)
                self.parents.setdefault(pair[0], c["parent"])

    def resolve(self, db, s, parent, name):
        if not all(isinstance(x, str) and 0 < len(x.strip()) <= 2000 for x in (parent, name)):
            return ""
        key = norm(parent), norm(name)
        matches = self.catalog[key]
        live = [c for c in matches if c.get("approved")]
        if live:
            return live[0]["id"] if len(live) == 1 else ""
        if len(matches) > 1:
            return ""
        value = matches[0] if matches else dict(parent=self.parents.setdefault(key[0], parent.strip()), name=name.strip())
        saved = put(db, s, "categories", dict(value, approved=True), True)
        self.changes.append(dict(parent=saved["parent"],name=saved["name"],reactivated=bool(matches)))
        self.catalog[key] = [saved]
        return saved["id"]


def recover(db, s, body):
    account = one(db, s, body["target"], "accounts")
    auto = ImportedCategories(db, s)
    updated = transfers = remaining = 0
    for t in rows(db, s, "tx"):
        if t["account"] != account["id"] or t["category"] or t["bankId"].startswith("pair:"):
            continue
        category = auto.resolve(db, s, t.get("importMain"), t.get("importSub"))
        if not category:
            remaining += 1
            continue
        saved = put(db, s, "tx", dict(t, category=category))
        updated += 1
        transfers += int(saved["bankId"].startswith("pair:"))
    return dict(updated=updated, transfers=transfers, remaining=remaining, changes=auto.changes)


def import_bank(db, s, header, table, body, day, num):
    fields = body.get("columns")
    if fields is None:
        fields = detect(header, True)
    else:
        check(isinstance(fields, dict) and fields.keys() <= COLUMNS.keys() and
              all(type(i) is int and 0 <= i < len(header) for i in fields.values()) and
              len(set(fields.values())) == len(fields), "Spalten müssen eindeutig zugeordnet sein.")
        check(body.get("header") == header, "Spalten haben sich geändert. Bitte neu einlesen.")
    check(
        {"date", "name", "amount"} <= fields.keys(),
        "Datum, Buchungstext und Betrag prüfen.",
    )
    repair = body.get("repair") is True
    fill = repair and body.get("fill") is True
    if fill:
        check({"main", "sub"} <= fields.keys(), "Beide Kategoriespalten auswählen.")
    elif repair:
        check(
            "note" in fields,
            "Zur Korrektur Verwendungszweck angeben.",
        )
    account = one(db, s, body["target"], "accounts")
    if body.get("remember") is True and "columns" in body:
        check(all(header[i] and header.count(header[i]) == 1 for i in fields.values()),
              "Für das Speichern müssen die gewählten Spalten eindeutige Namen haben.")
        profile = json.dumps({k: header[i] for k, i in fields.items()}, ensure_ascii=False)
        if profile != account.get("bankColumns"):
            put(db, s, "accounts", dict(account, bankColumns=profile), True)
    transactions = rows(db, s, "tx")
    ids, by_data = defaultdict(list), defaultdict(list)
    for t in transactions:
        if t["account"] != account["id"]:
            continue
        ref = t.get("sourceRef") or t["bankId"]
        if ref:
            ids[ref].append(t)
        by_data[(t["date"], t["amount"], t["name"])].append(t)
    auto = ImportedCategories(db, s)
    categories = defaultdict(list)
    catalog, parents = auto.catalog, auto.parents
    active = {}
    for pair, entries in catalog.items():
        for c in entries:
            if c.get("approved"):
                categories[pair].append(c["id"])
                active[c["id"]] = c["id"]

    # Resolve temporary form references anew on preview and on commit.
    approvals = body.get("approvals", [])
    check(isinstance(approvals, list), "Freigaben prüfen.")
    for j, item in enumerate(approvals):
        parent, name = item["parent"].strip(), item["name"].strip()
        check(parent and name, "Haupt- und Unterkategorie angeben.")
        pair = norm(parent), norm(name)
        matches = catalog.get(pair, [])
        check(not categories.get(pair) and len(matches) <= 1,
              "Kategorie bereits aktiv oder mehrdeutig. Vorschau erneut starten.", 409)
        old = matches[0] if matches else {}
        check((old.get("id"), old.get("rev")) == (item.get("id"), item.get("rev")),
              "Kategorien geändert. Vorschau erneut starten.", 409)
        value = old or dict(parent=parents.setdefault(pair[0], parent), name=name)
        saved = put(db, s, "categories", dict(value, approved=True), True)
        categories[pair].append(saved["id"])
        auto.catalog[pair] = [saved]
        active[f"draft:{j}"] = saved["id"]
    suggestions = {}
    choices = body.get("assignments", {})
    check(isinstance(choices, dict), "Zuordnungen prüfen.")
    remaining = set(choices)
    issues = []
    uncertain = []
    duplicates = []
    mapping = {k: header[i] for k, i in fields.items()}

    defer = body.get("defer") is True and not repair
    added = updated = skipped = transfers = unassigned = 0
    used = set()
    seen = set()
    destinations = set()
    start = body.get("headerRow", 1)
    for i, row in enumerate(table, start + 1):
        check(i <= 50000 + start, "Maximal 50.000 Zeilen.")
        if not any(x is not None and str(x).strip() for x in row):
            continue

        def raw(key):
            j = fields.get(key)
            return (
                row[j] if j is not None and j < len(row) and row[j] is not None else ""
            )

        def text(key):
            return str(raw(key)).strip()

        try:
            check(
                len(row) <= len(header) and len(row) > max(j for k, j in fields.items() if k not in ("main", "sub")),
                "Spaltenzahl stimmt nicht. Texte mit Trennzeichen in Anführungszeichen setzen.",
            )
            ref = text("id")
            check(not ref.startswith("pair:"), "Ungültige Bankreferenz.")
            if not repair and ref and (ref in ids or ref in seen):
                skipped += 1
                continue
            seen.add(ref)
            cents = Decimal(str(num(raw("amount")))) * 100
            check(cents == int(cents) and cents != 0, "Betrag prüfen.")
            signature = (day(raw("date")), int(cents), text("name"))
            value = dict(
                date=signature[0],
                amount=signature[1],
                name=signature[2],
                account=account["id"],
                bankId=ref,
            )
            if not repair and any(
                t["bankId"].startswith("pair:") and t["note"] == str(raw("note"))
                for t in by_data.get(signature, ())
            ):
                duplicates.append(i)
                skipped += 1
                continue
            if repair:
                matches = ids[ref] if ref else by_data[signature]
                if not matches:
                    skipped += 1
                    continue
                if len(matches) != 1:
                    uncertain.append(i)
                    skipped += 1
                    continue
                old = matches[0]
                check(
                    (old["date"], old["amount"], old["name"]) == signature,
                    "Bank-ID stimmt nicht mit Datum, Betrag und Buchungstext überein.",
                )
                check(old["id"] not in used, "Buchung mehrfach in der Korrekturdatei.")
                used.add(old["id"])
                if old["bankId"].startswith("pair:"):
                    skipped += 1
                    continue
                value = dict(old)
                if fill and old["category"]:
                    skipped += 1
                    continue
            if not fill:
                value["note"] = str(raw("note"))
            candidates = categories.get((norm(text("main")), norm(text("sub"))), [])
            key = str(i)
            if len(candidates) == 1:
                value["category"] = candidates[0]
            elif key in choices:
                check(isinstance(choices[key], str) and choices[key] in active,
                      "Ungültige Zuordnung. Bitte Vorschau neu starten.")
                value["category"] = active[choices[key]]
                remaining.remove(key)
            elif defer or fill:
                category = auto.resolve(db, s, raw("main"), raw("sub"))
                if category:
                    value["category"] = category
                    categories[norm(text("main")), norm(text("sub"))].append(category)
                elif fill:
                    skipped += 1
                    continue
                else:
                    value.update(category="", importMain=text("main")[:2000], importSub=text("sub")[:2000])
                    unassigned += 1
            else:
                check(body.get("preview") is True,
                      "Kategorie fehlt oder ist nicht eindeutig. Bitte einzeln zuordnen.")
                pair = norm(text("main")), norm(text("sub"))
                matches = catalog.get(pair, [])
                if (all(pair) and len(matches) <= 1 and not candidates
                        and all(isinstance(raw(k), str) and len(text(k)) <= 2000 for k in ("main","sub"))):
                    old = matches[0] if matches else {}
                    proposal = suggestions.setdefault(pair, dict(
                        row=i, parent=parents.get(pair[0], text("main")),
                        name=old.get("name", text("sub")), id=old.get("id"),
                        rev=old.get("rev"), count=0))
                    proposal["count"] += 1
                issues.append(dict(row=i, main=text("main"), sub=text("sub"),
                                   name=signature[2], date=signature[0],
                                   amount=signature[1], note=value["note"]))
                continue
            saved = put(db, s, "tx", value, allow_unassigned=defer)
            if saved["bankId"].startswith("pair:"):
                transfers += 1
                other = one(db, s, saved["bankId"][5:], "tx")
                destinations.add(one(db, s, other["account"], "accounts")["name"])
            if repair:
                updated += 1
            else:
                added += 1
        except Exception as exc:
            check(
                False,
                f"Zeile {i}: " + getattr(exc, "detail", "Werte und Spalten prüfen."),
            )
    check(not remaining, "Zuordnungen geändert. Bitte Vorschau neu starten.")
    check(added + updated + skipped or issues, "Keine Datensätze gefunden.")
    check(not approvals or added + updated or issues, "Keine passenden Buchungen für die Freigabe.")
    return dict(
        added=added, unassigned=unassigned,
        updated=updated,
        skipped=skipped,
        created=[], issues=issues, suggestions=list(suggestions.values()),
        mapping=mapping, changes=auto.changes,
        ambiguous=uncertain,
        paired=duplicates,
        transfers=transfers,
        destinations=sorted(destinations),
    )
