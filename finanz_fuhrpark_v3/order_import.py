"""One row per line item. Use the same stock movements as manual orders."""

from collections import defaultdict
from datetime import date
from itertools import islice
from decimal import Decimal, InvalidOperation
import re
from fastapi import HTTPException
from ledger import put, remove, rows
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


def order_code(s):
    """One order, two spellings: ATD-123-456 in the confirmation, MIDEATD123456 on the invoice."""
    s = re.sub(r"[\W_]+", "", s.casefold())
    return re.sub(r"^mide(?=[a-z]+\d)", "", s)


def order_codes(o):
    return {order_code(x) for x in (o["invoice"], o["reference"]) if order_code(x)}


def same_unit(a, b):
    """"Stk", "Stk." and "Stück" are one unit."""
    def plain(x):
        x = code(x).strip(".")
        return "stk" if x in ("st", "stk", "stck", "stück", "stueck") else x
    return plain(a) == plain(b)


def same_number(a, b):
    """Long numbers identify an order even if the dealer uses several shop names."""
    return any(len(x) >= 7 for x in order_codes(a) & order_codes(b)) and near(a["date"], b["date"], 60)


def contents(items):
    """Parts and quantities, however they are sorted."""
    return sorted((code(x["number"]) or norm(x["name"]), x["qty"]) for x in items)


def near(a, b, days=30):
    return abs((date.fromisoformat(a) - date.fromisoformat(b)).days) <= days


def same_amount(a, b):
    """With or without shipping and discount, a few cents of rounding aside.

    Tables often leave out the shipping that the invoice contains.
    """
    def amounts(o):
        goods = worth(o) - o["shipping"] + o["discount"]
        return {x for x in (goods, worth(o)) if x > 0}
    return any(abs(x - y) <= 5 for x in amounts(a) for y in amounts(b))


def similar(a, b):
    """Maybe one order under two numbers: the invoice can be weeks after the order."""
    return same_amount(a, b) and (not a["date"] or near(a["date"], b["date"], 60))


def titles(o):
    names = [x["name"] or x["number"] for x in o["items"]]
    return ", ".join(names[:4]) + (f" und {len(names) - 4} weitere" if len(names) > 4 else "")


def look_alike(o, orders):
    """The stored order to compare with, or None."""
    hits = [x for x in orders if similar(o, x)]
    if not hits:
        return None
    x = min(hits, key=lambda x: abs((date.fromisoformat(x["date"]) - date.fromisoformat(o["date"])).days) if o["date"] else 0)
    return dict(name=x["name"], number=x["invoice"], date=x["date"], amount=worth(x), parts=titles(x))


def duplicate_orders(db, s, body):
    """List orders stored twice, and delete those ticked in `only`."""
    orders = sorted(rows(db, s, "orders"), key=lambda o: o["date"])
    # Which orders have a payment is visible without the finance PIN.
    paid = {r[0] for r in db.execute(
        "SELECT e.dst FROM edges e JOIN records r ON r.id=e.src WHERE r.kind='matches'")}
    orders.sort(key=lambda o: o["id"] not in paid)
    only = body.get("only", [])
    check(isinstance(only, list), "Auswahl prüfen.")
    found, blocked, deleted, gone, kept = [], 0, 0, set(), set()

    def listed(n, o, off, guess):
        nonlocal deleted
        keep = orders[n]
        gone.add(o["id"])
        kept.add(keep["id"])
        stock = 0 if o["used"] else sum(x["qty"] for x in o["items"] if x["part"])
        found.append(dict(id=o["id"], date=o["date"], name=o["name"], number=o["invoice"], amount=worth(o),
                          positions=len(o["items"]), parts=titles(o), stock=stock, off=off, guess=guess,
                          keep=keep["invoice"], keepDate=keep["date"], keepName=keep["name"],
                          keepAmount=worth(keep), keepParts=titles(keep), paid=keep["id"] in paid))
        if o["id"] in only:
            remove(db, s, "orders", o)
            deleted += 1
            if not keep["reference"] and norm(o["invoice"]) != norm(keep["invoice"]):
                orders[n] = put(db, s, "orders", dict(keep, reference=o["invoice"]), True)

    for n, keep in enumerate(orders):
        if keep["id"] in gone:
            continue
        for o in orders[n + 1:]:
            if o["id"] in gone or norm(o["name"]) != norm(keep["name"]) and not same_number(o, keep):
                continue
            equal = worth(o) == worth(keep) and contents(o["items"]) == contents(keep["items"])
            number = bool(order_codes(o) & order_codes(keep))
            if not number and not (equal and near(o["date"], keep["date"])):
                continue
            if o["id"] in paid:  # Both have a payment, so they are two purchases.
                gone.add(o["id"])
                blocked += 1
                continue
            listed(n, o, not (number and same_amount(o, keep)), False)
    # What is left may share only the amount. The user decides, nothing is ticked.
    orders = [o for o in orders if o["id"] not in gone]
    orders.sort(key=lambda o: (o["id"] not in paid, o["id"] not in kept))
    for n, keep in enumerate(orders):
        if keep["id"] in gone:
            continue
        for o in orders[n + 1:]:
            if o["id"] not in gone and o["id"] not in paid and similar(o, keep):
                listed(n, o, True, True)
    return dict(rows=found, blocked=blocked, deleted=deleted)


