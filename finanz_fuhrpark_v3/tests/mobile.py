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

        def back():
            p.evaluate("history.back()")
            p.wait_for_function("history.state?.ffGuard === true")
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
        p.locator(".vehicle-data summary").click()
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
        p.get_by_label("schon verbaut").uncheck()
        click("Vorschau prüfen")
        p.get_by_text("Lagerbestand wird erhöht (1)").wait_for()
        assert "1 neuer Artikel" in p.locator(".overlay").inner_text()
        assert "1 Position" in p.locator(".overlay .group").inner_text()
        click("Abbrechen")
        p.locator(".overlay").wait_for(state="detached")
        assert not p.locator(".row").get_by_text("Testhandel", exact=True).count()
        click("Vorschau prüfen")
        click("1 übernehmen")
        p.locator(".row").get_by_text("Testhandel", exact=True).wait_for()
        p.set_input_files("input[type=file]", dict(name="zwei.csv", mimeType="text/csv", buffer=(
            "Datum;Bestellnummer;Lieferant;OEM-Nummer;Bezeichnung;Menge;Einzelpreis\n"
            "2026-01-20;XYZ;Anderer Shop;Q777;Testteil;1;7,32\n2026-01-21;XYY;Anderer Shop;Q777;Testteil;1;9\n").encode()))
        click("Vorschau prüfen")
        p.get_by_text("Betrag wie bei einer vorhandenen Bestellung, bitte prüfen (1)").wait_for()
        assert "Schon vorhanden: Testhandel · ABC · 01.01.2026 · € 7,32 · Testteil" in p.locator(".overlay").inner_text().replace("\u00a0", " ")
        assert p.locator(".overlay").get_by_text("1 von 2 ausgewählt").count()
        if os.environ.get("SHOTS"):
            p.screenshot(path=os.environ["SHOTS"] + "/23-betrag.png")
        click("Abbrechen")
        click("Ersatzteile")
        p.get_by_text("Q777 · Testteil", exact=True).wait_for()
        assert "Einkäufe" not in p.inner_text("body")
        p.get_by_text("Q777 · Testteil", exact=True).click()
        p.get_by_text("Einkäufe (1)", exact=True).wait_for()
        maker = p.locator(".sheet").get_by_role("combobox",name="Hersteller",exact=True).first
        maker.select_option(label="+ Neuer Hersteller")
        p.get_by_label("Neuer Hersteller",exact=True).fill("Werk Test")
        p.get_by_label("Zubehörnummer",exact=True).fill("001/A")
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        click("Bestellungen")
        p.locator(".row").get_by_text("Testhandel",exact=True).click()
        supplier=p.locator(".sheet").get_by_role("combobox",name="Lieferant",exact=True)
        assert supplier.input_value()=="Testhandel"
        assert {"AUTODOC","Motointegrator","Testhandel"} <= set(supplier.locator("option").all_inner_texts())
        maker.select_option(label="Werk Test")
        p.get_by_label("Zubehörnummer",exact=True).fill("001/A")
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        click("Ersatzteile")
        p.get_by_text("Q777 · Testteil",exact=True).click()
        assert maker.input_value()=="Werk Test"
        assert "Werk Test 001/A" in p.inner_text(".sheet")
        click("Einkauf erfassen")
        supplier.wait_for()
        assert supplier.input_value()=="Testhandel"
        p.get_by_label("Einzelpreis (€)",exact=True).fill("6,00")
        assert "Q777" in p.locator(".sheet .sub").first.inner_text()
        assert maker.input_value()=="Werk Test"
        click("+ Neuer Lieferant")
        p.get_by_label("Neuer Lieferant",exact=True).fill("  Test   Handel  Zwei ")
        p.get_by_label("Bestellnummer",exact=True).fill("NEU-2")
        check()
        click("Speichern")
        p.get_by_text("Einkäufe (2)",exact=True).wait_for()
        assert "Test Handel Zwei" in p.inner_text(".sheet")
        assert p.get_by_label("Lagerbestand",exact=True).input_value()=="4"
        click("Bestellung öffnen NEU-2")
        assert supplier.input_value()=="Test Handel Zwei"
        back()
        p.get_by_text("Einkäufe (2)",exact=True).wait_for()
        click("Abbrechen")
        by_supplier=p.get_by_role("combobox",name="Lieferant filtern",exact=True)
        by_supplier.select_option(label="Test Handel Zwei")
        assert p.locator(".row").count()==1
        click("Bestellungen")
        by_supplier.select_option(label="Test Handel Zwei")
        assert p.locator(".row").count()==1
        click("Bestellung")
        supplier.select_option(label="Test Handel Zwei")
        assert not supplier.locator("option").filter(has_text="Werk Test").count()
        p.once("dialog",lambda d:d.accept())
        click("Abbrechen")
        click("Ersatzteile")
        for code in ["DEMO-0 ·", "DEMO-1 ·", "Q777 ·"]:
            p.locator(".row").filter(has_text=code).first.click()
            stock=int(p.get_by_label("Lagerbestand",exact=True).input_value())
            p.get_by_label("Mindestbestand",exact=True).fill(str(stock+2))
            click("Speichern")
            p.locator(".sheet").wait_for(state="detached")
        assert "Testhandel" in p.locator(".row").filter(has_text="Q777").inner_text()
        click("Einkaufsliste")
        shop=p.locator(".shopping")
        auto=shop.filter(has=p.get_by_role("heading",name="AUTODOC",exact=True))
        test=shop.filter(has=p.get_by_role("heading",name="Testhandel",exact=True))
        assert auto.locator(".row").count()==2
        assert test.locator(".row").count()==1
        assert "26,46" in auto.inner_text() and "4,88" in test.inner_text()
        fee=auto.locator("input")
        fee.fill("-1")
        assert auto.get_by_text("Bestellung vorbereiten").is_disabled()
        fee.fill("5,90")
        test.locator("input").fill("3,00")
        assert "40,24" in p.locator(".hero").inner_text()
        dealer=p.get_by_role("combobox",name="Lieferant für DEMO-0",exact=False)
        dealer.select_option(value="motointegrator")
        other=shop.filter(has=p.get_by_role("heading",name="Motointegrator",exact=True))
        assert other.locator(".row").count()==1 and auto.locator(".row").count()==1
        assert "42,04" in p.locator(".hero").inner_text()
        other.get_by_text("Bestellung vorbereiten").click()
        assert supplier.input_value()=="Motointegrator"
        assert p.get_by_label("Einzelpreis (€)",exact=True).input_value()=="7,20"
        assert maker.input_value()=="Nordteile"
        click("Abbrechen")
        dealer.select_option(value="")
        assert not other.count() and "40,24" in p.locator(".hero").inner_text()
        q=p.get_by_role("combobox",name="Lieferant für Q777",exact=False)
        q.select_option(value="autodoc")
        assert not test.count() and auto.get_by_text("Bestellung vorbereiten").is_disabled()
        auto.get_by_label("Stückpreis (€)",exact=True).fill("2,80")
        assert "37,96" in p.locator(".hero").inner_text()
        auto.get_by_text("Bestellung vorbereiten").click()
        assert supplier.input_value()=="AUTODOC"
        assert "37,96" in p.inner_text(".sheet")
        click("Abbrechen")
        q.select_option(value="")
        assert "40,24" in p.locator(".hero").inner_text()
        auto.get_by_text("Versandkosten speichern").click()
        p.get_by_role("alert").filter(has_text="Gespeichert").wait_for()
        check()
        click("Übersicht")
        click("Einkaufsliste")
        assert fee.input_value()=="5,90"
        auto.get_by_text("Bestellung vorbereiten").click()
        assert supplier.input_value()=="AUTODOC"
        assert p.get_by_label("Versand (€)",exact=True).input_value()=="5,90"
        assert p.get_by_label("Menge",exact=True).count()==2
        assert "32,36" in p.inner_text(".sheet")
        click("Abbrechen")
        assert auto.locator(".row").count()==2
        auto.get_by_text("Bestellung vorbereiten").click()
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        assert not auto.count() and test.count()==1
        click("Bestellung anlegen")
        assert "Test Handel Zwei" in supplier.locator("option").all_inner_texts()
        click("Abbrechen")
        click("Ersatzteile")
        p.get_by_text("Q777 · Testteil",exact=True).click()
        p.get_by_label("Zubehörnummer",exact=True).fill("changed")
        p.once("dialog",decline)
        with p.expect_event("dialog"):
            back()
        assert "verwerfen" in warnings[-1]
        assert p.locator(".sheet").count()
        p.once("dialog",lambda d:d.accept())
        back()
        p.locator(".sheet").wait_for(state="detached")
        click("Übersicht")
        back()
        p.locator(".vehicle-picker button").first.get_attribute("aria-pressed")
        p.wait_for_function("document.querySelector('.vehicle-picker button').ariaPressed === 'true'")
        back()
        p.get_by_role("dialog").wait_for()
        click("Abbrechen")
        click("Finanzen")
        p.fill(".overlay input", "4321")
        click("Entsperren")
        p.wait_for_selector(".hero")
        p.get_by_role("button", name="Finanzen sperren").wait_for()
        assert p.locator("nav button").all_inner_texts()==["Übersicht","Konten","Abgleich","Einstellungen"]
        p.locator(".categories button").filter(has_text="Mobilität").first.click()
        p.locator(".branches button").filter(has_text="Tanken").first.click()
        p.locator(".branches .list button").filter(has_text="Tankstelle Demo").first.click()
        p.get_by_label("Verwendungszweck",exact=True).fill("  Bezug; 123\nzweite Zeile  ")
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        assert p.locator(".purpose").first.text_content()=="  Bezug; 123\nzweite Zeile  "
        back()
        p.locator(".branches .list").wait_for(state="detached")
        back()
        p.locator(".branches").wait_for(state="detached")
        click("Einstellungen")
        click("Kategorien")
        p.get_by_role("heading",name="Kategorien").wait_for()
        click("Bank")
        cat=p.locator(".cat-dialog")
        assert cat.get_by_label("Hauptkategorie",exact=True).input_value()=="Bank"
        cat.get_by_label("Freigabe Zinsen").uncheck()
        click("Unterkategorie hinzufügen")
        cat.get_by_label("Unterkategorie 2",exact=True).fill("Gebühren")
        click("Speichern")
        cat.wait_for(state="detached")
        click("Aktionen für Bank")
        p.once("dialog",lambda d:d.accept())
        click("Alle sperren")
        p.locator(".menu").wait_for(state="detached")
        click("Importieren")
        p.set_input_files("input[type=file]",dict(name="k.csv",mimeType="text/csv",
            buffer="Hauptkategorie;Unterkategorie\nBank;Zinsen\nBank;Zinsen\nBank;Bonus\nWohnen;Miete".encode()))
        click("Vorschau")
        p.locator(".choices input").last.uncheck()
        p.once("dialog",lambda d:d.accept())
        click("2 übernehmen")
        p.locator(".choices").wait_for(state="detached")
        assert not p.locator(".catalog").get_by_text("Wohnen",exact=True).count()
        assert p.locator(".catalog-table tbody tr").first.bounding_box()["height"]<72
        click("Bank")
        assert cat.get_by_label("Unterkategorie 1",exact=True).input_value()=="Bonus"
        for i in range(4,10):
            click("Unterkategorie hinzufügen")
            cat.get_by_label(f"Unterkategorie {i}",exact=True).fill("Gruppe "+str(i))
        click("Vorherige Seite")
        assert cat.locator(".option-row").count()==8
        assert cat.locator(".option-row").first.bounding_box()["height"]<60
        assert cat.evaluate("e=>e.scrollWidth<=e.clientWidth")
        check()
        click("Nächste Seite")
        assert cat.get_by_label("Unterkategorie 9",exact=True).input_value()=="Gruppe 9"
        p.once("dialog",lambda d:d.accept())
        click("Abbrechen")
        click("Bank")
        assert cat.locator(".option-row").count()==3
        back()
        cat.wait_for(state="detached")
        back()
        click("Sicherung und Sicherheit")
        p.get_by_text("Sicherung herunterladen").wait_for()
        back()
        click("Übersicht")
        for tab in ["Konten"]:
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
        click("Abgleich")
        back()
        p.locator(".hero").filter(has_text="Rücklage · Demo").wait_for()
        click("Neue Buchungen importieren")
        p.get_by_label("Offene Kategorien").select_option(label="Vor dem Import prüfen")
        p.get_by_text("Import für Rücklage · Demo", exact=True).wait_for()
        assert not p.locator("section.card").get_by_role("combobox",name="Zielkonto").count()
        assert p.locator("section.card").get_by_role("combobox",name="Importmodus").count()
        from datetime import date
        p.set_input_files("input[type=file]", dict(
            name="konto.csv", mimeType="text/csv",
            buffer=f"ID;Datum;Buchungstext;Betrag\nzz;{date.today()};Nur Ruecklage;12,34".encode(),
        ))
        single=p.locator("input[type=file]").evaluate("async e=>await e.files[0].text()")
        p.set_input_files("input[type=file]",dict(name="multi.csv",mimeType="text/csv",
            buffer=(single+f"\nzy;{date.today()};Abbruchtest;7").encode()))
        click("Importieren")
        def choose():
            main_field=p.locator(".sheet").get_by_role("combobox",name="Hauptkategorie",exact=True)
            sub=p.locator(".sheet").get_by_role("combobox",name="Unterkategorie",exact=True)
            assert sub.is_disabled()
            main_field.select_option(label="Mobilität")
            sub.select_option(label="Tanken")
            main_field.select_option(label="Bank")
            assert not sub.input_value() and "Tanken" not in sub.inner_text()
            main_field.select_option(label="Mobilität")
            sub.select_option(label="Tanken")
        choose()
        click("Weiter")
        p.locator(".sheet").get_by_text("Abbruchtest",exact=True).wait_for()
        p.locator(".sheet").get_by_role("button",name="Zurück",exact=True).click()
        assert p.locator(".sheet").get_by_label("Unterkategorie",exact=True).input_value()
        p.once("dialog",lambda d:d.accept())
        p.locator(".sheet").get_by_role("button",name="Abbrechen").click()
        assert not p.locator(".row").count()
        p.set_input_files("input[type=file]",dict(name="konto.csv",mimeType="text/csv",buffer=single.encode()))
        click("Importieren")
        choose()
        p.once("dialog",lambda d:d.accept())
        click("Vorschau")
        p.locator(".row").filter(has_text="Nur Ruecklage").wait_for()
        p.get_by_role("dialog",name="Mit dem Fuhrpark verbinden").wait_for()
        back()
        p.locator(".sheet").wait_for(state="detached")
        click("Neue Buchungen importieren")
        p.get_by_label("Offene Kategorien").select_option(label="Vor dem Import prüfen")
        p.get_by_role("combobox",name="Importmodus").select_option(label="Bestehende Buchungen korrigieren")
        p.set_input_files("input[type=file]",dict(name="fix.csv",mimeType="text/csv",
            buffer=f"ID;Datum;Buchungstext;Verwendungszweck;Unterkategorie;Betrag;Hauptkategorie\nzz;{date.today()};Nur Ruecklage;  Mein Zweck  ;Zinsen;12,34;Bank".encode()))
        p.once("dialog",lambda d:d.accept())
        click("Importieren")
        p.get_by_text("Bank / Zinsen",exact=False).first.wait_for()
        p.get_by_role("dialog",name="Mit dem Fuhrpark verbinden").wait_for()
        click("Keine")
        click("Keine übernehmen")
        p.locator(".sheet").wait_for(state="detached")
        p.get_by_text("Nur Ruecklage", exact=True).click()
        assert p.get_by_label("Verwendungszweck",exact=True).input_value()=="  Mein Zweck  "
        click("Abbrechen")
        click("Filter")
        click("Zurücksetzen")
        assert p.locator(".row").count() == 1
        click("Kontoeinstellungen")
        p.locator(".sheet input").nth(2).fill("100,00")
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        p.locator(".hero").filter(has_text="112,34").wait_for()
        back()
        p.get_by_role("heading",name="Konten").wait_for()
        back()
        p.locator(".rail").wait_for()
        click("Konten")
        p.locator(".row").filter(has_text="Giro · Demo").click()
        p.get_by_text("Gehalt · Demo", exact=True).wait_for()
        assert "Nur Ruecklage" not in p.inner_text("body")
        click("Konten")
        click("Alle Buchungen")
        p.get_by_text("Gehalt · Demo", exact=True).wait_for()
        p.locator(".row").filter(has_text="Nur Ruecklage").wait_for()
        click("Übersicht")
        p.locator(".rail button").filter(has_text="Rücklage").click()
        click("Buchung")
        assert "Rücklage" in p.locator(".sheet select").first.locator("option:checked").inner_text()
        p.get_by_label("Buchungstext", exact=True).fill("Mobile test")
        p.get_by_label("Betrag mit Vorzeichen", exact=False).fill("-12,38")
        choose()
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        p.get_by_text("Mobile test", exact=True).wait_for()
        click("Finanzen sperren")
        p.wait_for_selector(".hero")
        assert "Mobile test" not in p.inner_text("body")
        check()
        print("PASS mobile, forms, CSP, PIN, names")
        p.route(url+"host",lambda r:r.fulfill(content_type="text/html",body='<iframe src="/" width="375" height="800"></iframe>'))
        p.route(url+"start",lambda r:r.fulfill(content_type="text/html",body='<a href="/host">Open</a>'))
        p.goto(url+"start")
        p.locator("a").click()
        f=p.frame_locator("iframe")
        def click(t):
            f.get_by_role("button",name=t,exact=True).first.click()
        f.get_by_label("App-Passwort",exact=True).fill("sample-password")
        click("Öffnen")
        click("Finanzen")
        f.locator(".overlay input").fill("4321")
        click("Entsperren")
        click("Konten")
        f.locator(".row").first.click()
        f.locator(".account-actions").wait_for()
        def step():
            p.evaluate("history.back()")
        step()
        f.get_by_role("heading",name="Konten").wait_for()
        step()
        f.locator(".rail").wait_for()
        step()
        f.locator(".vehicle-picker").wait_for()
        step()
        f.locator(".vehicle-picker button[aria-pressed=true]").filter(has_text="Alle Fahrzeuge").wait_for()
        step()
        f.get_by_role("dialog").wait_for()
        click("Verlassen")
        p.wait_for_url(url+"start")
        assert not errors,errors
        print("PASS iframe: parent history, account, home, exit")
        p.goto(url)
        def click(t):
            p.get_by_role("button", name=t, exact=True).first.click()
        def sign_in():
            p.get_by_label("App-Passwort",exact=True).fill("sample-password")
            click("Öffnen")
            click("Finanzen")
            p.locator(".overlay input").fill("4321")
            click("Entsperren")
            p.get_by_role("button",name="Finanzen sperren").wait_for()
        sign_in()
        click("Einstellungen")
        click("Mit leerem Bestand starten")
        p.get_by_label("Aktuelles App-Passwort",exact=True).fill("sample-password")
        assert p.get_by_role("button",name="Sichern und leeren").is_disabled()
        p.get_by_label("Zur Bestätigung LEER eingeben").fill("LEER")
        check()
        p.once("dialog",lambda d:d.dismiss())
        click("Sichern und leeren")
        p.once("dialog",lambda d:d.accept())
        click("Sichern und leeren")
        sign_in()
        click("Erstes Konto anlegen")
        p.get_by_label("Kontoname").fill("Echtkonto")
        click("Speichern")
        p.locator(".rail button").filter(has_text="Echtkonto").wait_for()
        assert p.locator(".rail button").count()==1
        p.locator(".rail button").filter(has_text="Echtkonto").click()
        click("Neue Buchungen importieren")
        p.get_by_label("Offene Kategorien").select_option(label="Vor dem Import prüfen")
        data="ID;Datum;Buchungstext;Hauptkategorie;Unterkategorie;Betrag;Verwendungszweck\n"
        data+="a;20.12.2026;Zug;Urlaub;Rom;-20;Info\nb;21.12.2026;Bus;Urlaub;Wien;-10;Info\nc;22.12.2026;Ticket;;;5;  Original  "
        p.set_input_files("input[type=file]",dict(name="erst.csv",mimeType="text/csv",buffer=data.encode()))
        click("Importieren")
        p.locator(".group input").check()
        assert p.locator(".subchoice input:checked").count()==2
        check()
        click("Weiter")
        p.locator(".sheet").get_by_label("Hauptkategorie",exact=True).select_option(label="Urlaub")
        p.locator(".sheet").get_by_label("Unterkategorie",exact=True).select_option(label="Wien")
        p.once("dialog",lambda d:d.accept())
        click("Vorschau")
        p.locator(".sheet").wait_for(state="detached")
        p.locator(".row").filter(has_text="Ticket").wait_for()
        assert p.locator(".row").count()==3
        print("PASS first import, grouped approvals and manual assignment")
        def deferred(csv):
            click("Neue Buchungen importieren")
            p.set_input_files("input[type=file]",dict(name="offen.csv",mimeType="text/csv",buffer=csv.encode()))
            p.once("dialog",lambda d:d.accept())
            click("Importieren")
            p.locator("input[type=file]").wait_for(state="detached")
        deferred("ID;Datum;Buchungstext;Betrag\nd;23.12.2026;Shop A;-21\ne;23.12.2026;Shop B;-22")
        deferred("ID;Datum;Buchungstext;Betrag;Hauptkategorie;Unterkategorie\nd;23.12.2026;Shop A;-21;;\nf;23.12.2026;Bar;-11;Urlaub;Wien\ng;23.12.2026;Bus;-1;Urlaub;Rom")
        assert p.locator(".pickable").count()==2
        click("Alle Buchungen")
        assert "Urlaub / Wien" in p.inner_text("body")
        click("Nicht zugeordnet (2)")
        check()
        click("Zuordnung starten (2)")
        def assign(where):
            where.get_by_label("Hauptkategorie",exact=True).select_option(label="Urlaub")
            where.get_by_label("Unterkategorie",exact=True).select_option(label="Rom")
        assign(p.locator(".sheet"))
        click("Speichern und weiter")
        p.get_by_role("button",name="Nicht zugeordnet (1)").wait_for()
        click("Überspringen")
        click("Übersprungene prüfen")
        click("Schließen")
        click("Neue Buchungen importieren")
        p.set_input_files("input[type=file]",dict(name="custom.csv",mimeType="text/csv",buffer="Tag;Text;Wert;Andere;Info\n23.12.2026;Shop C;-2;A;Hinweis".encode()))
        for label,idx in [("Datum",0),("Buchungstext",1),("Betrag mit Vorzeichen",2),("Verwendungszweck",4)]:
            p.locator(".mapping").get_by_label(label,exact=True).select_option(value=str(idx))
        p.get_by_label("Spaltennamen für dieses Konto merken").check()
        check()
        p.once("dialog",lambda d:d.accept())
        click("Importieren")
        p.locator("input[type=file]").wait_for(state="detached")
        click("Alle 2 Treffer markieren")
        assign(p)
        p.once("dialog",lambda d:d.accept())
        click("2 zuordnen")
        p.get_by_text("Alle Buchungen sind zugeordnet.",exact=True).wait_for()
        click("Alle Buchungen")
        assert p.locator(".row").count()==8
        check()
        print("PASS mobile deferred, duplicate, account queue, single and multi assignment")
        click("Einstellungen")
        click("Mit leerem Bestand starten")
        p.get_by_label("Aktuelles App-Passwort",exact=True).fill("sample-password")
        with p.expect_download() as download:
            click("Wechsel-Sicherung herunterladen")
        import json
        assert json.loads(download.value.path().read_text())["format"]=="ff31"
        check()
        click("Finanzen sperren")
        p.get_by_text("Noch kein Fahrzeug",exact=True).wait_for()
        print("PASS mobile switch to empty, first account, recovery download")
    except:
        print(errors, p.inner_text("body")[:470])
        raise
    finally:
        server.terminate()
        server.wait()
