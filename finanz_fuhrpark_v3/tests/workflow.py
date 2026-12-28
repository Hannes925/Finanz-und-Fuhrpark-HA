"""Browser test: Bank Austria import, repeated rows, suggestions, rules, undo, fuel."""
import os, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

plain = lambda s: re.sub(r"[\u00a0\u202f]", " ", s)
base = Path(__file__).resolve().parents[1]
url = "http://127.0.0.1:18642/"
shots = os.getenv("SHOTS")
with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--no-proxy-headers", "--no-access-log", "--port", "18642"],
        cwd=base, env={**os.environ, "FF_DIR": folder, "FF_LOCAL": "1"},
    )
    try:
        for i in range(60):
            try:
                urllib.request.urlopen(url)
                break
            except OSError:
                time.sleep(0.2)
        b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"), args=["--no-sandbox"])
        p = b.new_page(viewport={"width": 390, "height": 844})
        p.set_default_timeout(6500)
        errors, dialogs = [], []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))

        def click(t):
            p.get_by_role("button", name=t, exact=True).first.click()

        def check(name):
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
            assert not errors, errors
            if shots:
                p.screenshot(path=f"{shots}/{name}.png")

        def pick(where, main, sub):
            where.get_by_label("Hauptkategorie", exact=True).select_option(label=main)
            where.get_by_label("Unterkategorie", exact=True).select_option(label=sub)

        p.clock.install()
        p.goto(url)
        p.wait_for_selector("input[autocomplete=new-password]")
        for i, v in enumerate(["sample-password"] * 2 + ["4321"] * 2):
            p.locator("input[type=password]").nth(i).fill(v)
        click("Einrichten")
        click("Finanzen")
        p.fill(".overlay input", "4321")
        click("Entsperren")
        p.locator(".rail button").first.click()

        head = "Buchungsdatum;Valutadatum;Buchungstext;Interne Notiz;Währung;Betrag;Belegdaten\r\n"
        def row(day, text, amount):
            return f"{day};{day};{text};;EUR;{amount};\r\n"
        first = head + "".join([
            row("01.12.2026", "HOFER DANKT 0412 K1 30.11.", "-20,00"),
            row("02.12.2026", "HOFER DANKT 0977 K1 01.12.", "-30,00"),
            row("03.12.2026", "A1 TELEKOM 5551", "-1.200"),
            row("04.12.2026", "OMV 2233 K1 03.12.", "-61,65"),
            row("05.12.2026", "OMV 2233 K1 04.12.", "-10,00"),
        ])
        def load(text):
            click("Neue Buchungen importieren")
            p.set_input_files("input[type=file]", dict(name="umsatz.csv", mimeType="text/csv", buffer=text.encode("cp1252")))
            p.get_by_text("Export der Bank Austria erkannt").wait_for()
        load(first)
        check("1-import")
        click("Importieren")
        p.get_by_role("button", name="Nicht zugeordnet (5)").wait_for()
        assert "5 offen" in dialogs[-1]
        assert "1.200,00" in p.inner_text("body")

        click("Zuordnung starten (5)")
        sheet = p.locator(".sheet")
        def showing(text):
            sheet.locator("strong", has_text=text).first.wait_for()
        showing("OMV 2233 K1 04.12.")
        click("Neue Kategorie anlegen")
        p.get_by_label("Neue oder vorhandene Hauptkategorie").fill("Fahrzeug")
        p.get_by_label("Neue Unterkategorie").fill("Tanken")
        check("2-neue-kategorie")
        click("Anlegen und auswählen")
        assert sheet.get_by_label("Unterkategorie", exact=True).locator("option:checked").inner_text() == "Tanken"
        p.get_by_label("Verwendungszweck", exact=True).fill("Diesel")
        click("Speichern und weiter")
        # The next one is proposed from the first.
        showing("OMV 2233 K1 03.12.")
        p.get_by_text("Vorschlag aus 1 früheren Buchung").wait_for()
        assert sheet.get_by_label("Unterkategorie", exact=True).locator("option:checked").inner_text() == "Tanken"
        check("3-vorschlag")
        click("Speichern und weiter")
        showing("A1 TELEKOM")
        click("Letzte Zuordnung rückgängig")
        showing("OMV 2233 K1 03.12.")
        p.get_by_role("button", name="Nicht zugeordnet (4)").wait_for()
        click("Speichern und weiter")
        showing("A1 TELEKOM")
        click("Überspringen")
        showing("HOFER DANKT 0977")
        sheet.get_by_role("button", name="Zurück", exact=True).click()
        showing("A1 TELEKOM")
        click("Überspringen")
        # New subcategory below an existing main category.
        click("Neue Kategorie anlegen")
        p.get_by_label("Neue oder vorhandene Hauptkategorie").fill("fahrzeug")
        p.get_by_label("Neue Unterkategorie").fill("Falsch")
        click("Anlegen und auswählen")
        assert sheet.get_by_label("Hauptkategorie", exact=True).locator("option:checked").inner_text() == "Fahrzeug"
        click("Neue Kategorie anlegen")
        p.get_by_label("Neue oder vorhandene Hauptkategorie").fill("Haushalt")
        p.get_by_label("Neue Unterkategorie").fill("Lebensmittel")
        click("Anlegen und auswählen")
        p.get_by_label("Alle 2 ähnlichen offenen Buchungen zuordnen").check()
        p.get_by_label("Künftig automatisch zuordnen").check()
        assert p.get_by_label("Wenn der Text vorkommt").input_value() == "HOFER DANKT"
        check("4-regel")
        click("Speichern und weiter")
        p.get_by_role("button", name="Nicht zugeordnet (1)").wait_for()
        click("Fertig")
        click("Alle Buchungen")
        p.locator(".search input").fill("Diesel")
        assert p.locator(".row").count() == 1
        p.locator(".search input").fill("")

        # The follow-up export overlaps.
        load(first + row("06.12.2026", "HOFER DANKT 0412 K1 05.12.", "-20,00") + row("07.12.2026", "Neu", "-1,00")
             + row("02.12.2026", "Vergessen", "-7,00"))
        click("Importieren")
        p.get_by_role("dialog", name="Diese Buchungen auslassen?").wait_for()
        sheet.get_by_text("Fehlt im bereits importierten Zeitraum (1)").wait_for()
        sheet.get_by_text("Der letzte Import endete am 05.12.2026").wait_for()
        assert "0 von 1" in sheet.inner_text()
        check("5-dubletten")
        click("Keine übernehmen")
        p.get_by_role("button", name="Nicht zugeordnet (2)").wait_for()
        assert "2 neue Buchungen" in dialogs[-1] and "1 durch Regeln" in dialogs[-1]
        load(first)
        click("Importieren")
        p.get_by_text("Keine neuen Buchungen in der Datei. Letzter Import bis 07.12.2026.").wait_for()

        # Later imports do not create categories. The one from the file is prefilled.
        p.get_by_text("Neue legt der Import nicht").wait_for()
        p.set_input_files("input[type=file]", dict(name="x.csv", mimeType="text/csv", buffer=(
            "Datum;Buchungstext;Betrag;Hauptkategorie;Unterkategorie\n08.12.2026;Tierarzt;-9,00;Haustier;Arzt\n").encode()))
        p.get_by_text("Kategorien aus Hauptkategorie").wait_for()
        click("Importieren")
        p.get_by_role("button", name="Nicht zugeordnet (3)").wait_for()
        assert "werden nicht angelegt" in dialogs[-1] and "Haustier / Arzt" in dialogs[-1]
        click("Zuordnung starten (3)")
        showing("Tierarzt")
        click("Neue Kategorie anlegen")
        assert p.get_by_label("Neue Unterkategorie").input_value() == "Arzt"
        click("Anlegen und auswählen")
        click("Speichern und weiter")
        p.get_by_role("button", name="Nicht zugeordnet (2)").wait_for()
        click("Schließen")

        # Learning: three HOFER bookings exist, the rule is removed first.
        click("Einstellungen")
        click("Zuordnungsregeln")
        p.locator(".row").filter(has_text="HOFER DANKT").click()
        check("9-regel-bearbeiten")
        click("Löschen")
        p.get_by_text("Noch keine Regeln").wait_for()
        click("Konten")
        p.locator(".row").first.click()
        load(head + row("10.12.2026", "HOFER DANKT 0001 K1 09.12.", "-3,00") + row("10.12.2026", "PAYPAL *X", "-4,00"))
        check("10-lernen")
        click("Importieren")
        sheet.get_by_text("hofer dankt → Haushalt / Lebensmittel (1)").wait_for()
        check("14-haken-import")
        sheet.locator(".group input").nth(1).uncheck()
        assert sheet.locator(".group input").first.is_checked() is False
        click("Alle")
        click("1 zuordnen")
        p.get_by_role("button", name="Nicht zugeordnet (3)").wait_for()
        assert "1 gelernt" in dialogs[-1] and "hofer dankt → Haushalt / Lebensmittel (1)" in dialogs[-1]
        click("Bekannte Buchungen automatisch zuordnen")
        p.get_by_text("Noch keine offenen Buchungen, die sicher bekannt sind.").wait_for()
        check("11-offen")
        click("Alle Buchungen")
        click("Filter")
        p.get_by_label("Nur automatisch gelernte Zuordnungen").check()
        assert p.locator(".list .row").count() == 1 and "automatisch" in p.locator(".list .row").inner_text()
        click("Zurücksetzen")
        # A second account: assign a transfer by hand, undo it, assign it again.
        click("Übersicht")
        click("Konten")
        click("Konto")
        p.get_by_label("Kontoname", exact=True).fill("Zweitkonto")
        click("Speichern")
        sheet.wait_for(state="detached")
        p.locator(".row").filter(has_text="Girokonto").click()
        click("Nicht zugeordnet (3)")
        click("Zuordnung starten (3)")
        first_ = sheet.locator("strong").nth(1).inner_text()
        click("Als Umbuchung zuordnen")
        p.get_by_text("Sie wird angelegt.").wait_for()
        check("12-umbuchung")
        click("Umbuchung speichern")
        sheet.get_by_text("2 offen").wait_for()
        click("Letzte Zuordnung rückgängig")
        sheet.get_by_text("3 offen").wait_for()
        showing(first_)
        click("Schließen")
        click("Alle Buchungen")
        p.locator(".list .row").filter(has_text=first_).click()
        click("Als Umbuchung zuordnen")
        click("Umbuchung speichern")
        sheet.wait_for(state="detached")
        p.locator(".list .row").filter(has_text=first_).click()
        assert "Umbuchung mit Zweitkonto" in sheet.inner_text()
        assert "4,00" in sheet.inner_text() and "NaN" not in sheet.inner_text()
        check("13-umbuchung-offen")
        click("Umbuchung lösen")
        p.get_by_role("button", name="Nicht zugeordnet (3)").wait_for()

        # A locked category stays in the report and on its bookings.
        click("Einstellungen")
        click("Kategorien")
        click("Aktionen für Haushalt")
        click("Alle sperren")
        p.locator(".menu").wait_for(state="detached")
        click("Übersicht")
        p.locator(".categories button").filter(has_text="Haushalt").click()
        sub = p.locator(".branches button").filter(has_text="Lebensmittel").first
        entries = p.locator(".branches .entries")
        # One click opens and closes, a double click always shows the bookings.
        sub.click()
        entries.wait_for()
        sub.click()
        entries.wait_for(state="detached")
        for _ in range(2):
            sub.dblclick()
            p.wait_for_timeout(100)
            assert entries.count() == 1
        assert sub.locator("small").inner_text().split()[0] == str(entries.locator(".row").count())
        assert p.locator(".branches > *").nth(1).get_attribute("class").count("entries"), "directly below"
        sub.scroll_into_view_if_needed()
        check("17-unterkategorie")
        p.locator(".branches .list button").first.click()
        assert "gesperrt" in sheet.get_by_label("Unterkategorie", exact=True).locator("option:checked").inner_text()
        p.get_by_label("Verwendungszweck", exact=True).fill("Notiz")
        click("Speichern")
        sheet.wait_for(state="detached")
        click("Finanzen sperren")

        # Fuel: thousands separators, cost per km from the odometer.
        click("Fahrzeug anlegen")
        p.get_by_label("Bezeichnung", exact=True).fill("Wagen")
        click("Speichern")
        sheet.wait_for(state="detached")
        click("Tanken")
        p.locator("nav").get_by_text("Tanken", exact=True).click()
        if sheet.count():
            click("Abbrechen")
            p.locator("nav").get_by_text("Tanken", exact=True).click()
        p.get_by_text("Import und Vorlagen").click()
        csv = ("Datum;Kilometerstand;Strecke;Liter;Literpreis EUR;Voll getankt;Wartung\n"
               "01.11.2026;90.000;;40;1,500;ja;\n10.11.2026;90.600;;40;1,500;ja;\n20.11.2026;91.200;37;40;1,500;ja;\n")
        p.set_input_files("input[type=file]", dict(name="t.csv", mimeType="text/csv", buffer=csv.encode()))
        click("Importieren")
        p.locator(".row").filter(has_text=re.compile(r"90\s000 km")).wait_for()
        assert "90 000 bis 91 200 km" in plain(dialogs[-1]) and "180,00" in dialogs[-1]
        click("Kosten")
        body = plain(p.inner_text("body"))
        assert "1 200 km" in body and "0,15 €/km" in body, body
        check("7-kosten")
        click("Wartung")
        click("Arbeit")
        p.get_by_label("Arbeit", exact=True).fill("Ölwechsel")
        p.get_by_label("Nächste Wartung km").fill("92500")
        click("Speichern")
        sheet.wait_for(state="detached")
        click("Tanken")
        click("Tankung")
        assert "noch 1 300 km" in plain(sheet.inner_text())
        check("8-tanken")
        p.get_by_label("Kilometerstand", exact=True).fill("191300")
        p.get_by_label("Liter", exact=True).fill("40")
        p.get_by_label("Preis pro Liter (€)").fill("1.5")
        click("Speichern")
        sheet.wait_for(state="detached")
        assert "mehr als der bisherige Stand" in dialogs[-1]

        # A bank import links the insurance and offers fuel, one cent off.
        p.locator("nav").get_by_text("Kennzeichen", exact=True).click()
        click("Kennzeichen")
        if not sheet.count():
            p.locator("button.primary").first.click()
        p.get_by_label("Kennzeichen", exact=True).fill("XX 123 AB")
        click("Speichern")
        sheet.wait_for(state="detached")
        click("Finanzen")
        p.fill(".overlay input", "4321")
        click("Entsperren")
        click("Konten")
        p.locator(".row").filter(has_text="Girokonto").click()
        def detail(day, text, amount, note):
            return f"{day};{day};{text};;EUR;{amount};{note}\r\n"
        def cars(extra=""):
            return head + (detail("02.11.2026", "OMV 1", "-60,01", "") + detail("11.11.2026", "OMV 2", "-60,00", "")
                           + detail("12.11.2026", "UNIQA", "-50,00", "WECHSELKZ XX-123AB,inkl. VersSt. 12,34")
                           + detail("13.11.2026", "UNIQA", "-51,00", "WECHSELKZ XX-123AB,inkl. VersSt. 12,34") + extra)
        load(cars())
        click("Importieren")
        sheet.get_by_text("Versicherung → XX 123 AB (2)").wait_for()
        sheet.get_by_text("Tankung → Wagen (2)").wait_for()
        assert "4 von 4" in sheet.inner_text()
        check("15-haken-fuhrpark")
        sheet.locator("label", has_text="OMV 1").locator("input").uncheck()
        sheet.locator("label", has_text="51,00").locator("input").uncheck()
        assert sheet.locator(".head input").first.evaluate("e => e.indeterminate")
        click("2 verbinden")
        sheet.wait_for(state="detached")
        # Unticked entries do not come back after the next import, but on demand.
        click("Alle Buchungen")
        load(cars(detail("11.12.2026", "BAECKER", "-1,00", "")))
        click("Importieren")
        p.get_by_text("BAECKER").first.wait_for()
        assert not sheet.count()
        click("Abgleich")
        assert p.get_by_role("button", name="· Lösen").count() == 2
        click("1 eindeutige Treffer verbinden")
        sheet.get_by_text("0 von 1").wait_for()
        click("Abbrechen")
        click("Versicherungen nach Kennzeichen verknüpfen")
        sheet.get_by_text("0 von 1").wait_for()
        click("Alle")
        click("1 verbinden")
        sheet.wait_for(state="detached")
        expect(p.get_by_role("button", name="· Lösen")).to_have_count(3)
        check("16-abgleich")
        p.get_by_role("button", name="· Lösen").first.click()
        expect(p.get_by_role("button", name="· Lösen")).to_have_count(2)
        click("Finanzen sperren")

        # The server session follows typing. Fake the clock instead of waiting.
        pings = []
        p.on("request", lambda r: pings.append(r.url) if r.url.endswith("/ping") else None)
        click("Wartung")
        click("Arbeit")
        for _ in range(8):
            p.get_by_label("Arbeit", exact=True).press_sequentially("lang ")
            p.clock.run_for(50000)
        assert p.get_by_label("Arbeit", exact=True).input_value().count("lang") == 8
        assert len(pings) >= 4, pings
        p.clock.run_for(300000)
        p.get_by_role("heading", name="Anmelden").wait_for()
        assert not errors, errors
        print("PASS Bank Austria workflow, suggestions, undo, rules, duplicates, locks, fuel, session")
    except BaseException:
        print(errors, dialogs[-2:], p.inner_text("body")[:900])
        p.screenshot(path="/tmp/fail.png")
        raise
    finally:
        server.terminate()
        server.wait()
