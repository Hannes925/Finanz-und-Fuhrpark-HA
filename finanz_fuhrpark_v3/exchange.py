import os, io, csv, re, zipfile
from datetime import datetime, date
from decimal import Decimal
from openpyxl import Workbook, load_workbook
from openpyxl.utils.datetime import from_excel
from vault import b64, un64, derive, seal, unpack, check
from ledger import rows, put, FIELDS, FIN, key

from order_import import HEADER, import_orders

HEAD = {
    "categories": "Hauptkategorie;Unterkategorie",
    "orders": HEADER,
    "tx": "ID;Datum;Buchungstext;Betrag;Hauptkategorie;Unterkategorie;Verwendungszweck",
    "fuel": "Datum;Kilometerstand;Strecke;Liter;Literpreis EUR;Voll getankt;Wartung",
    "parts": "Bezeichnung;Kategorie;Teilenummer;Zubehörnummer;Abmessungen;Einbauposition;PR-Nummern;Lagerbestand;Fahrzeuge;Einzelpreis;Stückliste;Satzstatus;Vergleichsnummern;Hersteller",
}


def export(db, s, pw):
    key(s, "tx")
    check(len(pw) >= 8, "Mindestens acht Zeichen für die Sicherung.")
    salt = os.urandom(16)
    d = {k: rows(db, s, k) for k in FIELDS}
    return dict(
        format="ff31", salt=b64(salt), data=b64(seal(derive(pw, salt), d, "ff31"))
    )


def restore(db, s, obj, pw):
    check(obj.get("format") == "ff31", "Nur Sicherungen aus 3.1 sind kompatibel.")
    d = unpack(derive(pw, un64(obj["salt"])), un64(obj["data"]), "ff31")
    d.setdefault("freight", [])  # Sicherungen bis 3.1.6
    check(set(d) == set(FIELDS))
    for k in [
        "freight",
        "plates",
        "cars",
        "accounts",
        "categories",
        "parts",
        "fuel",
        "service",
        "orders",
        "tx",
        "matches",
    ]:
        items = d[k]
        if k == "parts":
            items = sorted(items, key=lambda p: bool(p["screws"]))
        for v in items:
            v.pop("rev", None)
            put(db, s, k, v, True)


def template(kind, fmt):
    check(kind in HEAD)
    if fmt == "csv":
        return ("\ufeff" + HEAD[kind] + "\r\n").encode()
    wb = Workbook()
    wb.active.append(HEAD[kind].split(";"))
    if kind == "categories":
        wb.active.freeze_panes = "A2"
        for col in ("A", "B"):
            wb.active.column_dimensions[col].width = 28
            wb.active.column_dimensions[col].number_format = "@"
    if kind == "orders":
        from openpyxl.utils import get_column_letter

        for i, col in enumerate(HEAD[kind].split(";"), 1):
            dim = wb.active.column_dimensions[get_column_letter(i)]
            dim.width = max(16, len(col) + 4)
            if col in ("Bestellnummer", "OEM-Nummer", "Artikelnummer"):
                dim.number_format = "@"
        from openpyxl.comments import Comment

        for cell in ("D1", "F1", "G1"):
            wb.active[cell].comment = Comment(
                "Lagerartikel brauchen eine OEM-Nummer oder Hersteller und "
                "Artikelnummer. Der Lieferant ersetzt den Hersteller nicht. "
                "Für eine Mitbestellung ohne Lagerzugang bitte „Für wen“ ausfüllen.",
                "Finanz und Fuhrpark",
            )
        wb.active.freeze_panes = "A2"
    x = io.BytesIO()
    wb.save(x)
    return x.getvalue()


def num(s):
    if isinstance(s, (float, int)):
        return float(s)
    t = str(s or 0).strip().replace("€", "").replace(" ", "").replace("\u00a0", "")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def day(v):
    if isinstance(v, (int, float)):
        v = from_excel(v)
    if isinstance(v, datetime):
        v = v.date()
    if isinstance(v, date):
        return v.isoformat()
    t = str(v).strip()
    if "." in t:
        return datetime.strptime(t, "%d.%m.%Y").date().isoformat()
    return date.fromisoformat(t).isoformat()


