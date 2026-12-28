"""Bank Austria layouts, number formats, repeated rows, rules, undo and fleet checks."""
import base64, io, os, sys, tempfile
from datetime import date, timedelta
from pathlib import Path
from fastapi.testclient import TestClient
from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
tmp = tempfile.TemporaryDirectory()
os.environ.update(FF_DIR=tmp.name, FF_LOCAL="1")
import main
from fastapi import HTTPException
from values import cents, day, decimal


def api(action, status=200, **body):
    r = c.post("/api/" + action, json=body)
    assert r.status_code == status, (action, r.status_code, r.text[:300])
    return r.json()


def get(k):
    return api("list", kinds=[k])[k]


def save(k, status=200, **r):
    return api("save", status, kind=k, value=r)


def pack(data):
    if isinstance(data, list):
        w = Workbook()
        for row in data:
            w.active.append(row)
        f = io.BytesIO()
        w.save(f)
        data = f.getvalue()
    return base64.b64encode(data if isinstance(data, bytes) else data.encode()).decode()


def account(name, **kw):
    return save("accounts", name=name, start="2017-01-01", **kw)


def bank(acc, data, status=200, **kw):
    """Same steps as the app: inspect, then import with the proposed columns."""
    file = pack(data)
    look = api("import", kind="tx", target=acc["id"], file=file, inspect=True)
    kw = dict(columns=look["fields"], header=look["header"], headerRow=look["headerRow"], defer=True) | kw
    return look, api("import", status, kind="tx", target=acc["id"], file=file, **kw)


def of(acc):
    return [t for t in get("tx") if t["account"] == acc["id"]]


for text, value in {"-1.200": -120000, "1.234.567": 123456700, "-1.200,00": -120000, "1,234.56": 123456,
                    "12.50": 1250, "12,5": 1250, "12,50-": -1250, "€ 1 200,10": 120010, "−7": -700,
                    "+350,00": 35000, "EUR 3,00": 300}.items():
    assert cents(text) == value, text
assert cents(-1.2) == -120 and cents(12.340000000000002) == 1234
assert float(decimal("1.599", "decimal")) == 1.599 and decimal("90.000") == 90000
for bad in ["abc", "1,234", "1.2.3", "nan", "1..5"]:
    try:
        cents(bad)
    except HTTPException:
        continue
    raise AssertionError(bad)
for text in ["10.12.2026", "10.12.26", "10/12/2026", "10.12.2026 08:31", "2026-12-10T08:31:00", "2026-12-10"]:
    assert day(text) == "2026-12-10", text
print("PASS numbers and dates")

