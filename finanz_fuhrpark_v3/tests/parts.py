"""Service parts, search, combining interchangeable parts, filters per car. All data is invented."""
import base64, io, json, os, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
url = f"http://127.0.0.1:{port}"
token = ""


def api(action, status=200, **body):
    request = urllib.request.Request(f"{url}/api/{action}", json.dumps(body).encode(),
                                     {"content-type": "application/json", "authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(request) as r:
            code, text = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, text = e.code, e.read()
    assert code == status, (action, code, text[:300])
    return json.loads(text)


save = lambda kind, status=200, **value: api("save", status, kind=kind, value=value)
get = lambda kind: api("list", kinds=[kind])[kind]
part = lambda x: next(p for p in get("parts") if p["id"] == x["id"])
ref = lambda x: dict(id=x["id"], rev=part(x)["rev"])
alt = lambda maker, number, **more: dict(maker=maker, number=number, **more)


def check_api():
    car, other = save("cars", name="Kombi", km=100000), save("cars", name="Kleinwagen", km=5000)
    # Two cabin filters that both fit, bought as separate articles.
    a = save("parts", name="Innenraumfilter", alternatives=[alt("Werk A", "CK 1111")], cars=[car["id"]], minimum=1, unit="Stk.")
    b = save("parts", name="Innenraumfilter Aktivkohle", variants="FP2222/1", cars=[other["id"]], oem="OE 7", unit="Stk")
    assert "note" not in a["alternatives"][0]
    save("orders", name="Shop", invoice="1", date="2025-01-10", items=[dict(part=a["id"], qty=2, price=900)])
    save("orders", name="Shop", invoice="2", date="2025-02-10", items=[dict(part=b["id"], qty=3, price=1500)])
    save("service", car=other["id"], date="2025-03-01", km=5100, name="Filter", items=[dict(part=b["id"], qty=1, price=1500)])
    old = save("orders", name="Shop", invoice="0", date="2020-02-10", used=True, items=[dict(part=b["id"], qty=1, price=1400)])

    litres = save("parts", name="Motoröl", oem="OIL", unit="l")
    screw = save("parts", name="Schraube", oem="S1")
    kit = save("parts", name="Schraubensatz", oem="S2", screws=[screw["id"]])
    before = get("parts"), get("orders")
    api("merge-parts", 400, value=ref(a), items=[ref(litres)])
    api("merge-parts", 400, value=ref(a), items=[ref(kit)])
    api("merge-parts", 400, value=ref(a), items=[ref(a)])
    api("merge-parts", 400, value=ref(a), items=[ref(b), ref(b)])
    api("merge-parts", 409, value=ref(a), items=[dict(ref(b), rev=99)])
    assert (get("parts"), get("orders")) == before

    api("merge-parts", value=ref(a), items=[ref(b)])
    p = part(a)
    assert b["id"] not in {x["id"] for x in get("parts")}
    assert (p["stock"], p["minimum"], p["oem"], p["variants"]) == (4, 1, "OE 7", "FP2222/1")
    assert p["cars"] == [car["id"], other["id"]] and p["alternatives"] == [alt("Werk A", "CK 1111")]
    bought = {o["invoice"]: o["items"][0] for o in get("orders")}
    assert {x["part"] for x in bought.values()} == {a["id"]}
    assert [(bought[i]["maker"], bought[i]["number"]) for i in "120"] == [("Werk A", "CK 1111"), ("", "FP2222/1"), ("", "FP2222/1")]
    assert get("service")[0]["items"][0]["number"] == "FP2222/1"
    # Later changes still book the stock correctly.
    api("delete", kind="orders", value=next(o for o in get("orders") if o["id"] == old["id"]))
    assert part(a)["stock"] == 4
    api("delete", kind="service", value=get("service")[0])
    assert part(a)["stock"] == 5

    # The maker is added by hand, with a remark. Imports find both numbers.
    p = save("parts", **dict(part(a), variants="", alternatives=[alt("Werk A", "CK 1111"), alt("Werk B", "FP2222/1", note="bessere Filterleistung")]))
    assert p["alternatives"][1]["note"] == "bessere Filterleistung"
    table = ("Lieferant;Bestellnummer;Datum;Bezeichnung;Hersteller;Artikelnummer;Menge;Einzelpreis\n"
             "Shop;3;01.04.2025;Filter;Werk B;FP 2222/1;1;15\nShop;3;01.04.2025;Filter;Werk A;CK1111;1;9\n")
    r = api("import", kind="orders", file=base64.b64encode(table.encode()).decode())
    assert r["created"] == 0 and part(a)["stock"] == 7

    # A set keeps its screws when one of them is combined.
    twin = save("parts", name="Schraube", oem="S1-B")
    api("merge-parts", value=ref(twin), items=[ref(screw)])
    assert part(kit)["screws"] == [twin["id"]] and part(twin)["aliases"] == "S1"
    # Single purchases move to a part, and their stock with them.
    x, y = save("parts", name="Filter X", oem="X1"), save("parts", name="Filter Y", oem="Y1", alternatives=[alt("Werk X", "111")])
    order = save("orders", name="Shop", invoice="7", date="2025-05-10", items=[
        dict(part=x["id"], maker="Werk X", number="1/11", qty=2, price=500), dict(name="Freie Position", qty=1, price=300),
        dict(name="Gastteil", friend="Gast", qty=1, price=300)])
    line = lambda *i: [dict(id=order["id"], rev=next(o for o in get("orders") if o["id"] == order["id"])["rev"], index=n) for n in i]
    api("link-orders", 400, value=ref(y), lines=line(2))
    api("link-orders", 400, value=ref(y), lines=line(3))
    api("link-orders", 409, value=dict(ref(y), rev=9), lines=line(0))
    linked = api("link-orders", value=ref(y), lines=line(0, 1))
    assert (part(x)["stock"], linked["stock"]) == (0, 3)
    assert linked["alternatives"] == [alt("Werk X", "111"), alt("Werk X", "1/11")]
    # Parts that are used up already cannot be taken away.
    save("service", car=car["id"], date="2025-06-01", km=1, name="Einbau", items=[dict(part=y["id"], qty=3, price=0)])
    assert "Lagerbestand" in api("link-orders", 400, value=ref(x), lines=line(0))["error"]
    assert part(y)["stock"] == 0
    print("PASS combining parts keeps orders, services, stock, sets, numbers")
    return car, other, a


SCREWS = [
    ["SET", "Inhalt", "Schraube", "Abmessung", "VW nummer"],
    ["MUSTERWERK 70001 01", 2, "Sechskantschraube ", "\tM12X1.50X80", "N\u00a0\u00a0100 200 01"],
    ["musterwerk 70001 01", 4, "Sechskantmutter,selbstsichernd", "M10", "\tN 100 300 02"],
    ["Musterwrk 70002 01", None, "Sechskantschraube", "M12X1,5X80", "N100400\nN100500"],
    ["ANDERER BAU 7000201", 1, "Scheibe", None, None],
    [None] * 5,
]


def sheet(rows):
    from openpyxl import Workbook
    book, f = Workbook(), io.BytesIO()
    for r in rows:
        book.active.append(r)
    book.save(f)
    return base64.b64encode(f.getvalue()).decode()


def check_screws():
    known = save("parts", name="Reparatursatz", alternatives=[alt("Musterwerk", "7000101")], stock=2, unit="Stk.")
    before = get("parts")
    load = lambda rows, status=200, **more: api("import", status, kind="parts", file=sheet(rows), **more)
    r = load(SCREWS, preview=True)
    assert get("parts") == before
    assert [(x["name"], x["part"], x["entries"], x["pieces"], x["open"]) for x in r["sets"]] == [
        ("Musterwerk 70001 01", "Reparatursatz", 2, 6, 0), ("Musterwerk 70002 01", "", 1, 0, 1), ("ANDERER BAU 7000201", "", 1, 1, 0)], r["sets"]
    r = load(SCREWS, only=[x["id"] for x in r["sets"][:2]])
    assert (r["created"], r["updated"]) == (1, 1)
    p = part(known)
    assert p["stock"] == 2 and p["contents"] == [
        dict(name="Sechskantschraube", size="M12x1,5x80", oem="N 100 200 01", qty=2),
        dict(name="Sechskantmutter, selbstsichernd", size="M10", oem="N 100 300 02", qty=4)], p["contents"]
    new = next(x for x in get("parts") if x["name"] == "Schraubensatz" and x["contents"])
    assert new["alternatives"] == [alt("Musterwerk", "70002 01")] and new["contents"][0]["oem"] == "N100400 / N100500"
    # A second import completes quantities and adds rows, nothing twice.
    r = load([SCREWS[0], ["Musterwerk 70002 01", 3, "Sechskantschraube", "M12x1,5x80", "N 100400 / N 100500"], *SCREWS[1:3]])
    assert (r["created"], r["updated"]) == (0, 1) and [x["qty"] for x in part(new)["contents"]] == [3]
    assert "Zeile 2" in load([SCREWS[0], ["Musterwerk", 1, "Mutter", "M8", ""]], 400)["error"]
    assert "Stückzahl" in load([SCREWS[0], ["Musterwerk 5", "viele", "Mutter", "M8", ""]], 400)["error"]
    # Two articles with this number: the user has to decide.
    twin = save("parts", name="Satz", alternatives=[alt("Musterwerk", "70001-01")], contents=[dict(name="Scheibe", size="", oem="", qty=1)])
    r = load(SCREWS[:3])
    assert r["unclear"] == ["Musterwerk 70001 01"] and not r["sets"]
    api("merge-parts", value=ref(known), items=[ref(twin)])
    assert len(part(known)["contents"]) == 3
    print("PASS screw sets: spelling, sizes, known articles, repeated import")
    load(SCREWS)


def check_browser(car, other, cabin):
    from playwright.sync_api import expect, sync_playwright
    save("parts", name="Ölfilter mit Dichtungen", alternatives=[alt("Werk C", "OX 300D")], cars=[car["id"]], stock=2, unit="Stk.")
    save("parts", name="Ölfiltergehäuse", alternatives=[alt("Werk C", "GH 1")], cars=[car["id"]], unit="Stk.")
    air = save("parts", name="Luftfilter", alternatives=[alt("Werk D", "C 30 005")], cars=[car["id"]], unit="Stk.")
    save("parts", name="Spezialteil", alternatives=[alt("Werk D", "X-300")], service="other", unit="Stk.")
    save("parts", name="Innenraumfilter Vlies", alternatives=[alt("Werk E", "V 5")], unit="Stk.")
    save("orders", name="Shop", invoice="9", date="2021-05-01", used=True, items=[dict(part=air["id"], qty=1, price=1200)])
    shots = os.environ.get("SHOTS")
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None, args=["--no-sandbox"])
        p = b.new_page(viewport=dict(width=390, height=844))
        p.set_default_timeout(6500)
        errors, asked = [], []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("dialog", lambda d: (asked.append(d.message), d.accept()))
        click = lambda t: p.get_by_role("button", name=t, exact=True).first.click()
        nav = lambda t: p.locator("nav").get_by_text(t, exact=True).click()
        rows = p.locator(".list .row strong")
        shot = lambda n: shots and p.screenshot(path=f"{shots}/{n}.png", full_page=True)
        p.goto(url)
        p.locator("input[type=password]").first.fill("sample-password")
        p.locator("form button").last.click()

        # A service names the filter that went in.
        p.locator(".vehicle-picker").get_by_text("Kombi").click()
        p.locator(".vehicle").get_by_role("button", name="Wartung", exact=True).click()
        sheet = p.locator(".sheet")
        sheet.get_by_label("Arbeit").fill("Filterwechsel")
        sheet.get_by_label("Kilometerstand").fill("99000")
        click("Innenraumfilter")
        sheet.get_by_label("Verbaut").select_option(label="Werk B FP2222/1 (bessere Filterleistung)")
        click("Ölfilter mit Dichtungen")
        shot("30-wartung")
        click("Speichern")
        sheet.wait_for(state="detached")
        fit = p.locator(".filters")
        text = lambda: fit.inner_text().replace("\u00a0", " ")
        fit.get_by_text("Werk B FP2222/1 (bessere Filterleistung)").wait_for()
        assert "Werk C OX 300D" in text() and "bei 99 000 km · seither 1 000 km" in text(), text()
        assert "Werk D C 30 005\nVerbaut laut Bestellung vom 01.05.2021" in text(), text()
        assert "Kraftstofffilter\nNoch nicht erfasst" in text()
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        shot("31-fahrzeug")
        fit.locator(".row").nth(2).click()
        expect(rows).to_have_count(1)
        expect(p.get_by_label("Teileart")).to_have_value("cabin")
        click("Filter zurücksetzen")
        total = len(get("parts"))
        expect(rows).to_have_count(total)

        # Search by kind, maker and number in any spelling.
        p.get_by_label("Teileart").select_option("all")
        expect(rows).to_have_count(6)
        p.get_by_label("Teileart").select_option("oil")
        expect(rows).to_have_text(["Werk C OX 300D · Ölfilter mit Dichtungen"])
        p.get_by_label("Teileart").select_option("")
        p.get_by_label("Hersteller", exact=True).fill("werk d")
        expect(rows).to_have_count(2)
        p.get_by_label("Herstellernummer").fill("c30005")
        expect(rows).to_have_count(1)
        shot("32-suche")
        p.get_by_label("Hersteller", exact=True).fill("Werk C")
        expect(rows).to_have_count(0)
        click("Filter zurücksetzen")
        p.get_by_placeholder("Suchen …").fill("filter werk b")
        expect(rows).to_have_count(1)
        p.get_by_placeholder("Suchen …").fill("OX-300 D")
        expect(rows).to_have_count(1)
        click("Filter zurücksetzen")

        # Combine a third filter from the part itself.
        p.get_by_label("Teileart").select_option("cabin")
        expect(rows).to_have_count(2)
        p.locator(".list .row").filter(has_text="CK 1111").click()
        expect(sheet.get_by_label("Serviceteil").locator("option").first).to_have_text("Automatisch (Innenraumfilter)")
        sheet.get_by_text("Mit anderem Artikel zusammenlegen").click()
        sheet.get_by_label("Werk E V 5 · Innenraumfilter Vlies").check()
        shot("33-zusammenlegen")
        click("1 Artikel hier zusammenlegen")
        sheet.wait_for(state="detached")
        assert "Werk E V 5" in asked[-1]
        expect(rows).to_have_count(1)
        assert [x["number"] for x in part(cabin)["alternatives"]] == ["CK 1111", "FP2222/1", "V 5"]
        rows.first.click()
        sheet.get_by_text("Vorhandene Bestellungen verknüpfen").click()
        sheet.get_by_label("Bestellungen zum Verknüpfen suchen").fill("c30005")
        sheet.get_by_label("Bestellungen zum Verknüpfen suchen").fill("9 luftfilter")
        sheet.get_by_label("Shop · 9").check()
        shot("34-verknuepfen")
        click("1 Einkauf verknüpfen")
        sheet.wait_for(state="detached")
        assert next(o for o in get("orders") if o["invoice"] == "9")["items"][0]["part"] == cabin["id"]
        rows.first.click()
        sheet.get_by_label("Serviceteil").select_option("none")
        click("Speichern")
        sheet.wait_for(state="detached")
        expect(rows).to_have_count(0)
        assert not errors, errors
        b.close()
    print("PASS filters per car, search, service parts, combining in the browser")


def check_screw_browser():
    from playwright.sync_api import expect, sync_playwright
    shots = os.environ.get("SHOTS")
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None, args=["--no-sandbox"])
        p = b.new_page(viewport=dict(width=390, height=844))
        p.set_default_timeout(6500)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        click = lambda t: p.get_by_role("button", name=t, exact=True).first.click()
        rows = p.locator(".list .row")
        p.goto(url)
        p.locator("input[type=password]").first.fill("sample-password")
        p.locator("form button").last.click()
        p.locator("nav").get_by_text("Ersatzteile", exact=True).click()
        p.get_by_text("Import und Vorlagen").click()
        more = [SCREWS[0], ["MUSTERWERK 70001 01", 1, "Flanschmutter", "M8", "N 100 600 01"], ["MUSTERWERK 70003 01", None, "Bundmutter", "M8", "N 100 700 01"]]
        p.set_input_files("input[type=file]", dict(name="s.xlsx", mimeType="application/x", buffer=base64.b64decode(sheet(more))))
        click("Importieren")
        box = p.locator(".overlay")
        box.get_by_text("Artikel vorhanden, Inhalt wird ergänzt (1)").wait_for()
        text = box.inner_text()
        assert "Reparatursatz · 1 Position · 1 Stück" in text and "1 Position · 1× Stückzahl offen" in text and "€" not in text, text
        if shots:
            p.screenshot(path=f"{shots}/40-schrauben.png")
        click("2 übernehmen")
        p.get_by_text("Schraubensätze neu angelegt: 1 · ergänzt: 1").wait_for()
        search = p.get_by_placeholder("Suchen …")
        for text, count in (("m12x1.5x80", 3), ("mutter m8", 2), ("N100600", 1), ("M12 x 1,5 x 80", 3), ("70002", 2)):
            search.fill(text)
            expect(p.locator(".screws .list") if text != "70002" else rows).to_have_count(count)
        # From the screw to the set, which shows everything it contains.
        search.fill("flanschmutter")
        expect(rows).to_have_count(1)
        expect(p.locator(".screws")).to_contain_text("N 100 600 01")
        expect(rows.first).to_contain_text("1 Stück im Set · 2 Stk. auf Lager")
        if shots:
            p.locator(".screws").scroll_into_view_if_needed()
            p.screenshot(path=f"{shots}/41-suche.png", full_page=True)
        rows.first.click()
        view = p.locator(".sheet")
        expect(view.locator(".row")).to_have_count(4)
        expect(view.locator(".row.chosen")).to_have_text("1 ×Flanschmutter M8N 100 600 01")
        if shots:
            p.screenshot(path=f"{shots}/43-set.png")
        view.get_by_role("button", name="Schließen").last.click()
        search.fill("")
        p.get_by_label("Teileart").select_option("screw")
        expect(p.locator(".screws .list")).to_have_count(7)
        p.get_by_label("Teileart").select_option("")
        p.get_by_label("Herstellernummer").fill("n100 700")
        expect(rows).to_have_count(1)
        rows.first.click()
        click("Artikel öffnen")
        sheet_ = p.locator(".sheet")
        sheet_.get_by_label("Stückzahl").fill("5")
        click("Schraube oder Mutter")
        sheet_.get_by_label("Benennung").nth(1).fill("Scheibe")
        if shots:
            p.screenshot(path=f"{shots}/42-inhalt.png")
        click("Speichern")
        view.get_by_text("Enthalten (2)").wait_for()
        saved = next(x for x in get("parts") if x["contents"] and x["contents"][0]["name"] == "Bundmutter")
        assert [(x["name"], x["qty"]) for x in saved["contents"]] == [("Bundmutter", 5), ("Scheibe", 1)]
        assert not errors, errors
        b.close()
    print("PASS screw list, search by size and number, editing in the browser")


data = tempfile.TemporaryDirectory()
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(port), "--log-level", "warning"],
                          cwd=ROOT, env=dict(os.environ, FF_DIR=data.name, FF_LOCAL="1"))
try:
    for _ in range(100):
        try:
            urllib.request.urlopen(url)
            break
        except OSError:
            time.sleep(0.1)
    token = api("setup", password="sample-password", pin="4321")["token"]
    found = check_api()
    check_browser(*found)
    check_screws()
    check_screw_browser()
finally:
    server.terminate()
    server.wait()
