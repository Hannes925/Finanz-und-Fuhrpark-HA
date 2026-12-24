"""Bank transactions: named columns, one shared category catalog and opt-in repair."""

from collections import defaultdict
from decimal import Decimal
import re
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


def import_bank(db, s, header, table, body, day, num):
    fields = {}
    for key, aliases in COLUMNS.items():
        names = {column(n) for n in aliases}
        cols = [i for i, h in enumerate(header) if column(h) in names]
        # An explicit column takes precedence over separate bank metadata.
        if len(cols) > 1 and key in ("name", "note", "main"):
            cols = [i for i in cols if column(header[i]) == column(aliases[0])]
            check(cols, "Mehrdeutige Spalten für " + aliases[0])
        check(len(cols) <= 1, "Doppelte Spalte: " + aliases[0])
        if cols:
            fields[key] = cols[0]
    check(
        {"date", "name", "amount"} <= fields.keys(),
        "Datum, Buchungstext und Betrag prüfen.",
    )
    repair = body.get("repair") is True
    if repair:
        check(
            {"main", "sub", "note"} <= fields.keys(),
            "Zur Korrektur Hauptkategorie, Unterkategorie und Verwendungszweck angeben.",
        )
    account = one(db, s, body["target"], "accounts")
    transactions = rows(db, s, "tx")
    ids, by_data = defaultdict(list), defaultdict(list)
    for t in transactions:
        if t["account"] != account["id"]:
            continue
        ref = t.get("sourceRef") or t["bankId"]
        if ref:
            ids[ref].append(t)
        by_data[(t["date"], t["amount"], t["name"])].append(t)
    catalogs = rows(db, s, "categories")
    categories = defaultdict(list)
    for c in catalogs:
        categories[norm(c["parent"]), norm(c["name"])].append(c)
    locked = any(a.get("catalog") for a in rows(db, s, "accounts"))
    legacy = any(
        t["bankId"] and not t["bankId"].startswith("pair:") for t in transactions
    )
    allow_new = not locked and (repair or not legacy or not catalogs)
    created = []
    uncertain = []
    duplicates = []
    mapping = {k: header[i] for k, i in fields.items()}

    def category(main, sub):
        if not main and not sub:
            return ""
        if not main:
            matches = [
                x
                for (p, n), items in categories.items()
                if p and n == norm(sub)
                for x in items
            ]
            check(
                len(matches) == 1,
                "Hauptkategorie fehlt oder Unterkategorie ist nicht eindeutig.",
            )
            return matches[0]["id"]
        pair = (norm(main), norm(sub)) if sub else ("", norm(main))
        candidates = categories.get(pair, [])
        check(
            len(candidates) <= 1,
            "Kategorie mehrfach vorhanden. Bitte in Einstellungen prüfen.",
        )
        if candidates:
            return candidates[0]["id"]
        root = ("", norm(main))
        has_parent = any(p == norm(main) for p, n in categories)
        check(
            allow_new or (not sub and has_parent),
            "Unbekannte Kategorie „"
            + " / ".join(filter(None, [main, sub]))
            + "“. Bitte zuerst in den Einstellungen anlegen.",
        )
        if sub and not categories.get(root) and not has_parent:
            category(main, "")
        parent = categories[root][0]["name"] if sub and categories.get(root) else main
        obj = put(
            db, s, "categories", dict(parent=parent if sub else "", name=sub or main)
        )
        categories[pair].append(obj)
        created.append(" / ".join(filter(None, [obj["parent"], obj["name"]])))
        return obj["id"]

    added = updated = skipped = transfers = 0
    used = set()
    seen = set()
    categorized = False
    destinations = set()
    for i, row in enumerate(table, 2):
        check(i <= 50001, "Maximal 50.000 Zeilen.")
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
                len(row) <= len(header) and len(row) > max(fields.values()),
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
            value["category"] = category(text("main"), text("sub"))
            value["note"] = str(raw("note"))
            categorized |= bool(value["category"])
            saved = put(db, s, "tx", value)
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
    check(added + updated + skipped, "Keine Datensätze gefunden.")
    if categorized and not locked:
        put(db, s, "accounts", dict(account, catalog=True), True)
    return dict(
        added=added,
        updated=updated,
        skipped=skipped,
        created=created,
        mapping=mapping,
        ambiguous=uncertain,
        paired=duplicates,
        transfers=transfers,
        destinations=sorted(destinations),
    )