with TestClient(main.app, client=("127.0.0.1", 1)) as c:
    c.headers["authorization"] = "Bearer " + api("setup", password="demo-bank", pin="1234")["token"]
    api("ping")
    api("unlock", pin="1234")

    # Short layout, UTF-8, with multi-line details.
    a = account("BA kurz")
    short = (
        "Buchungsdatum;Valutadatum;Buchungstext;Interne Notiz;Währung;Betrag;Belegdaten\r\n"
        "02.01.2026;02.01.2026;GEHALT/ACME;;EUR;3.650,00;BG/1\r\n"
        '04.01.2026;04.01.2026;SPAR DANKT  0554P K4 03.01.UM 12.64;;EUR;-1.200;"LASTSCHRIFT\r\nBelegnr.: 1\r\nZeile 3"\r\n'
        "05.01.2026;05.01.2026;CAFE K1;Mit Anna;EUR;-3,20;K1/4\r\n"
        "05.01.2026;05.01.2026;CAFE K1;Mit Anna;EUR;-3,20;K1/4\r\n"
    )
    look, r = bank(a, short)
    assert look["bank"] == "Bank Austria" and look["headerRow"] == 1
    assert r["added"] == 4 and not r["duplicates"]
    tx = of(a)
    assert [t["amount"] for t in tx] == [365000, -120000, -320, -320]
    assert "Belegnr.: 1" in tx[1]["note"] and tx[2]["note"] == "K1/4\nNotiz: Mit Anna"
    # The next export overlaps and holds a third identical booking.
    more = short + "05.01.2026;05.01.2026;CAFE  k1;Mit Anna;EUR;-3,20;K1/4\r\n06.01.2026;06.01.2026;BILLA;;EUR;-7,00;\r\n"
    _, r = bank(a, more, preview=True)
    assert r["added"] == 2 and [d["row"] for d in r["duplicates"]] == [2, 3, 4, 5]
    assert len(of(a)) == 4
    # A renamed booking is still recognised.
    save("tx", **dict(tx[0], name="Mein Gehalt", category=save("categories", parent="Einkommen", name="Gehalt")["id"]))
    assert bank(a, more)[1]["added"] == 2
    assert bank(a, more)[1]["added"] == 0
    assert bank(a, more, keep=[7])[1]["added"] == 1
    print("PASS Bank Austria, short layout, overlapping export")

    # Older layout with 15 columns, Latin-1 and slashes. The receipt number is not a bank ID.
    b = account("BA lang")
    long = (
        "Buchungsdatum;Valutadatum;Buchungstext ;Interne Notiz;Währung;Betrag;Belegdaten;Belegnummer;"
        "Auftraggebername-;Auftraggeberkonto;Auftraggeber BLZ;Empfängername;Empfängerkonto;Empfänger BLZ;Zahlungsgrund;\r\n"
        "22/02/2013;22/02/2013;ÜBERWEISUNG;;EUR;-10,55;x;77;Ich;AT1;12000;Müller GmbH;AT2;12000;Rechnung 5;\r\n"
        "23/02/2013;23/02/2013;ÜBERWEISUNG;;EUR;-20,00;x;77;Ich;AT1;12000;Huber;AT2;12000;Miete;\r\n"
    ).encode("cp1252")
    look, r = bank(b, long)
    assert look["bank"] and r["added"] == 2 and "id" not in look["fields"]
    assert of(b)[0]["name"] == "ÜBERWEISUNG" and of(b)[0]["date"] == "2013-02-22"
    assert of(b)[0]["note"] == "Rechnung 5\nx\nEmpfänger: Müller GmbH"
    _, r = bank(b, short.replace(";EUR;-3,20", ";USD;-3,20"), 400)
    assert "Zeile 4" in r["error"] and "USD" in r["error"] and len(of(b)) == 2
    print("PASS Bank Austria, long layout, encoding, currency")

    # Excel 97 export with 17 columns. The purpose is empty, the receipt holds the details.
    import xlwt
    names = ("EZ;Buchungsdatum;Valutadatum;Buchungstext;Interne Notiz;Währung;Betrag;Belegdaten;Belegnummer;Auftraggebername;"
             "Auftraggeberkonto;Auftraggeber BIC;Empfängername;Empfängerkonto;Empfänger BIC;Verwendungszweck;Referenz").split(";")
    receipt = "SEPA-AUFTRAGSBESTÄTIGUNG\n          Belegnr.: 1.2\n\n Zahlungsempf.: Erika Muster          !\n          !\n    ID:     !\n Zahlungsgrund: MIETE      !\n"
    def xls(lines):
        book = xlwt.Workbook()
        sheet = book.add_sheet("ExportXLS")
        style = xlwt.easyxf(num_format_str="DD.MM.YYYY")
        for x, n in enumerate(names):
            sheet.write(0, x, n)
        for y, (d, text, amount, details) in enumerate(lines, 1):
            sheet.write(y, 1, d, style)
            sheet.write(y, 2, d, style)
            for x, v in ((3, text), (5, "EUR"), (6, amount), (7, details)):
                sheet.write(y, x, v)
        f = io.BytesIO()
        book.save(f)
        return f.getvalue()
    e = account("Excel 97")
    d_ = lambda n: date(2026, 11, n)
    old = [(d_(3), "Laden            9.11", -5.5, ""), (d_(3), "Laden            9.11", -5.5, ""), (d_(2), "DA-NR.: 0000001 zG/ ", -750, receipt), (d_(1), "Anfang", 10, "")]
    look, r = bank(e, xls(old), resume=True)
    assert look["bank"] and r["added"] == 4 and not r["duplicates"]
    rent = next(t for t in of(e) if t["amount"] == -75000)
    assert rent["note"] == "SEPA-AUFTRAGSBESTÄTIGUNG\nBelegnr.: 1.2\nZahlungsempf.: Erika Muster\nZahlungsgrund: MIETE"
    from learning import merchant
    assert merchant(rent) == ("-erika muster miete", True)
    # The next export continues, in both orders. A third equal one on the last day is new.
    new = [(d_(5), "Neu", -1, ""), (d_(3), "Laden            9.11", -5.5, ""), (d_(3), "Spät", -2, "")] + old
    for order in (new, new[::-1]):
        r = bank(e, xls(order), resume=True, preview=True)[1]
        assert r["added"] == 3 and r["skipped"] == 4 and r["lastImport"] == "2026-11-03", r
        assert {x["reason"] for x in r["duplicates"]} == {"content"}
    # Same day and amount with another text, and one that is missing in between.
    odd = [(d_(2), "Dauerauftrag Miete", -750, ""), (d_(2), "Vergessen", -7, ""), (d_(4), "Neu", -7, "")]
    r = bank(e, xls(odd), resume=True)[1]
    assert r["added"] == 1 and [(x["row"], x["reason"]) for x in r["duplicates"]] == [(2, "similar"), (3, "gap")]
    assert bank(e, xls(odd), resume=True, keep=[3])[1]["added"] == 1
    # Older statements before the first import are complete.
    assert bank(e, xls([(date(2025, 1, 1), "Alt", -1, "")]), resume=True)[1]["added"] == 1
    assert "nicht gelesen" in api("import", 400, kind="tx", target=e["id"], file=pack(b"\xd0\xcf\x11\xe0kaputt"), inspect=True)["error"]
    print("PASS Excel 97, continue after the last import")

    # No header, debit and credit columns, UTF-16, notes around the table.
    d = account("Andere")
    raw = '05.12.2026;"HOFER DANKT";05.12.2026;-12,30;EUR;05.12.2026 08:00:00:123\n06.12.2026;"LOHN";06.12.2026;900,00;EUR;x\n'
    look, r = bank(d, raw)
    assert look["headerRow"] == 0 and r["added"] == 2 and of(d)[0]["amount"] == -1230
    e = account("Soll Haben")
    table = "Konto AT12\n\nDatum\tBuchungstext\tSoll\tHaben\n10.12.26\tMiete\t800,00\t\n11/12/2026\tLohn\t\t1.900,00\nSaldo\t\t\t1.100,00\n"
    look, r = bank(e, table.encode("utf-16"))
    assert look["headerRow"] == 3 and r["added"] == 2 and r["ignored"] == [6]
    assert [t["amount"] for t in of(e)] == [-80000, 190000]
    assert "Zeile 2" in bank(e, "Datum;Buchungstext;Betrag\n;Ohne Datum;-5,00\n", 400)[1]["error"]
    assert "Zeile 2" in bank(e, "Datum;Buchungstext;Betrag\n01.01.2099;Zukunft;-5,00\n", 400)[1]["error"]
    look, r = bank(e, [["Datum", "Buchungstext", "Betrag"], [date(2026, 12, 3), "Excel", -1.5], ["Summe", None, -1.5]])
    assert r["added"] == 1 and r["ignored"] == [3]
    print("PASS no header, debit and credit, UTF-16, totals")

    # The headings of the existing spreadsheet. "Lastschrift" holds signed amounts.
    h = account("Tabelle")
    for name in ("Eins", "Zwei"):
        save("categories", parent="Test", name=name)
    look, r = bank(h, [["ID", "Datum", "Buchungstext", "Lastschrift", "Kategorie", "Unterkategorie", "Verwendungszweck", 100],
                       [1, date(2020, 1, 2), "A", -12.34, "Test", "Eins", "x", 87.66],
                       [2, date(2020, 1, 3), "B", 1200, "Test", "Zwei", None, 1287.66]])
    assert r["added"] == 2 and not r["unassigned"] and [t["amount"] for t in of(h)] == [-1234, 120000]

    # Same bank ID with different content must not vanish.
    g = account("IDs")
    ids = "ID;Datum;Buchungstext;Betrag\n1;01.12.2026;A;-1,00\n1;02.12.2026;B;-2,00\n2;03.12.2026;C;-3,00\n3;03.12.2026;C;-3,00\n"
    assert bank(g, ids)[1]["added"] == 4 and bank(g, ids)[1]["skipped"] == 4

    # Rules, undo and savings without a target.
    f = account("Regeln")
    food = save("categories", parent="Haushalt", name="Lebensmittel")
    fun = save("categories", parent="Haushalt", name="Café")
    saving = save("categories", parent="Sparen", name="Sparen")
    head = "Datum;Buchungstext;Betrag;Hauptkategorie;Unterkategorie\n"
    r = bank(f, head + "01.12.2026;HOFER DANKT 0412;-5,00;;\n02.12.2026;Rücklage;-50,00;Sparen;Sparen\n")[1]
    assert r["added"] == 2 and r["unassigned"] == 2 and r["savingsOpen"] == 1
    done = api("rule", value=dict(name="hofer", category=food["id"]))
    assert {t["id"] for t in get("tx") if t["category"] == food["id"]} == set(done["changed"]) and len(done["changed"]) == 2
    save("rules", 400, name=" HOFER ", category=fun["id"])
    save("rules", name="Hofer Café", category=fun["id"])
    r = bank(f, head + "03.12.2026;HOFER DANKT 0977;-6,00;;\n04.12.2026;Hofer  Café;-2,00;;\n05.12.2026;HOFER;-1,00;Haushalt;Café\n")[1]
    assert r["automatic"] == 2 and not r["unassigned"]
    assert [t["category"] for t in of(f)[-3:]] == [food["id"], fun["id"], fun["id"]]
    row = of(f)[-3]
    api("unassign", changes=[dict(id=row["id"], rev=row["rev"])])
    api("unassign", 409, changes=[dict(id=row["id"], rev=row["rev"])])
    assert not of(f)[-3]["category"]
    target = account("Mein Sparkonto")
    before = get("tx")
    open_ = next(t for t in of(f) if t["name"] == "Rücklage")
    api("bulk", category=saving["id"], changes=[dict(id=open_["id"], rev=open_["rev"])])
    assert of(target)[0]["amount"] == 5000
    other = of(target)[0]
    api("unassign", 400, changes=[dict(id=other["id"], rev=other["rev"])])
    now = next(t for t in of(f) if t["name"] == "Rücklage")
    api("unassign", changes=[dict(id=now["id"], rev=now["rev"])])
    assert not of(target)
    strip = lambda rows: [{k: v for k, v in t.items() if k != "rev"} for t in rows]
    assert strip(before) == strip(get("tx"))
    print("PASS rules, undo, savings, bank IDs")

    # Learning from earlier bookings.
    j = account("Lernen")
    head = "Datum;Buchungstext;Betrag;Hauptkategorie;Unterkategorie\n"
    past = "".join(f"0{i}.10.2026;{t};-{i},00;Haushalt;{k}\n" for i in range(1, 4) for t, k in [
        (f"BILLA DANKT 04{i} K1 0{i}.10.", "Lebensmittel"), (f"AMZN Mktp DE 30{i}-1", "Lebensmittel"),
        (f"PAYPAL *Shop {i}", "Lebensmittel"), ("ÜBERWEISUNG", "Lebensmittel"), (f"KINO {i}", "Café")])
    past += "04.10.2026;KINO 4;-5,00;Haushalt;Lebensmittel\n05.10.2026;BIPA 1;-5,00;Haushalt;Café\n06.10.2026;BIPA 2;-5,00;Haushalt;Café\n"
    assert not bank(j, head + past)[1]["unassigned"]
    late = "".join(f"0{i}.11.2026;{t};{v},00;;\n" for i, (t, v) in enumerate([
        ("BILLA DANKT 0999 K1 30.10.", -7), ("AMZN Mktp DE 305-1", -7), ("PAYPAL *Shop 9", -7), ("ÜBERWEISUNG", -7),
        ("KINO 9", -7), ("BIPA 3", -7), ("BILLA DANKT 0999", 7)], 1))
    r = bank(j, head + late, learn=True, preview=True)[1]
    assert r["unassigned"] == 6 and [(x["name"], x["count"]) for x in r["learned"]] == [("billa dankt", 1)]
    assert bank(j, head + late)[1]["unassigned"] == 7
    r = api("learn", target=j["id"], preview=True)
    assert r["updated"] == 1 and not any(t["learned"] for t in get("tx"))
    assert api("learn", target=j["id"]) == r and api("learn", target=j["id"])["updated"] == 0
    hit = next(t for t in get("tx") if t["learned"])
    assert hit["category"] == food["id"] and "0999" in hit["name"] and hit["amount"] == -700
    # Correcting it makes the merchant ambiguous.
    assert not save("tx", **dict(hit, category=fun["id"]))["learned"]
    r = bank(j, head + "20.11.2026;BILLA DANKT 5;-1,00;;\n21.11.2026;BILLA DANKT 6;-1,00;Haushalt;Lebensmittel\n", learn=True)[1]
    assert r["unassigned"] == 1 and not r["learned"]
    # Policies of one insurer are told apart by the number in the purpose. Invoices are not.
    u = account("Polizzen")
    auto, home = save("categories", parent="Versicherung", name="Auto"), save("categories", parent="Versicherung", name="Haushalt")
    head = "Datum;Buchungstext;Betrag;Hauptkategorie;Unterkategorie;Verwendungszweck\n"
    def policy(day, no, sub="", text="UNIQA OESTERREICH", bill=0):
        main_ = "Versicherung" if sub else ""
        return f"{day};{text};-50,00;{main_};{sub};Polizze {no} Prämie {day[3:]} Mandat AT55ZZZ00000012345 Rechnung {700000 + bill} vom {day}\n"
    past = "".join(policy(f"0{m}.0{m}.2026", no, sub, bill=10 * m + k) for m in range(1, 5)
                   for k, (no, sub) in enumerate([("2104/001234-5", "Auto"), ("2104/009999-1", "Haushalt")]))
    past += "".join(policy(f"1{m}.0{m}.2026", "88 123 4", "Auto", "SEPA LASTSCHRIFT", 90 + m) for m in range(1, 4))
    assert not bank(u, head + past)[1]["unassigned"]
    new = [policy("01.06.2026", "2104/001234-5", bill=60), policy("01.06.2026", "2104/009999-1", bill=61),
           policy("01.06.2026", "2104/007777-7", bill=62), policy("02.06.2026", "88 123 4", "", "SEPA LASTSCHRIFT", 63)]
    r = bank(u, head + "".join(new), learn=True)[1]
    assert [t["category"] for t in of(u)[-4:]] == [auto["id"], home["id"], "", auto["id"]], r["learned"]
    hints = api("suggest", target=u["id"])
    assert len(hints) == 1
    v = account("Rechnungen")
    past = "".join(f"0{m}.0{m}.2026;WIEN ENERGIE;-9,00;Versicherung;Haushalt;Kundennummer 5551234 Rechnung 90000{m} vom 0{m}.0{m}.2026\n" for m in range(1, 4))
    bank(v, head + past)
    bank(v, head + "05.05.2026;WIEN ENERGIE;-8,00;;;Kundennummer 5551234 Rechnung 900009 vom 05.05.2026\n", learn=True)
    assert of(v)[-1]["category"] == home["id"] and of(v)[-1]["learned"]
    print("PASS learning, policies, invoices, Amazon and PayPal excluded")

    # Bookings stored by an earlier version lack the newer fields. Plates tell contracts apart.
    w = account("Altbestand")
    kfz = "{};SEPA Lastschrift a/VERSICHERER AG;-{},00;{};{};WECHSELKZ {},inkl.mot.bez.VersSt. 12,34\n"
    plated = "Datum;Buchungstext;Betrag;Hauptkategorie;Unterkategorie;Verwendungszweck\n"
    plated += "".join(
        kfz.format(f"0{m}.0{m}.2026", 40 + m, *(("Haushalt", "Lebensmittel") if m < 4 else ("", "")), "XX-123AB")
        + kfz.format(f"1{m}.0{m}.2026", 60 + m, *(("Haushalt", "Café") if m < 4 else ("", "")), "XX-987CD")
        for m in range(1, 6))
    bank(w, plated)
    with main.v.database(True) as db:
        s = next(iter(main.v.sessions.values()))
        for r in db.execute("SELECT * FROM records WHERE kind='tx'").fetchall():
            label = f"tx/{r['id']}/{r['rev']}"
            old = main.v.unpack(s["finance"], r["payload"], label)
            for name in ("learned", "importMain", "importSub", "importKey", "sourceRef"):
                old.pop(name, None)
            db.execute("UPDATE records SET payload=? WHERE id=?", (main.v.seal(s["finance"], old, label), r["id"]))
    r = api("learn", target=w["id"])
    assert r["updated"] == 4 and not r["open"], r
    names = {c["id"]: c["name"] for c in get("categories")}
    assert all(names[t["category"]] == ("Lebensmittel" if "XX-123AB" in t["note"] else "Café") for t in of(w))
    r = bank(w, plated.splitlines()[0] + "\n" + kfz.format("20.06.2026", 1, "", "", "XX-555EF"), learn=True)[1]
    assert r["unassigned"] == 1 and api("learn", target=w["id"])["open"] == {"few": 1}
    print("PASS bookings of earlier versions, plates")

    head = "Datum;Buchungstext;Betrag;Hauptkategorie;Unterkategorie\n"
    # Insurance payments find the plate in the fleet, whatever the spelling.
    p1, p2 = save("plates", name="xx 123 ab"), save("plates", name="Wechselkennzeichen XX-987CD")
    save("plates", name="Anhänger")
    r = api("insurance", preview=True)
    assert r["linked"] == 10 and r["plates"] == 2 and not get("matches"), r
    skip = r["rows"][0]["id"]
    api("insurance", only=[x["id"] for x in r["rows"][1:]])
    by = {t["id"]: t for t in get("tx")}
    assert all(("XX-123AB" in by[m["tx"]]["note"]) == (m["target"] == p1["id"]) for m in get("matches"))
    # An unticked or released one is offered again, but not linked by itself.
    r = api("insurance", preview=True)
    assert r["linked"] == 0 and [(x["id"], x["off"]) for x in r["rows"]] == [(skip, True)]
    m = get("matches")[0]
    api("delete", kind="matches", value=m)
    assert api("insurance")["linked"] == 0 and len(get("matches")) == 8
    api("match", pairs=[dict(tx=m["tx"], target=m["target"])], release=[])
    more = [("ASFINAG Maut", -9, "Kennzeichen XX-123AB"), ("UNIQA", -9, "KZ XX 123 AB und XX-987CD"),
            ("UNIQA", -9, "KZ XX-123ABC"), ("UNIQA", 9, "KZ XX-123AB"), ("UNIQA", -9, "KZ XX123AB")]
    bank(w, "Datum;Buchungstext;Betrag;Verwendungszweck\n" + "".join(
        f"2{i}.06.2026;{n};{a},00;{note}\n" for i, (n, a, note) in enumerate(more)))
    assert [x["plate"] for x in api("insurance", preview=True)["rows"] if not x["off"]] == ["xx 123 ab"]
    assert api("insurance")["linked"] == 1 and len(get("matches")) == 10
    print("PASS insurance payments by plate")

    # Ticks: unticked bookings stay open. Terminal numbers do not separate branches.
    g = account("Haken")
    shop = "Datum;Buchungstext;Betrag;Hauptkategorie;Unterkategorie;Verwendungszweck\n"
    pos = lambda d, terminal, sub="": f"{d}.03.2026;POS KRAEMER DANKT WIEN;-{d},00;{'Haushalt' if sub else ''};{sub};Terminal {terminal}\n"
    bank(g, shop + "".join(pos(d, "0001111", "Lebensmittel") for d in range(10, 14)) + pos(14, "0002222") + pos(15, "0001111"))
    r = api("learn", target=g["id"], preview=True)
    assert [x["group"] for x in r["rows"]] == ["kraemer dankt wien → Haushalt / Lebensmittel"] * 2, r["rows"]
    keep_, drop = [x["id"] for x in r["rows"]]
    assert api("learn", target=g["id"], only=[keep_])["updated"] == 1
    r = api("learn", target=g["id"], preview=True)
    assert [(x["id"], x["off"]) for x in r["rows"]] == [(drop, True)]
    new = shop + pos(16, "0003333") + pos(17, "0004444")
    rows_ = bank(g, new, learn=True, preview=True)[1]["learnedRows"]
    r = bank(g, new, learn=True, decline=[int(rows_[0]["id"])])[1]
    assert r["added"] == 2 and r["unassigned"] == 1 and len(r["learnedRows"]) == 2
    print("PASS ticked lists, terminal numbers")

    # Transfers by hand: two accounts with one savings account each.
    api("start-empty", password="demo-bank", confirmation="LEER", counts=api("reset-info")["counts"])
    c.headers["authorization"] = "Bearer " + api("login", password="demo-bank")["token"]
    api("unlock", pin="1234")
    s1, s2 = account("Sparkonto Eins"), account("Rücklage Zwei")
    k1, k2 = account("Giro Eins", savings=s1["id"]), account("Giro Zwei", savings=s2["id"])
    head = "Datum;Buchungstext;Betrag\n"
    bank(k1, head + "01.12.2026;An Zwei;-100,00\n02.12.2026;Sparen;-40,00\n")
    bank(k2, head + "03.12.2026;Von Eins;100,00\n03.12.2026;Fremd;99,00\n")
    ref = lambda t: dict(id=t["id"], rev=t["rev"])
    start = strip(get("tx"))
    a1, a2 = of(k1)
    b1, b2 = of(k2)
    api("pair", 400, value=ref(a1), to=k2["id"], partner=ref(b2))
    for wrong in (s2, k1):
        api("pair", 400, value=ref(a1), to=wrong["id"])
    x1, x2 = api("pair", value=ref(a1), to=k2["id"], partner=ref(b1))
    assert x1["bankId"] == "pair:" + x2["id"] and x2["bankId"] == "pair:" + x1["id"] and len(get("tx")) == 4
    api("pair", 400, value=ref(x1), to=k2["id"])
    assert bank(k2, head + "03.12.2026;Von Eins;100,00\n")[1]["duplicates"]
    y1, y2 = api("pair", value=ref(a2), to=s1["id"])
    assert of(s1)[0]["amount"] == 4000 and len(get("tx")) == 5
    # The statement of the savings account does not add it again.
    assert bank(s1, head + "02.12.2026;Gutschrift;40,00\n")[1]["duplicates"][0]["reason"] == "pair"
    api("unpair", value=ref(y2))
    api("unpair", value=ref(x2))
    assert strip(get("tx")) == start
    day_ = dict(amount=100, date="2026-12-05")
    api("transfer", value=dict(day_, account=s1["id"], to=k1["id"]))
    api("transfer", value=dict(day_, account=k1["id"], to=k2["id"]))
    for wrong in ((s1, s2), (s1, k2), (k1, s2), (s2, k1)):
        assert "verknüpften" in api("transfer", 400, value=dict(day_, account=wrong[0]["id"], to=wrong[1]["id"]))["error"]
    manual = next(t for t in of(k1) if t["amount"] == -100)
    api("unpair", 400, value=ref(manual))
    print("PASS transfers by hand and savings links")
    food, fun = [save("categories", parent="Haushalt", name=n) for n in ("Lebensmittel", "Café")]
    f = account("Neu")
    for n, cat in enumerate((food, fun)):
        save("tx", account=f["id"], date="2026-12-01", name=f"T{n}", amount=-100, category=cat["id"])
    for n in ("a1", "b2"):
        save("rules", name=n, category=fun["id"])

    # A locked category stays on old bookings and is refused for new ones.
    save("categories", **dict(food, approved=False))
    t = next(t for t in get("tx") if t["category"] == food["id"])
    assert save("tx", **dict(t, note="geändert"))["category"] == food["id"]
    other = next(t for t in get("tx") if t["category"] == fun["id"])
    save("tx", 400, **dict(other, category=food["id"]))
    assert bank(f, head + "09.12.2026;HOFER;-9,00;;\n")[1]["unassigned"] == 1
    backup = api("backup", password="sicher-123")
    kinds = {k: len(get(k)) for k in main.l.FIELDS}
    api("restore", password="demo-bank", backup=backup, backupPassword="sicher-123")
    c.headers["authorization"] = "Bearer " + api("login", password="demo-bank")["token"]
    api("unlock", pin="1234")
    assert kinds == {k: len(get(k)) for k in main.l.FIELDS} and kinds["rules"] == 2

    # Fuel.
    car = save("cars", name="Wagen")
    def load(kind, data, status=200, **kw):
        return api("import", status, kind=kind, file=pack(data), target=car["id"], **kw)
    fuel = "Datum;Kilometerstand;Strecke;Liter;Literpreis EUR;Voll getankt;Wartung\n01.12.2026;90.000;1.050;41,25;1,599;ja;\n10.12.26;90650;650;40.125;1.499;voll;\n"
    p = load("fuel", fuel, preview=True)
    assert p["added"] == 2 and p["km"] == [90000, 90650] and p["dates"] == ["2026-12-01", "2026-12-10"] and not get("fuel")
    assert load("fuel", fuel) == p and load("fuel", fuel)["skipped"] == 2
    x, y = get("fuel")
    assert (x["km"], x["trip"], x["litres"], x["rate"]) == (90000, 1050, 41.25, 1.599)
    assert (y["litres"], y["rate"], y["full"]) == (40.125, 1.499, True)
    assert load("fuel", [["Datum", "Kilometerstand", "Liter", "Literpreis EUR"], [date(2026, 12, 20), 91000, 38.123, 1.555]])["added"] == 1
    assert get("fuel")[-1]["litres"] == 38.123
    assert "Literpreis" in load("fuel", "Datum;KM;Liter\n01.12.2026;5;5\n", 400)["error"]
    save("fuel", 400, **dict(x, km=0))
    save("fuel", 400, **dict(x, date=(date.today() + timedelta(days=900)).isoformat()))
    save("fuel", **dict(x, km=90001))
    print("PASS locks, backup with rules, fuel")

    # Parts and orders.
    parts = "Bezeichnung;Teilenummer;Lagerbestand;Einzelpreis;Hersteller;Zubehörnummer\nTurbo;OE-1;2;1.250;;\nNochmal;oe 1;9;1;;\n"
    assert load("parts", parts)["skipped"] == 1
    turbo = get("parts")[0]
    assert turbo["price"] == 125000 and turbo["stock"] == 2
    assert "eindeutig" in load("parts", "Bezeichnung;Teilenummer;Lagerbestand\nX;Y1;1.500\n", 400)["error"]
    save("parts", 400, name="Doppelt", oem="oe1")
    save("parts", **dict(turbo, name="Turbolader"))
    head = "Lieferant;Bestellnummer;Datum;OEM-Nummer;Bezeichnung;Menge;Einzelpreis;Rabatt\n"
    r = load("orders", head + "H;1;01.12.2026;OE-1;Turbo;1;1.250;\n")
    assert get("orders")[0]["items"][0]["price"] == 125000 and get("parts")[0]["stock"] == 3
    r = load("orders", head + "H;1;01.12.2026;OE-1;Turbo;1;1.250;\nH;1;01.12.2026;OE-7;Neu;1;5;\n")
    assert r["added"] == 0 and r["grown"] == ["1"]
    assert "Rabatt" in load("orders", head + "H;2;01.12.2026;OE-1;Turbo;1;5;50\n", 400)["error"]
    assert "eindeutig" in load("orders", head + "H;2;01.12.2026;OE-1;Turbo;1.500;5;\n", 400)["error"]
    xl = [head.strip().split(";"), ["H", "3", date(2026, 12, 2), "OE-1", "Turbo", 1.125, 5.5, None]]
    assert load("orders", xl)["added"] == 1 and get("orders")[-1]["items"][0]["qty"] == 1.125
    o = get("orders")[0]
    save("orders", 400, **dict(o, discount=10**7))
    err = save("service", 400, car=car["id"], date="2026-12-05", name="S", items=[dict(part=turbo["id"], qty=99, price=1)])
    assert "Turbolader" in err["error"] and get("parts")[0]["stock"] == 4.125
    s = save("service", car=car["id"], date="2026-12-05", name="S", items=[dict(part=turbo["id"], qty=4, price=1)])
    assert "Lagerbestand" in api("delete", 400, kind="orders", value=o)["error"]
    save("service", **dict(s, items=[dict(part=turbo["id"], qty=1, price=1)]))
    assert get("parts")[0]["stock"] == 3.125
    api("delete", kind="orders", value=o)
    assert get("parts")[0]["stock"] == 2.125
    print("PASS parts, orders, discount, stock")
