"""One row per line item. Use the same stock movements as manual orders."""

from collections import defaultdict
from decimal import InvalidOperation
import re
from fastapi import HTTPException
from ledger import put, rows
from vault import check
from values import cents, day, decimal

HEADER = "Lieferant;Bestellnummer;Datum;OEM-Nummer;Bezeichnung;Hersteller;Artikelnummer;Menge;Einzelpreis;Fahrzeug;Für wen;Versand;Rabatt;Einheit"


def norm(s):
    return " ".join(s.casefold().split())


def code(s):
    return re.sub(r"[\s-]+", "", s.casefold())


def positive(v, price=False):
    check(v not in (None, ""), "Menge oder Preis fehlt.")
    number = decimal(v, "group" if price else "ask")
    check(0 <= number <= 10**10, "Menge oder Preis prüfen.")
    if price:
        return cents(v)
    check(
        number > 0 and number == round(number, 5),
        "Positive Menge mit maximal fünf Nachkommastellen angeben.",
    )
    return float(number)


def import_orders(db, s, header, table):
    from ledger import one

    groups = {}
    ignored = {}
    orders = rows(db, s, "orders")
    suppliers = {}
    for order in orders:
        suppliers.setdefault(norm(order["name"]), " ".join(order["name"].split()))
    existing = {(norm(o["name"]), norm(o["invoice"])): o for o in orders}
    cars = defaultdict(set)
    for c in rows(db, s, "cars"):
        cars[norm(c["name"])].add(c["id"])
    oems = defaultdict(set)
    numbers = defaultdict(set)

    def index(p):
        for ref in [p["oem"], *re.split(r"[,;|/\n]", p["aliases"])]:
            if code(ref):
                oems[code(ref)].add(p["id"])
        for a in p.get("alternatives", []):
            if code(a["maker"]) and code(a["number"]):
                numbers[code(a["maker"] + " " + a["number"])].add(p["id"])
        for variant in re.split(r"[,;|/\n]", p["variants"]):
            if code(variant):
                numbers[code(variant)].add(p["id"])

    for p in rows(db, s, "parts"):
        index(p)
    for o in orders:
        for x in o["items"]:
            if x["part"] and code(x["maker"]) and code(x["number"]):
                numbers[code(x["maker"] + " " + x["number"])].add(x["part"])
    check(
        len(set(filter(None, header))) == len(list(filter(None, header))),
        "Doppelte Spaltenüberschrift.",
    )
    created = 0
    free = 0
    count = 0
    for n, row in enumerate(table, 2):
        if not any(x is not None and str(x).strip() for x in row):
            continue
        check(n <= 50001, "Maximal 50.000 Zeilen.")
        line = dict(zip(header, row))

        def col(*keys):
            for k in keys:
                if line.get(k) != None and str(line[k]).strip():
                    return str(line[k]).strip()
            return ""

        def cell(*keys):
            return next((line[k] for k in keys if line.get(k) not in (None, "")), "")

        try:
            supplier = col("lieferant", "händler", "anbieter")
            invoice = col(
                "bestellnummer", "bestell-nr.", "bestellung", "auftragsnummer"
            )
            check(supplier and invoice, "Lieferant und Bestellnummer fehlen.")
            supplier = suppliers.setdefault(norm(supplier), " ".join(supplier.split()))
            key = (norm(supplier), norm(invoice))
            if key in existing:
                ignored[key] = ignored.get(key, 0) + 1
                continue
            dt = day(line.get("datum") or line.get("bestelldatum"))
            group = groups.setdefault(
                key, dict(name=supplier, invoice=invoice, date=dt, items=[])
            )
            check(dt == group["date"], "Verschiedene Daten für dieselbe Bestellung.")
            for name, k in [("versand", "shipping"), ("rabatt", "discount")]:
                v = cell(name, name + " eur", name + "kosten")
                if v != "":
                    total = positive(v, True)
                    check(
                        not total or group.get(k, 0) in (0, total),
                        "Abweichende Versandkosten oder Rabatte.",
                    )
                    if total:
                        group[k] = total
            maker = col("hersteller", "marke")
            number = col(
                "artikelnummer", "zubehörnummer", "herstellernummer", "teilenummer"
            )
            oem = col("oem-nummer", "oem", "oem nummer", "oem-nr.")
            desc = col("bezeichnung", "artikel", "artikelbezeichnung")
            vehicle = col("fahrzeug", "fahrzeugname")
            friend = col("für wen", "für wen?", "empfänger", "fremdbestellung")
            unit = col("einheit")
            qty = positive(cell("menge", "stückzahl", "anzahl"))
            price = positive(
                cell(
                    "einzelpreis",
                    "einzelpreis eur",
                    "stückpreis",
                    "preis",
                    "einzelpreis (€)",
                ),
                True,
            )
            check(
                not (friend and vehicle),
                "Entweder Fahrzeug oder fremden Empfänger angeben.",
            )
            check(
                not vehicle or len(cars[norm(vehicle)]) == 1,
                "Fahrzeug fehlt oder ist nicht eindeutig.",
            )
            car = next(iter(cars[norm(vehicle)])) if vehicle else ""
            part = ""
            if friend:
                desc = desc or oem or number
                check(desc, "Bezeichnung für die Mitbestellung fehlt.")
                free += 1
            else:
                has_variant = bool(code(maker) and code(number))
                check(
                    code(oem) or has_variant,
                    "Bitte OEM-Nummer oder Hersteller und Artikelnummer eintragen. "
                    "Die Artikelnummer allein ist nicht eindeutig.",
                )
                variant = f"{maker} {number}" if has_variant else ""
                found = set(oems.get(code(oem), ()))
                if variant:
                    found.update(numbers.get(code(variant), ()))
                check(
                    len(found) <= 1,
                    "Mehrdeutige OEM- oder Artikelnummer. Bitte Zuordnung prüfen.",
                )
                if found:
                    p = one(db, s, found.pop(), "parts")
                    check(
                        not unit or not p["unit"] or norm(unit) == norm(p["unit"]),
                        "Abweichende Einheit.",
                    )
                    check(
                        not oem or not p["oem"] or p["id"] in oems[code(oem)],
                        "Artikelnummer gehört zu einer anderen OEM-Nummer.",
                    )
                    old = dict(p)
                    if not p["oem"]:
                        p["oem"] = oem
                    if not p["unit"]:
                        p["unit"] = unit
                    if car and car not in p["cars"]:
                        p["cars"] = [*p["cars"], car]
                    if variant and p["id"] not in numbers[code(variant)]:
                        p["alternatives"] = [*p.get("alternatives", []), dict(maker=maker, number=number)]
                    if old != p:
                        p = put(db, s, "parts", p, True)
                else:
                    check(desc, "Bezeichnung für den neuen Artikel erforderlich.")
                    p = put(
                        db,
                        s,
                        "parts",
                        dict(
                            name=desc,
                            oem=oem,
                            alternatives=[dict(maker=maker, number=number)] if maker or number else [],
                            cars=[car] if car else [],
                            price=price,
                            unit=unit or "Stk.",
                            stock=0,
                            minimum=0,
                        ),
                        True,
                    )
                    created += 1
                index(p)
                part = p["id"]
            group["items"].append(
                dict(
                    name=desc,
                    car=car,
                    part=part,
                    friend=friend,
                    maker=maker,
                    number=number,
                    qty=qty,
                    price=price,
                )
            )
            check(len(group["items"]) <= 500, "Maximal 500 Positionen pro Bestellung.")
            count += 1
        except HTTPException as e:
            check(False, f"Zeile {n}: {e.detail}")
        except (ValueError, TypeError, KeyError, InvalidOperation, OverflowError):
            check(False, f"Zeile {n}: Datum und Werte prüfen.")
    check(groups or ignored, "Keine Bestellpositionen gefunden.")
    for order in groups.values():
        try:
            put(db, s, "orders", order)
        except HTTPException as e:
            check(False, f"Bestellung {order['invoice']}: {e.detail}")
    return dict(
        added=len(groups),
        skipped=len(ignored),
        created=created,
        positions=count,
        foreign=free,
        # Known orders stay untouched. Name those with more lines than stored.
        grown=[existing[k]["invoice"] for k, n in ignored.items()
               if n > len(existing[k]["items"])],
    )
