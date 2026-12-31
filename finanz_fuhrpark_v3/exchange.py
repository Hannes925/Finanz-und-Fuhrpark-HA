import os, io, csv, re, zipfile
from openpyxl import Workbook, load_workbook
from vault import b64, un64, derive, seal, unpack, check
from ledger import rows, put, FIELDS, FIN, key

from order_import import HEADER, code, import_orders
from values import day, decimal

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
    d.setdefault("rules", [])  # Sicherungen bis 3.1.16
    check(set(d) == set(FIELDS))
    for k in [
        "freight",
        "plates",
        "cars",
        "accounts",
        "categories",
        "rules",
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


def text_table(buf):
    if buf.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = buf.decode("utf-16")
    elif buf[:200].count(0) > len(buf[:200]) // 4:
        text = buf.decode("utf-16-le" if buf[1:2] == b"\0" else "utf-16-be")
    else:
        try:
            text = buf.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = buf.decode("cp1252", "replace")
    head = text[:20000]
    # The separator that splits the most lines wins. Commas also occur in amounts.
    lines = [x for x in head.splitlines()[:30] if x.strip()]
    score = {d: sum(d in x for x in lines) for d in ";\t,"}
    delimiter = max(";\t,", key=lambda d: (score[d], d != ","))
    if delimiter == "," and any(score[d] >= len(lines) / 2 for d in ";\t"):
        delimiter = max(";\t", key=score.get)
    try:
        yield from csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    except csv.Error:
        check(False, "CSV-Datei ist beschädigt. Anführungszeichen prüfen.")


def old_excel(buf, columns, lines):
    """Excel 97-2003, the format Bank Austria exports."""
    import xlrd
    try:
        book = xlrd.open_workbook(file_contents=buf, logfile=io.StringIO(), on_demand=True)
        sheet = book.sheet_by_index(0)
    except Exception:
        check(False, "Excel-Datei konnte nicht gelesen werden. Bitte in Excel als .xlsx speichern.")
    check(sheet.ncols <= columns and sheet.nrows <= lines, "Tabelle zu groß.")

    def value(c):
        if c.ctype == xlrd.XL_CELL_DATE:
            return xlrd.xldate_as_datetime(c.value, book.datemode)
        if c.ctype == xlrd.XL_CELL_NUMBER:
            return int(c.value) if c.value == int(c.value) else c.value
        return c.value if c.ctype == xlrd.XL_CELL_TEXT else None

    return (tuple(map(value, sheet.row(r))) for r in range(sheet.nrows))


def previewed(db, on, fn):
    """Run an import completely, then undo it for a preview."""
    if not on:
        return fn()
    db.execute("SAVEPOINT preview")
    result = fn()
    db.execute("ROLLBACK TO preview")
    db.execute("RELEASE preview")
    return result


def load(db, s, k, b):
    key(s, k)
    check(k in HEAD)
    if k == "tx" and b.get("recover") is True:
        from bank_import import recover
        return previewed(db, b.get("preview"), lambda: recover(db, s, b))
    inspecting = k == "tx" and b.get("inspect") is True
    offset = b.get("headerRow", None if inspecting else 1) if k == "tx" else 1
    check(offset is None or type(offset) is int and 0 <= offset <= 100,
          "Kopfzeile zwischen 1 und 100 angeben.")
    buf = un64(b["file"])
    check(buf, "Die Datei ist leer.")
    if buf.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(buf)) as z:
            check(sum(i.file_size for i in z.infolist()) <= 32000000, "Datei zu groß.")
        wb = load_workbook(io.BytesIO(buf), read_only=True, data_only=True)
        check(
            (wb.active.max_column or 0) <= (1024 if k == "tx" else 100)
            and (wb.active.max_row or 0) <= 50000 + (offset or 100),
            "Tabelle zu groß.",
        )
        table = iter(wb.active.values)
    elif buf.startswith(b"\xd0\xcf\x11\xe0"):
        table = old_excel(buf, 1024 if k == "tx" else 100, 50000 + (offset or 100))
    else:
        table = text_table(buf)
    if k == "tx":
        from bank_import import import_bank, inspect_columns, open_table
        if inspecting:
            return inspect_columns(db, s, table, offset, b)
        header, table = open_table(table, offset)
        return previewed(db, b.get("preview"), lambda: import_bank(db, s, header, table, b))
    header = [str(c or "").strip().lower() for c in next(table, [])]
    check(any(header), "Leere Datei.")
    if k == "categories":
        from category_catalog import import_pairs
        return import_pairs(db, s, header, table, b)
    if k == "parts":
        from screw_import import import_screws, is_screw_table
        if is_screw_table(header):
            return previewed(db, b.get("preview"), lambda: import_screws(db, s, header, table, b.get("only")))
    if k == "orders":
        return previewed(db, b.get("preview"), lambda: import_orders(
            db, s, header, table, old_used=b.get("oldUsed") is True, only=b.get("only")))
    return previewed(db, b.get("preview"), lambda: import_simple(db, s, k, b, header, table))


