"""PDF invoices: dealers, matching parts, review in the browser. All data is invented."""
import base64, io, os, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from fastapi.testclient import TestClient
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
tmp = tempfile.TemporaryDirectory()
os.environ.update(FF_DIR=tmp.name, FF_LOCAL="1")


def pdf(*pages):
    f = io.BytesIO()
    c = Canvas(f, pagesize=(1100, 800))
    for text in pages:
        c.setFont("Courier", 9)
        for y, line in enumerate(text.split("\n")):
            # Cells as separate runs, as real invoices have them.
            x = 0
            for cell in line.split("  "):
                if cell.strip():
                    c.drawString(20 + x * 5.4, 780 - y * 12, cell)
                x += len(cell) + 2
        c.showPage()
    c.save()
    return f.getvalue()


AUTODOC = """Rechnung / Lieferschein
Rechnungsnummer: 100200
Rechnungsdatum: 18.02.2021
Bestelldatum: 15.02.2021
Auftragsnummer: 300400
  Pos.  Art.-Nr.      Bezeichnung          Zolltarif-Nr.   Gewicht    Menge     Einzelpreis    Summe netto
   1.   AB 12D        Ölfilter             84212300        0,160      1         10,004 €       10,00 €
   2.   XY00700       Pleuelschraube       84099900        0,022      8         2,037 €        16,30 €
                      lang
                                           Versand netto                                       5,00 €
                                           Gesamt netto                                        31,30 €
                                           MwSt. 20 %                                          6,26 €
                                           Gesamtbetrag                                        37,56 €
Autodoc GmbH   www.auto-doc.at"""
HEAD = """Rechnung: TEST/22/09/1
Rechnungsdatum:    04.09.2022
Muster-Autoteile GmbH      www.motointegrator.de
Ihre Bestellungsnummer:    MID123
Pos.   Artikelnummer      Zollnummer    Beschreibung                      Gewicht   Menge    MwSt.- Satz    Einzelpreis    Discount %    Gesamtpreis
"""
INVOICE = HEAD + """  1    LMI29999           87083091      Querlenker, Radaufhängung          0.65      2        20%            22.81                        45.62
                                         LEMFÖRDER 29999 01
  2    THERMO TOP         87083091      Einsatz der CR-                    0.65      1        20%            16.01                        16.01
       C/D                              Anlage BPART THERMO TOP C/D
  3    EL883999           84099900      Dichtungssatz                      0.00      1        20%            2.59                         2.59
                                         ELRING 883.999
  4    T0001                            Versandkosten                                1        20%            9.50                         9.50
                                         Total EUR ohne MwSt.                                                                             61.43
                                         Brutto-Gesamt (Euro):                                                                            73.72"""
ORDER = ("""                              Bestellnummer:    D91-1
                              Datum:    19.10.2025
www.motointegrator.de
Produkt                                               Preis inkl. 20%      Menge     Wert
                                                      MwSt.
Schraube febi bilstein                                                               38,30 €
104999                                                3,83 €               10
Index: FE104999 - F4D03A                                                             37,30 €
Radmutter febi bilstein 14999 M12x1,5                 0,68 €               20        13,60 €
Index: FE14999 - 643743
Muster GmbH       Tel: 1        Deutsche Bank AG""", """Reparatursatz LEMFÖRDER 29999                         4,72 €               6         28,32 €
01
Index: LMI29999 - G1176K                                                             27,90 €
                                          Versandkosten:      9,99 €
                                          Rabatt (X10):       -10,00 €
                                          Gesamt:             80,21 €""")
OTHER = """Teile Muster e.U.
Rechnung Nr. R-77      Datum 03.12.2026
Artikel      Bezeichnung          Anzahl    Preis      Gesamt
B-4711       Bremsbeläge ATE       2        25,50      51,00
Rechnungsbetrag                                        51,00"""


