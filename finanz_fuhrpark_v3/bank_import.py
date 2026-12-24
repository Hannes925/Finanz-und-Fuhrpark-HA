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
            "note" in fields,
            "Zur Korrektur Verwendungszweck angeben.",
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
    categories = defaultdict(list)
    active = set()
    for c in rows(db, s, "categories"):
        if c.get("approved") and c["parent"].strip() and c["name"].strip():
            categories[norm(c["parent"]), norm(c["name"])].append(c["id"])
            active.add(c["id"])
    choices = body.get("assignments", {})
    check(isinstance(choices, dict), "Zuordnungen prüfen.")
    remaining = set(choices)
    issues = []
    uncertain = []
    duplicates = []
    mapping = {k: header[i] for k, i in fields.items()}

    added = updated = skipped = transfers = 0
    used = set()
    seen = set()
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
            value["note"] = str(raw("note"))
            candidates = categories.get((norm(text("main")), norm(text("sub"))), [])
            key = str(i)
            if len(candidates) == 1:
                value["category"] = candidates[0]
            elif key in choices:
                check(isinstance(choices[key], str) and choices[key] in active,
                      "Ungültige Zuordnung. Bitte Vorschau neu starten.")
                value["category"] = choices[key]
                remaining.remove(key)
            else:
                check(body.get("preview") is True,
                      "Kategorie fehlt oder ist nicht eindeutig. Bitte einzeln zuordnen.")
                issues.append(dict(row=i, main=text("main"), sub=text("sub"),
                                   name=signature[2], date=signature[0],
                                   amount=signature[1], note=value["note"]))
                continue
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
    check(not remaining, "Zuordnungen geändert. Bitte Vorschau neu starten.")
    check(added + updated + skipped or issues, "Keine Datensätze gefunden.")
    return dict(
        added=added,
        updated=updated,
        skipped=skipped,
        created=[], issues=issues,
        mapping=mapping,
        ambiguous=uncertain,
        paired=duplicates,
        transfers=transfers,
        destinations=sorted(destinations),
    )
