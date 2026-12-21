# 2.2.0 – Datumseingabe und altersabhängiger Fahrzeugwert

- Alle Datums- und Monatsfelder in Bearbeitungsdialogen: direkte Eingabe (TT.MM.JJJJ / MM.JJJJ, auch ohne Punkte) sowie Auswahl von Jahr, Monat und Tag. Ungültige Kalenderdaten werden zurückgewiesen. Speicherung unverändert im ISO-Format.
- Fahrzeug: Baujahr, optionale Erstzulassung, degressive geschätzte Wertberechnung ab Anschaffung, jährliche Rate, Mindestrestwert und datierte manuelle Bewertung.
- Statistikmodi: Ausgaben inkl. Anschaffung, Kosten inkl. geschätztem Wertverlust, nur laufende Kosten. Kein Doppelzählen. Periodenwertverlust, Wertverlust/km, geschätzter aktueller Wert und Verlust der nächsten 12 Monate.
- Fahrzeugexport erweitert. Fiktive Demo-Fahrzeuge mit Baujahren; aktive Daten werden beim Update nicht ersetzt. Bestehende Fahrzeuge erhalten keine erfundenen Baujahre.
- Regressionstests für Kalender, Schaltjahre, ISO-Speicherung, Wertberechnung, Jahresabgleich und Kostenmodi; Korrekturen aus 2.1.1 bleiben erhalten.

# 2.1.1 – Darstellung der Fuhrpark-Menüs korrigiert

- Einkaufsliste, Kennzeichen und Buchungsabgleich werden wieder als Bedienoberfläche dargestellt statt als JavaScript-Ausdruck.
- Regressionstest prüft die tatsächlichen Panel-Elemente und ihre Bedienelemente.
- Keine Änderung am Datenformat, an Testdaten oder am Speicherverhalten.

# 2.1.0 – OEM-Stämme, Fahrzeugkosten und Buchungsabgleich

- Additive Erweiterung ohne Löschen bestehender Daten; Testdaten nur bei Erststart oder ausdrücklich bestätigtem Demo-Reset, alternativ separater Testbackup-Download.
- Anschaffung, Kostenarten, Pickerl-Historie, Kennzeichen und gespeicherte Versicherungsaufteilung.
- Finanz/Fuhrpark-Abgleich mit einstellbarer Datumstoleranz und Schutz vor mehrfachen Zuordnungen.
- Wartungsmaske mit Standardteilen und gefilterter OEM-/Zubehörsuche, Mengen und automatischer Fahrzeugzuordnung.
- OEM-Alternativen, Zubehörartikel, getrennte Variantenbestände, Mindestbestand, Einkaufshistorie, Einkaufsliste mit historischen Händlervorschlägen.
- Erweiterte fiktive Fixtures; neue Domänen- und API-Migrationstests. Kein echter ARM64- oder Browser-End-to-End-Test in dieser Umgebung.

# 2.0.1 – Vollständig fiktive Testdaten

- Neue Musterkonten, Kategorien, Beträge, Texte und Umbuchungen ohne Bezug zu echten Finanzdaten.
- Toyota Yaris, Ford Focus und Renault Kangoo als fiktive Fahrzeuge; neue Kilometerstände, Reparaturen, Tankungen und Lagerdaten, keine echten Teilenummern oder Fahrzeugkennungen.
- Bestehende Daten bleiben beim Update unverändert. Demo-Testdaten können bewusst neu geladen werden (Bestätigung nötig).
- Automatisierte Domänen-, HTTP/SQLite- und Demo-Reset-Tests bestanden.

# 2.0.0 – Erste Home-Assistant-Testversion

- ARM64- und AMD64-App mit Ingress ohne freigegebenen Netzwerkport.
- Verschlüsselte, revisionsgeprüfte SQLite-Speicherung im dauerhaften App-Datenordner.
- Gemeinsamer Datenbestand für Windows und Android, Konfliktwarnung und Backup bei parallelen Änderungen.
- V1.7-Testdaten, Finanz- und Fuhrparkfunktionen; Sicherungen kompatibel mit V16.
- App-Passwort, automatische Sperre im Normalbetrieb, CSV-/XLSX-Import und -Export.
- Vollständige Löschfunktion für Beispieldaten (inkl. Fuhrpark) mit Bestätigung.
- HTTP-Hinweis, HTTPS für echte Daten erforderlich; keine automatische Backup-Planung in V2.0.