def run_api():
    import main
    with TestClient(main.app, client=("127.0.0.1", 1)) as c:
        def api(action, status=200, **body):
            r = c.post("/api/" + action, json=body)
            assert r.status_code == status, (action, r.status_code, r.text[:300])
            return r.json()

        def read(data, status=200):
            return api("invoice-read", status, file=base64.b64encode(data).decode())

        def store(r, status=200, **kw):
            keys = ("name", "invoice", "date", "shipping", "discount", "items")
            return api("invoice-save", status, order={k: r[k] for k in keys} | kw)

        def get(k):
            return api("list", kinds=[k])[k]

        c.headers["authorization"] = "Bearer " + api("setup", password="demo-bank", pin="1234")["token"]
        r = read(pdf(AUTODOC))
        assert (r["name"], r["invoice"], r["other"], r["date"], r["total"]) == ("Autodoc", "300400", "100200", "2021-02-15", 3756)
        assert [(i["name"], i["maker"], i["number"], i["qty"], i["price"]) for i in r["items"]] == [
            ("Ölfilter", "", "AB 12D", 1, 1200), ("Pleuelschraube lang", "", "XY00700", 8, 244)], r["items"]
        assert r["shipping"] == 3756 - 1200 - 8 * 244 and not r["known"]
        assert store(r, used=True)["created"] == 2
        assert [p["stock"] for p in get("parts")] == [0, 0] and get("orders")[0]["used"]
        assert read(pdf(AUTODOC))["known"]
        store(r, 409)

        r = read(pdf(INVOICE))
        assert [(i["name"], i["maker"], i["number"], i["qty"], i["price"]) for i in r["items"]] == [
            ("Querlenker, Radaufhängung", "LEMFÖRDER", "29999 01", 2, 2281),
            ("Einsatz der CR-Anlage", "BPART", "THERMO TOP C/D", 1, 1601),
            ("Dichtungssatz", "ELRING", "883.999", 1, 259)], r["items"]
        assert (r["name"], r["invoice"], r["other"], r["shipping"], r["total"]) == ("Motointegrator", "MID123", "TEST/22/09/1", 950, 7372)
        car = api("save", kind="cars", value=dict(name="Wagen"))
        assert store(r, car="Wagen")["created"] == 3
        arm = next(p for p in get("parts") if p["name"].startswith("Querlenker"))
        assert arm["stock"] == 2 and arm["cars"] == [car["id"]] and arm["price"] == 2281

        r = read(pdf(*ORDER))
        assert [(i["name"], i["maker"], i["number"], i["qty"], i["price"], i["partName"]) for i in r["items"]] == [
            ("Schraube", "febi bilstein", "104999", 10, 383, ""), ("Radmutter M12x1,5", "febi bilstein", "14999", 20, 68, ""),
            ("Reparatursatz", "LEMFÖRDER", "29999 01", 6, 472, "Querlenker, Radaufhängung")], r["items"]
        assert (r["invoice"], r["shipping"], r["discount"], r["total"], r["exact"]) == ("D91-1", 999, 1000, 8021, True)
        assert store(r)["created"] == 2
        order = next(o for o in get("orders") if o["invoice"] == "D91-1")
        assert next(p for p in get("parts") if p["id"] == arm["id"])["stock"] == 8
        # Marking it as installed takes the parts out of stock again.
        order = api("save", kind="orders", value=dict(order, used=True))
        assert next(p for p in get("parts") if p["id"] == arm["id"])["stock"] == 2
        api("delete", kind="orders", value=order)
        assert next(p for p in get("parts") if p["id"] == arm["id"])["stock"] == 2
        r["invoice"] = "D91-2"
        store(r)
        assert read(pdf(*ORDER))["similar"]["number"] == "D91-2"

        # The invoice writes the order number of the confirmation differently.
        late = INVOICE.replace("MID123", "MIDED91777").replace("TEST/22/09/1", "TEST/22/09/2")
        first = read(pdf(ORDER[0].replace("D91-1", "D91-777"), ORDER[1]))
        store(first, reference=first["other"])
        r = read(pdf(late))
        assert r["known"] and r["knownNumber"] == "D91-777" and r["knownTotal"] == 8021 and r["total"] == 7372
        store(r, 409)
        # An invoice number is remembered, also if the dealer is renamed.
        r = read(pdf(late.replace("MIDED91777", "MIDED91888")))
        store(r, reference=r["other"])
        o = next(o for o in get("orders") if o["reference"] == "TEST/22/09/2")
        api("save", kind="orders", value=dict(o, name="Anderer Name"))
        assert read(pdf(late.replace("MIDED91777", "MIDED91999")))["known"]

        # Orders stored twice by 3.6.0: the paid one stays, stock is taken back.
        part = api("save", kind="parts", value=dict(name="Doppelt", oem="DD-1"))
        def twice(invoice, day, qty=2, price=500, **kw):
            return api("save", kind="orders", value=dict(name="Händler", invoice=invoice, date=day, items=[dict(part=part["id"], qty=qty, price=price)], **kw))
        stock = lambda: next(p for p in get("parts") if p["id"] == part["id"])["stock"]
        a, paid = twice("ATD-7-9", "2024-05-01"), twice("MIDEATD79", "2024-05-07")
        x, y = twice("P1", "2024-08-01"), twice("P2", "2024-08-02")
        twice("ATD-7-9", "2025-05-01", qty=1), twice("Z", "2025-07-01")
        api("unlock", pin="1234")
        acc = api("save", kind="accounts", value=dict(name="Konto", start="2020-01-01"))
        cat = api("save", kind="categories", value=dict(parent="Auto", name="Teile"))
        for o in (paid, x, y):
            t = api("save", kind="tx", value=dict(account=acc["id"], date=o["date"], name="Zahlung", amount=-1000, category=cat["id"]))
            api("save", kind="matches", value=dict(tx=t["id"], target=o["id"]))
        assert stock() == 11
        mine = lambda r: [(v["number"], v["keep"], v["paid"], v["stock"], v["off"]) for v in r["rows"] if v["keep"] == "MIDEATD79"]
        r = api("order-duplicates")
        assert mine(r) == [("ATD-7-9", "MIDEATD79", True, 2, False), ("ATD-7-9", "MIDEATD79", True, 1, True)] and r["blocked"] == 1, r
        assert stock() == 11 and r["deleted"] == 0
        assert api("order-duplicates", only=[a["id"], x["id"], y["id"]])["deleted"] == 1
        assert stock() == 9 and len(get("matches")) == 3
        assert next(o for o in get("orders") if o["id"] == paid["id"])["reference"] == "ATD-7-9"
        assert a["id"] not in {o["id"] for o in get("orders")}

        r = read(pdf(OTHER))
        assert r["unknown"] and (r["name"], r["invoice"], r["date"], r["total"]) == ("Teile Muster e.U.", "R-77", "2026-12-03", 5100), r
        assert [(i["name"], i["maker"], i["number"], i["qty"], i["price"]) for i in r["items"]] == [("Bremsbeläge", "ATE", "B-4711", 2, 2550)], r["items"]
        before = get("parts"), get("orders")
        r["items"][0]["number"] = ""
        store(r, 400)
        assert (get("parts"), get("orders")) == before
        assert "Scan" in read(pdf(""), 400)["error"] and "PDF-Datei" in read(b"x", 400)["error"]
        assert "nicht gelesen" in read(b"%PDF-kaputt", 400)["error"]
        assert "Keine Artikel" in read(pdf("Ein Brief ohne Artikel, aber mit genug Text für eine Seite, damit er kein Scan ist."), 400)["error"]
    print("PASS invoices of three layouts, unknown dealer, matching, stock, errors")


