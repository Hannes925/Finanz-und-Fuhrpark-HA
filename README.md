# Finanz & Fuhrpark – Home Assistant

Öffentliches Installationsrepository. Version 2.2.0 (Testversion), aarch64 und amd64.

**Installation:** Einstellungen → Apps → App-Store → Repositorys → `https://github.com/Hannes925/Finanz-und-Fuhrpark-HA` hinzufügen. App installieren und öffnen. Siehe [Anleitung](finanz_fuhrpark/DOCS.md).

Beim ersten Start werden ausschließlich erfundene Testdaten angelegt. Persönliche Finanzdaten sind nicht im Repository enthalten und gehören niemals nach GitHub. Der tatsächliche Home-Assistant-/ARM64-Container-Test steht noch aus. Für echte Daten HTTPS verwenden.

Künftige geprüfte Releases werden über den Home-Assistant-App-Store als Updates angeboten. Vor jedem Update eine Sicherung erstellen.

V2.2.0: OEM-Ersatzteilstämme, Kennzeichenverwaltung, Buchungsabgleich, Einkaufsliste, Pickerlhistorie und Kostenfilter. Bestehende Daten bleiben erhalten; Testdaten werden nie beim Update geladen. Siehe [Änderungen](finanz_fuhrpark/CHANGELOG.md).

**Neu in V2.2.0:** direkte Datumseingabe, Kalender mit Jahresauswahl, Baujahr/Erstzulassung und altersabhängige geschätzte Wertberechnung mit getrennten Kostenmodi. Bestehende Daten bleiben unverändert. Siehe [Änderungen](finanz_fuhrpark/CHANGELOG.md).