class PartIndex:
    """Find stored parts by OEM number, or by maker and number."""

    def __init__(self, parts, orders):
        self.oems = defaultdict(set)
        self.numbers = defaultdict(set)
        self.bare = defaultdict(set)
        for p in parts:
            self.add(p)
        for o in orders:
            for x in o["items"]:
                if x["part"] and code(x["maker"]) and code(x["number"]):
                    self.numbers[code(x["maker"] + " " + x["number"])].add(x["part"])

    def add(self, p):
        for ref in [p["oem"], *re.split(r"[,;|/\n]", p["aliases"])]:
            if code(ref):
                self.oems[code(ref)].add(p["id"])
        for a in p.get("alternatives", []):
            if code(a["maker"]) and code(a["number"]):
                self.numbers[code(a["maker"] + " " + a["number"])].add(p["id"])
                self.bare[code(a["number"])].add(p["id"])
        # A slash separates numbers or belongs to one, as in "W 712/95".
        for variant in {*re.split(r"[,;|/\n]", p["variants"]), *re.split(r"[,;|\n]", p["variants"])}:
            if code(variant):
                self.numbers[code(variant)].add(p["id"])
                self.bare[code(variant)].add(p["id"])

    def loose(self, maker, number):
        """For invoices, where the maker is often missing. Only a unique hit counts."""
        found = self.numbers.get(code(maker + " " + number), set()) if code(maker) else set()
        found = found or self.numbers.get(code(number), set()) | self.oems.get(code(number), set())
        if not found and not code(maker):
            found = self.bare.get(code(number), set())
        return next(iter(found)) if len(found) == 1 else ""


def read_invoice(db, s, body):
    """What a PDF contains, and what of it is stored already."""
    from invoice_pdf import parse
    from vault import un64

    found = parse(un64(body["file"]))
    parts, orders = rows(db, s, "parts"), rows(db, s, "orders")
    index = PartIndex(parts, orders)
    names = {p["id"]: p["name"] for p in parts}
    makers = {code(a["maker"]): a["maker"] for p in parts for a in p["alternatives"] if a["maker"]}
    makers.setdefault("mannfilter", "MANN-FILTER")
    for i in found["items"]:
        i["maker"] = makers.setdefault(code(i["maker"]), i["maker"])
        i["part"] = index.loose(i["maker"], i["number"]) if i["number"] else ""
        i["partName"] = names.get(i["part"], "")
    same = [o for o in orders if norm(o["name"]) == norm(found["name"])]
    codes = order_codes(dict(invoice=found["invoice"], reference=found["other"]))
    # A long number is unique, even if the dealer was renamed.
    long = {x for x in codes if len(x) >= 7}
    known = next((o for o in orders if order_codes(o) & (codes if o in same else long)), None)
    found["known"] = bool(known)
    found["knownNumber"] = known["invoice"] if known else ""
    found["knownTotal"] = worth(known) if known else 0
    found["similar"] = look_alike(found, orders)
    return found


def worth(o):
    return sum(round(x["qty"] * x["price"]) for x in o["items"]) + o["shipping"] - o["discount"]


def save_invoice(db, s, body):
    """Store a checked invoice through the same path as the table import."""
    o = body["order"]
    items = o["items"]
    check(isinstance(items, list) and items, "Mindestens eine Position auswählen.")
    for n, i in enumerate(items, 1):
        check(str(i.get("number") or "").strip() and str(i.get("name") or "").strip(),
              f"Position {n}: Bezeichnung und Artikelnummer angeben.")
        check(type(i["price"]) is int, "Preis prüfen.")
    header = ["lieferant", "bestellnummer", "datum", "bezeichnung", "hersteller", "artikelnummer", "menge",
              "einzelpreis", "fahrzeug", "versand", "rabatt"]
    table = [[o["name"], o["invoice"], o["date"], i["name"], i["maker"], i["number"], i["qty"],
              Decimal(i["price"]) / 100, o.get("car", ""), Decimal(o["shipping"]) / 100,
              Decimal(o["discount"]) / 100] for i in items]
    result = import_orders(db, s, header, table, loose=True, used=o.get("used") is True,
                           reference=str(o.get("reference") or ""))
    check(result["added"], "Diese Bestellung ist bereits vorhanden.", 409)
    return result