def run_browser():
    from playwright.sync_api import expect, sync_playwright
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    data = tempfile.TemporaryDirectory()
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(port), "--log-level", "warning"],
                              cwd=ROOT, env=dict(os.environ, FF_DIR=data.name))
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(url)
                break
            except OSError:
                time.sleep(0.1)
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None, args=["--no-sandbox"])
            p = b.new_page(viewport=dict(width=390, height=844))
            p.set_default_timeout(6500)
            errors = []
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.on("dialog", lambda d: d.accept())
            click = lambda t: p.get_by_role("button", name=t, exact=True).first.click()
            p.goto(url)
            for i, v in enumerate(["sample-password"] * 2 + ["4321"] * 2):
                p.locator("input[type=password]").nth(i).fill(v)
            click("Einrichten")
            p.locator("nav").get_by_text("Bestellungen", exact=True).click()
            file = lambda n, d: dict(name=n, mimeType="application/pdf", buffer=d)
            p.get_by_label("PDF-Rechnungen").set_input_files([
                file("a.pdf", pdf(AUTODOC)), file("a (1).pdf", pdf(AUTODOC)), file("scan.pdf", pdf("")), file("b.pdf", pdf(*ORDER))])
            sheet = p.locator(".sheet")
            sheet.get_by_text("a.pdf · 1 von 4").wait_for()
            sheet.get_by_text("stimmt mit dem PDF überein").wait_for()
            assert sheet.get_by_label("Teile sind schon verbaut").is_checked()
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if os.environ.get("SHOTS"):
                p.screenshot(path=os.environ["SHOTS"] + "/20-rechnung.png")
            click("2 Teile übernehmen, 2 neu")
            sheet.get_by_text("b.pdf · 4 von 4").wait_for()
            sheet.get_by_label("Teile sind schon verbaut").uncheck()
            sheet.locator(".position").nth(1).locator("input[type=checkbox]").first.uncheck()
            sheet.get_by_text("im PDF stehen").wait_for()
            sheet.locator("summary").first.click()
            sheet.get_by_label("Artikelnummer").first.fill("104998")
            if os.environ.get("SHOTS"):
                p.screenshot(path=os.environ["SHOTS"] + "/21-bestellung.png", full_page=True)
            sheet.get_by_text("Wird beim Speichern abgeglichen").wait_for()
            click("2 Teile übernehmen, 1 neu")
            sheet.wait_for(state="detached")
            expect(p.locator(".row")).to_have_count(2)
            text = p.inner_text("body")
            assert "a (1).pdf (schon vorhanden als 300400)" in text and "scan.pdf (Das PDF enthält keinen Text" in text, text
            click("Doppelte Bestellungen suchen")
            p.get_by_text("Keine doppelten Bestellungen gefunden.").wait_for()
            twin = ORDER[0].replace("D91-1", "X91-5")
            p.get_by_label("PDF-Rechnungen").set_input_files([file("c.pdf", pdf(twin, ORDER[1])), file("d.pdf", pdf(twin.replace("X91-5", "X91-6"), ORDER[1]))])
            click("3 Teile übernehmen, 2 neu")
            sheet.get_by_text("d.pdf · 2 von 2").wait_for()
            sheet.get_by_text("hat denselben Betrag").wait_for()
            click("3 Teile übernehmen")
            sheet.wait_for(state="detached")
            expect(p.locator(".row")).to_have_count(4)
            click("Doppelte Bestellungen suchen")
            sheet.get_by_text("Bleibt: X91-5 vom 19.10.2025").wait_for()
            sheet.locator(".group input").first.check()
            if os.environ.get("SHOTS"):
                p.screenshot(path=os.environ["SHOTS"] + "/22-doppelt.png")
            click("1 löschen")
            sheet.wait_for(state="detached")
            expect(p.locator(".row")).to_have_count(3)
            p.locator("nav").get_by_text("Ersatzteile", exact=True).click()
            expect(p.locator(".row")).to_have_count(6)
            p.get_by_text("104998").first.wait_for()
            assert not errors, errors
            b.close()
        print("PASS review in the browser, several files, duplicates, scan")
    finally:
        server.terminate()
        server.wait()


run_api()
run_browser()