NEEDED = {
    "fuel": [("datum",), ("kilometerstand", "km"), ("liter",), ("literpreis eur", "literpreis")],
    "parts": [("bezeichnung",)],
}


def import_simple(db, s, k, b, header, table):
    missing = [n[0].capitalize() for n in NEEDED[k] if not set(n) & set(header)]
    check(not missing, "Spalte fehlt: " + ", ".join(missing) + ". Bitte die Vorlage verwenden.")
    dates, readings, value = [], [], 0
    cars = {}
    seen = set()
    if k == "parts":
        for c in rows(db, s, "cars"):
            name = c["name"].casefold()
            cars[name] = c["id"] if name not in cars else None
        existing = rows(db, s, k)
        seen = {code(p["oem"]) for p in existing if p["oem"]}
        variants = {
            (code(a["maker"]), code(a["number"]))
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

        def cell(*names):
            """Keep Excel numbers as they are. Only text needs interpretation."""
            return next((line[n] for n in names if line.get(n) not in (None, "")), "")

        try:
            if k == "fuel":
                flag = col("voll getankt", "vollgetankt").lower()
                check(
                    flag in ("", "ja", "nein", "true", "false", "1", "0", "x", "voll", "teil"),
                    "Voll getankt prüfen.",
                )
                v = dict(
                    date=day(cell("datum")),
                    car=b["target"],
                    km=float(decimal(cell("kilometerstand", "km"))),
                    litres=float(decimal(cell("liter"), "decimal")),
                    rate=float(decimal(cell("literpreis eur", "literpreis"), "decimal")),
                    full=flag in ("ja", "true", "1", "x", "voll"),
                    note=col("wartung"),
                    trip=float(decimal(cell("strecke"))),
                )
                event = (v["car"], v["date"], v["km"], v["litres"])
                if event in seen:
                    skipped += 1
                    continue
                seen.add(event)
                dates.append(v["date"])
                readings.append(v["km"])
                value += round(v["litres"] * v["rate"] * 100)
            if k == "parts":
                oem = col("teilenummer", "oem")
                pair = (code(col("hersteller")), code(col("zubehörnummer")))
                if code(oem) in seen or (not oem and pair in variants):
                    skipped += 1
                    continue
                if code(oem):
                    seen.add(code(oem))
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
                    stock=float(decimal(cell("lagerbestand"), "ask")),
                    unit="Stk.",
                    price=round(decimal(cell("einzelpreis")) * 100),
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
                value += round(v["stock"] * v["price"])
            put(db, s, k, v, k == "parts")  # Duplicates were checked above.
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
    result = {"added": added, "skipped": skipped, "value": value}
    if dates:
        result.update(dates=[min(dates), max(dates)], km=[min(readings), max(readings)])
    return result