def import_orders(db, s, header, table, loose=False, used=False, reference="", old_used=False, only=None):
    """loose: accept numbers without a maker. used: installed long ago, no stock.

    old_used: treat orders older than three months as used. only: ticked orders.
    """
    from ledger import one

    check(only is None or isinstance(only, list), "Auswahl prüfen.")
    table = list(islice(table, 50001))
    undated = {}

    groups = {}
    ignored = {}
    orders = rows(db, s, "orders")
    suppliers = {}
    for order in orders:
        suppliers.setdefault(norm(order["name"]), " ".join(order["name"].split()))
    ident = order_code if loose else norm
    existing = {(norm(o["name"]), ident(o["invoice"])): o for o in orders}
    known = {}  # Orders of the file by the stored order they repeat.

    def stored(key, invoice, dt):
        if key not in known:
            other = dict(invoice=invoice, reference="", date=dt)
            known[key] = existing.get(key) or (dt and next((o for o in orders if same_number(o, other)), None))
        return known[key]
    cars = defaultdict(set)
    for c in rows(db, s, "cars"):
        cars[norm(c["name"])].add(c["id"])
    index = PartIndex(rows(db, s, "parts"), orders)
    oems, numbers = index.oems, index.numbers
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
            key = (norm(supplier), ident(invoice))
            when = line.get("datum") or line.get("bestelldatum")
            dt = day(when) if when else groups[key]["date"] if key in groups else ""
            if stored(key, invoice, dt):
                ignored[key] = ignored.get(key, 0) + 1
                continue
            # One order without a date does not stop the others.
            check(dt or not loose, "Datum fehlt.")
            if not dt or key in undated:
                undated[key] = invoice
                check(key not in groups, "Datum fehlt.")
                continue
            if only is not None and "|".join(key) not in only:
                continue
            group = groups.setdefault(
                key, dict(name=supplier, invoice=invoice, date=dt, used=used or old_used and not near(dt, date.today().isoformat(), 90), reference=reference, items=[])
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
                    code(oem) or has_variant or loose,
                    "Bitte OEM-Nummer oder Hersteller und Artikelnummer eintragen. "
                    "Die Artikelnummer allein ist nicht eindeutig.",
                )
                variant = f"{maker} {number}" if has_variant else ""
                found = set(oems.get(code(oem), ()))
                if variant:
                    found.update(numbers.get(code(variant), ()))
                    # A part from an invoice that did not name the maker.
                    if not found and len(numbers.get(code(number), ())) == 1:
                        found.update(numbers[code(number)])
                if loose:
                    found = set(filter(None, [index.loose(maker, number)]))
                check(
                    len(found) <= 1,
                    "Mehrdeutige OEM- oder Artikelnummer. Bitte Zuordnung prüfen.",
                )
                if found:
                    p = one(db, s, found.pop(), "parts")
                    check(
                        not unit or not p["unit"] or same_unit(unit, p["unit"]),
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
                            alternatives=[dict(maker=maker, number=number)] if has_variant or not loose and (maker or number) else [],
                            variants="" if has_variant or not loose else number,
                            cars=[car] if car else [],
                            price=price,
                            unit=unit or "Stk.",
                            stock=0,
                            minimum=0,
                        ),
                        True,
                    )
                    created += 1
                index.add(p)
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
    check(groups or ignored or undated or only is not None, "Keine Bestellpositionen gefunden.")
    # Orders the file repeats by number are settled, so they are no candidates.
    settled = {o["id"] for o in known.values() if o}
    others = [o for o in orders if o["id"] not in settled]
    for order in groups.values():
        for k in ("shipping", "discount"):
            order.setdefault(k, 0)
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
        grown=[known[k]["invoice"] for k, n in ignored.items()
               if n > len(known[k]["items"])],
        undated=list(undated.values()),
        orders=[dict(id="|".join(k), name=o["name"], invoice=o["invoice"], date=o["date"], used=o["used"],
                     positions=len(o["items"]), amount=worth(o), parts=titles(o),
                     similar=look_alike(o, others))
                for k, o in groups.items()],
    )
