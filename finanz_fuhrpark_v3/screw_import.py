"""Contents of screw sets from a table: one row per kind of screw, nut or washer."""

from collections import Counter
from difflib import SequenceMatcher
import re
from ledger import put, rows
from order_import import PartIndex, code
from values import decimal
from vault import check

COLUMNS = {
    "set": ("set", "satz", "schraubensatz"),
    "qty": ("inhalt", "stückzahl", "anzahl", "menge"),
    "name": ("schraube", "benennung", "bezeichnung", "benennung schraube"),
    "size": ("abmessung", "abmessungen", "größe"),
    "oem": ("vw nummer", "vw-nummer", "oem nummer", "oem-nummer", "oem", "oem-nr."),
}


def is_screw_table(header):
    return any(x in header for x in COLUMNS["set"]) and any(x in header for x in COLUMNS["name"])


def clean(v):
    """Tabs, line breaks and hard spaces come along when copied from a web page."""
    text = " ".join(str(v if v is not None else "").split())
    return re.sub(r"\s*,\s*(?=[^\W\d])", ", ", text)


def size_of(v):
    """M12x1.50X80 and M12X1,5X80 are one size."""
    text = re.sub(r"\s*[x×]\s*", "x", clean(v), flags=re.I).replace(".", ",")
    return re.sub(r"(,\d*?)0+(?=x|$)", r"\1", text).replace(",x", "x").rstrip(",")


def split_set(v):
    """The number starts at the first word with a digit: "LEMFÖRDER 37008 01"."""
    words = clean(v).split(" ")
    n = next((i for i, w in enumerate(words) if re.search(r"\d", w)), len(words))
    return " ".join(words[:n]), " ".join(words[n:])


def alike(a, b):
    return code(a) == code(b) or SequenceMatcher(None, code(a), code(b)).ratio() >= 0.85


def same_entry(a, b):
    if code(a["oem"]) and code(b["oem"]):
        return code(a["oem"]) == code(b["oem"])
    return (code(a["name"]), code(a["size"])) == (code(b["name"]), code(b["size"]))


def import_screws(db, s, header, table, only=None):
    check(only is None or isinstance(only, list), "Auswahl prüfen.")
    place = {k: next((header.index(n) for n in names if n in header), None) for k, names in COLUMNS.items()}
    sets = {}
    lines = []
    for n, row in enumerate(table, 2):
        check(n <= 50001, "Maximal 50.000 Zeilen.")
        cell = {k: row[i] if i is not None and i < len(row) else None for k, i in place.items()}
        if not any(clean(x) for x in cell.values()):
            continue
        maker, number = split_set(cell["set"])
        check(maker and number, f"Zeile {n}: Hersteller und Nummer des Sets fehlen.")
        entry = dict(name=clean(cell["name"]), size=size_of(cell["size"]),
                     oem=" / ".join(x for x in map(clean, str(cell["oem"] or "").split("\n")) if x))
        check(entry["name"], f"Zeile {n}: Bezeichnung fehlt.")
        try:
            entry["qty"] = float(decimal(cell["qty"])) if clean(cell["qty"]) else 0
            check(entry["qty"] >= 0)
        except Exception:
            check(False, f"Zeile {n}: Stückzahl prüfen.")
        lines.append((maker, number, entry))
    check(lines, "Keine Schraubensätze gefunden.")

    parts, orders = rows(db, s, "parts"), rows(db, s, "orders")
    index = PartIndex(parts, orders)
    # One spelling per maker, preferably the one already in use.
    used = Counter(a["maker"] for p in parts for a in p["alternatives"] if a["maker"])
    used.update(x["maker"] for o in orders for x in o["items"] if x["part"] and x["maker"])
    in_file = Counter(m.upper() for m, _, _ in lines)
    spelling = {}
    for maker, _, _ in lines:
        if maker not in spelling:
            spelling[maker] = next((x for c in (used, in_file) for x, _ in c.most_common() if alike(x, maker)), maker)
    for maker, number, entry in lines:
        maker = spelling[maker]
        sets.setdefault(code(maker + number), dict(maker=maker, number=number, entries=[]))["entries"].append(entry)

    by_id = {p["id"]: p for p in parts}
    listed, unclear = [], []
    created = updated = 0
    for ident, x in sets.items():
        ids = index.numbers.get(code(x["maker"] + x["number"]), set()) or index.bare.get(code(x["number"]), set())
        ids = {i for i in ids if not any(a["maker"] and code(a["number"]) == code(x["number"]) and not alike(a["maker"], x["maker"])
                                         for a in by_id[i]["alternatives"])}
        title = x["maker"] + " " + x["number"]
        if len(ids) > 1:
            unclear.append(title)
            continue
        p = dict(by_id[next(iter(ids))]) if ids else dict(
            name="Schraubensatz", alternatives=[dict(maker=x["maker"], number=x["number"])], unit="Stk.")
        contents = [dict(e) for e in p.get("contents", [])]
        taken = set()  # Two equal rows in the file are two entries.
        for entry in x["entries"]:
            i = next((i for i, e in enumerate(contents) if i not in taken and same_entry(e, entry)), None)
            if i is None:
                i = len(contents)
                contents.append(entry)
            else:
                contents[i].update({k: v for k, v in entry.items() if v})
            taken.add(i)
        same = contents == p.get("contents", [])
        listed.append(dict(id=ident, name=title, part=p["name"] if ids else "", entries=len(x["entries"]),
                           pieces=sum(e["qty"] for e in x["entries"]), open=sum(not e["qty"] for e in x["entries"]), same=same))
        if same or only is not None and ident not in only:
            continue
        put(db, s, "parts", dict(p, contents=contents), True)
        created += not ids
        updated += bool(ids)
    return dict(sets=listed, unclear=unclear, created=created, updated=updated)