def load(db, s, k, b):
    key(s, k)
    check(k in HEAD)
    if k == "tx" and b.get("recover") is True:
        from bank_import import recover
        if b.get("preview"):
            db.execute("SAVEPOINT recovery")
        result = recover(db,s,b)
        if b.get("preview"):
            db.execute("ROLLBACK TO recovery")
            db.execute("RELEASE recovery")
        return result
    offset = b.get("headerRow",1) if k == "tx" else 1
    check(type(offset) is int and 1 <= offset <= 100, "Kopfzeile zwischen 1 und 100 angeben.")
    buf = un64(b["file"])
    if buf.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(buf)) as z:
            check(sum(i.file_size for i in z.infolist()) <= 32000000, "Datei zu groß.")
        wb = load_workbook(io.BytesIO(buf), read_only=True, data_only=True)
        check(
            (wb.active.max_column or 0) <= (1024 if k=="tx" else 100) and (wb.active.max_row or 0) <= 50000+offset,
            "Tabelle zu groß.",
        )
        table = wb.active.values
    else:
        try:
            text = buf.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = buf.decode("cp1252")
        lines = text.splitlines()
        check(len(lines)>=offset, "Kopfzeile fehlt.")
        first = lines[offset-1]
        delimiter = ";" if ";" in first else ("\t" if "\t" in first else ",")
        table = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    for _ in range(offset-1):
        next(table, None)
    header = [str(c or "").strip() for c in next(table, [])]
    if k != "tx":
        header = [c.lower() for c in header]
    else:
        check(any(header) and len(header)<=1024, "Kopfzeile prüfen (maximal 1024 Spalten).")
        if b.get("inspect") is True:
            from bank_import import inspect_columns
            return inspect_columns(db,s,header,table,b)
    check(header, "Leere Datei.")
    if k == "categories":
        from category_catalog import import_pairs
        return import_pairs(db, s, header, table, b)
    if k == "orders":
        if b.get("preview"):
            db.execute("SAVEPOINT order_preview")
        result = import_orders(db, s, header, table, day)
        if b.get("preview"):
            db.execute("ROLLBACK TO order_preview")
            db.execute("RELEASE order_preview")
        return result
    if k == "tx":
        from bank_import import import_bank
        if b.get("preview"):
            db.execute("SAVEPOINT bank_preview")
        result = import_bank(db, s, header, table, b, day, num)
        if b.get("preview"):
            db.execute("ROLLBACK TO bank_preview")
            db.execute("RELEASE bank_preview")
        return result
    cars = {}
    seen = set()
    if k == "parts":
        for c in rows(db, s, "cars"):
            name = c["name"].casefold()
            cars[name] = c["id"] if name not in cars else None
        existing = rows(db, s, k)
        seen = {p["oem"].casefold() for p in existing if p["oem"]}
        variants = {
            (a["maker"].casefold(), a["number"].casefold())
            for p in existing for a in p.get("alternatives", [])
            if a["maker"] and a["number"]
        }
    if k == "fuel":
        seen = {(v["car"], v["date"], v["km"], v["litres"]) for v in rows(db, s, k)}
    skipped = 0
    added = 0
    for i, row in enumerate(table, 2):
        if not any(x != None and str(x).strip() for x in row):
            continue
        check(i <= 50001, "Maximal 50.000 Zeilen.")
        line = dict(zip(header, row))

        def col(*names):
            for name in names:
                if name in line and line[name] != None:
                    return str(line[name]).strip()
            return ""

        try:
            if k == "fuel":
                flag = col("voll getankt", "vollgetankt").lower()
                check(
                    flag in ("", "ja", "nein", "true", "false", "1", "0", "x"),
                    "Voll getankt prüfen.",
                )
                v = dict(
                    date=day(line["datum"]),
                    car=b["target"],
                    km=num(col("kilometerstand", "km")),
                    litres=num(col("liter")),
                    rate=num(col("literpreis eur", "literpreis")),
                    full=flag in ("ja", "true", "1", "x"),
                    note=col("wartung"),
                    trip=num(col("strecke")),
                )
                event = (v["car"], v["date"], v["km"], v["litres"])
                if event in seen:
                    skipped += 1
                    continue
                seen.add(event)
            if k == "parts":
                oem = col("teilenummer", "oem")
                pair = (col("hersteller").casefold(), col("zubehörnummer").casefold())
                if oem.casefold() in seen or (not oem and pair in variants):
                    skipped += 1
                    continue
                if oem:
                    seen.add(oem.casefold())
                if all(pair):
                    variants.add(pair)
                names = [
                    n.strip().casefold()
                    for n in re.split("[,;|]", col("fahrzeuge"))
                    if n.strip()
                ]
                check(
                    all(cars.get(n) for n in names),
                    "Fahrzeug fehlt oder ist nicht eindeutig.",
                )
                v = dict(
                    name=col("bezeichnung"),
                    oem=oem,
                    alternatives=[dict(maker=col("hersteller"), number=col("zubehörnummer"))],
                    aliases=col("vergleichsnummern"),
                    cars=[cars[n] for n in names],
                    stock=num(col("lagerbestand")),
                    unit="Stk.",
                    price=round(num(col("einzelpreis")) * 100),
                    info=" · ".join(
                        col(x)
                        for x in [
                            "kategorie",
                            "abmessungen",
                            "einbauposition",
                            "pr-nummern",
                            "stückliste",
                            "satzstatus",
                        ]
                        if col(x)
                    ),
                )
            put(db, s, k, v)
            added += 1
        except Exception as e:
            check(
                False,
                "Zeile "
                + str(i)
                + ": "
                + getattr(e, "detail", "Werte und Spalten prüfen."),
            )
    check(added + skipped > 0, "Keine Datensätze gefunden.")
    return {"added": added, "skipped": skipped}
