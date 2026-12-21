# Finanz & Fuhrpark – Home Assistant

Ab V2.7 startet die App nach der Anmeldung im Fuhrpark. Den optionalen Sichtschutz unter Einstellungen → Finanz-PIN einrichten. Das App-Passwort bleibt erhalten.

Öffentliches Installationsrepository. Version 2.7.0 (Testversion), aarch64 und amd64.

**Installation:** Einstellungen → Apps → App-Store → Repositorys → `https://github.com/Hannes925/Finanz-und-Fuhrpark-HA` hinzufügen. App installieren und öffnen. Siehe [Anleitung](finanz_fuhrpark/DOCS.md).

Beim ersten Start werden ausschließlich erfundene Testdaten angelegt. Persönliche Finanzdaten sind nicht im Repository enthalten und gehören niemals nach GitHub. Der tatsächliche Home-Assistant-/ARM64-Container-Test steht noch aus. Für echte Daten HTTPS verwenden.

Künftige geprüfte Releases werden über den Home-Assistant-App-Store als Updates angeboten. Vor jedem Update eine Sicherung erstellen.

V2.7.0: Excel- und CSV-Vorlagen, Voll- und Teilbetankungen, Sammelbearbeitung, Teileimport mit Fahrzeugen, Schraubensätze, Kategorieabgleich für Versicherungen und Tankungen, Sammelbestellungen, Fremdteile, Wareneingang/Retouren, intelligenter lokaler Buchungsabgleich und umfangreiche Beispieldaten. Bestehende Daten bleiben erhalten; Testdaten werden nie beim Update geladen. Siehe [Änderungen](finanz_fuhrpark/CHANGELOG.md).
