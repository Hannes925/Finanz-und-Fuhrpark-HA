import os, sys, subprocess, tempfile, time, urllib.request, re
from pathlib import Path
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parents[1]
url = "http://127.0.0.1:18641/"
with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "main:app",
            "--no-proxy-headers",
            "--no-access-log",
            "--port",
            "18641",
        ],
        cwd=base,
        env={**os.environ, "FF_DIR": folder, "FF_LOCAL": "1"},
    )
    try:
        for i in range(60):
            try:
                urllib.request.urlopen(url)
                break
            except OSError:
                time.sleep(0.2)
        b = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
            args=["--no-sandbox"],
        )
        p = b.new_page(viewport={"width": 390, "height": 844})
        p.set_default_timeout(6500)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on(
            "console",
            lambda m: (
                errors.append(m.text) if "Content Security Policy" in m.text else None
            ),
        )

        def click(t):
            p.get_by_role("button", name=t, exact=True).first.click()

        def check():
            assert not re.search(r"\b[a-f0-9]{32}\b", p.inner_text("body"))
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors

        p.goto(url)
        p.wait_for_selector("input[autocomplete=new-password]")
        p.select_option("select", "demo")
        for i, v in enumerate(["sample-password"] * 2 + ["4321"] * 2):
            p.locator("input[type=password]").nth(i).fill(v)
        click("Einrichten")
        p.wait_for_selector(".hero")
        check()
        assert not p.locator("nav").get_by_text("Fahrzeuge", exact=True).count()
        click("Fahrzeug anlegen")
        data = {"Bezeichnung":"Werkstatt Test", "Fahrgestellnummer (FIN)":"TEST0000000000001",
                "Motorcode":"AB1", "Getriebecode":"XY2", "Lacknummer":"0012",
                "PR-Nummern":"1BA, 1ZE\n8T2"}
        for label, val in data.items():
            p.get_by_label(label, exact=True).fill(val)
        check()
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        p.locator(".vehicle h2").filter(has_text="Werkstatt Test").wait_for()
        click("Alle Fahrzeuge (4)")
        assert p.locator(".vehicle").count() == 4
        p.locator(".vehicle").filter(has_text="Werkstatt Test").get_by_role("button", name="Bearbeiten").click()
        data["Motorcode"]="CD2"
        p.get_by_label("Motorcode").fill(data["Motorcode"])
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        p.reload()
        p.get_by_label("App-Passwort",exact=True).fill("sample-password")
        click("Öffnen")
        p.locator(".vehicle-picker button").filter(has_text="Werkstatt Test").click()
        p.locator(".vehicle summary").click()
        for val in list(data.values())[1:]:
            assert val in p.locator(".vehicle-data").inner_text()
        check()
        click("Bearbeiten")
        for label,val in data.items():
            assert p.get_by_label(label, exact=True).input_value() == val
        click("Abbrechen")
        p.locator(".vehicle-picker button").filter(has_text="Mazda").click()
        for tab in [
            "Tanken",
            "Wartung",
            "Ersatzteile",
            "Bestellungen",
            "Einkaufsliste",
            "Kennzeichen",
            "Kosten",
            "Übersicht",
        ]:
            click(tab)
            check()
            if tab in [
                "Tanken",
                "Wartung",
                "Ersatzteile",
                "Bestellungen",
                "Kennzeichen",
            ]:
                p.locator(".row").first.click()
                p.wait_for_selector(".sheet")
                check()
                click("Abbrechen")
        click("Tanken")
        click("Tankung")
        field = p.get_by_label("Kilometerstand", exact=True)
        assert not field.input_value() and not field.evaluate("(e)=>e.checkValidity()")
        field.fill("90000")
        p.get_by_label("Liter", exact=True).fill("41")
        p.get_by_label("Preis pro Liter (€)").fill("1.50")
        warnings = []

        def decline(d):
            warnings.append(d.message)
            d.dismiss()

        p.once("dialog", decline)
        click("Speichern")
        assert "entspricht" in warnings[0]
        field.fill("89999")
        p.once("dialog", decline)
        click("Speichern")
        assert "unter dem" in warnings[1]
        field.fill("91000")
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        click("Bestellungen")
        p.get_by_text("Import und Vorlagen").click()
        p.set_input_files(
            "input[type=file]",
            dict(
                name="kauf.csv",
                mimeType="text/csv",
                buffer="Datum;Bestellnummer;Lieferant;OEM-Nummer;Bezeichnung;Menge;Einzelpreis\n2026-01-01;ABC;Testhandel;Q777;Testteil;3;2,44".encode(),
            ),
        )
        p.once("dialog", decline)
        with p.expect_event("dialog"):
            click("Vorschau prüfen")
        assert "1 neuer Artikel" in warnings[-1]
        assert not p.get_by_text("Testhandel", exact=True).count()
        p.once("dialog", lambda d: d.accept())
        click("Vorschau prüfen")
        p.get_by_text("Testhandel", exact=True).wait_for()
        click("Ersatzteile")
        p.get_by_text("Q777 · Testteil", exact=True).wait_for()
        click("Finanzen")
        p.fill(".overlay input", "4321")
        click("Entsperren")
        p.wait_for_selector(".hero")
        for tab in ["Kategorien", "Abgleich", "Sicherung", "Konten"]:
            click(tab)
            check()
        assert not p.locator("nav").get_by_text("Buchungen", exact=True).count()
        p.locator(".row").filter(has_text="Rücklage · Demo").click()
        p.locator(".hero").filter(has_text="Rücklage · Demo").wait_for()
        assert not p.locator(".row").count()
        buttons = p.locator(".account-actions button")
        left, right = [b.bounding_box() for b in buttons.all()]
        assert left["y"] == right["y"] and left["x"] < right["x"]
        check()
        click("Neue Buchungen importieren")
        p.get_by_text("Import für Rücklage · Demo", exact=True).wait_for()
        assert not p.locator("section.card select").count()
        from datetime import date
        p.set_input_files("input[type=file]", dict(
            name="konto.csv", mimeType="text/csv",
            buffer=f"ID;Datum;Buchungstext;Betrag\nzz;{date.today()};Nur Ruecklage;12,34".encode(),
        ))
        p.once("dialog", lambda d: d.accept())
        click("Importieren")
        p.get_by_text("Nur Ruecklage", exact=True).wait_for()
        click("Filter")
        click("Zurücksetzen")
        assert p.locator(".row").count() == 1
        click("Kontoeinstellungen")
        p.locator(".sheet input").nth(2).fill("100,00")
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        p.locator(".hero").filter(has_text="112,34").wait_for()
        click("Zurück zu Konten")
        p.locator(".row").filter(has_text="Giro · Demo").click()
        p.get_by_text("Gehalt · Demo", exact=True).wait_for()
        assert "Nur Ruecklage" not in p.inner_text("body")
        click("Konten")
        click("Alle Buchungen")
        p.get_by_text("Gehalt · Demo", exact=True).wait_for()
        p.get_by_text("Nur Ruecklage", exact=True).wait_for()
        click("Übersicht")
        p.locator(".rail button").filter(has_text="Rücklage").click()
        click("Buchung")
        assert "Rücklage" in p.locator(".sheet select").first.locator("option:checked").inner_text()
        p.get_by_label("Buchungstext", exact=True).fill("Mobile test")
        p.get_by_label("Betrag mit Vorzeichen", exact=False).fill("-12,38")
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        p.get_by_text("Mobile test", exact=True).wait_for()
        click("Finanzen sperren")
        p.wait_for_selector(".hero")
        assert "Mobile test" not in p.inner_text("body")
        check()
        print("PASS mobile, forms, CSP, PIN, names")
    except:
        print(errors, p.inner_text("body")[:470])
        raise
    finally:
        server.terminate()
        server.wait()
