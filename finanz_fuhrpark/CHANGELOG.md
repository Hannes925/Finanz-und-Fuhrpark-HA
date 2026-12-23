# 2.7.2 – Buchungsimport und Anfangssaldo

- Buchungen verwenden den vorzeichenbehafteten Betrag. CSV- und Excel-Vorlagen enthalten sieben Spalten. Alte Saldenfelder werden ignoriert.
- Jeder Import behält Anfangssaldo und Startdatum bei. Bei historischen Daten das Startdatum prüfen.
- Unter Konten lässt sich der Anfangssaldo aus einem bekannten Tagesendsaldo berechnen und vor dem Speichern prüfen.

# 2.7.1 – Schraubensätze und Teileimport

- Die Teileliste verlinkt alle zugehörigen Sätze mit der Menge je Satz. Die Satzdetails führen zu den Einzelteilen.
- Gemeinsamer Import mit optionalen Spalten Satzstatus und Vergleichsnummern. Offene Mengen bleiben offen.
- Bestehende Artikel behalten Bestand, IDs und Historie. Abweichende Stücklisten blockieren den Import. Vor dem Update sichern.

# 2.7.0 – Werkstattansicht mit optionaler Finanz-PIN

- Nach der Anmeldung mit dem bestehenden App-Passwort öffnet sich der Fuhrpark.
- Einstellungen → Finanz-PIN zum Einrichten, Ändern und Deaktivieren. Keine voreingestellte PIN.
- Bei aktivem Sichtschutz erfordern Finanzen, Buchungsabgleich und Einstellungen einschließlich Backup und Export eine Freigabe. Die Rückkehr in den normalen Fuhrpark beendet die Freigabe in dieser Ansicht.
- Bei Kennzeichen sind Zahlungsnotizen ausgeblendet. Das Übernehmen einer Kontobuchung und Bearbeiten von Beiträgen erfordern eine einmalige Freigabe. Fahrzeugkosten und Bestellungen bleiben sichtbar.
- Kein separates Benutzerkonto und keine zusätzliche Verschlüsselung. Das bisherige App-Passwort kann die Ansicht bei vergessener PIN entsperren.

# 2.6.0 – Importvorlagen und Vollbetankungen

- Einstellungen → Import bietet für Buchungen, Tankungen und Ersatzteile jeweils eine leere Excel- und CSV-Vorlage. Vorlagen für Tankungen und Ersatzteile auch in den jeweiligen Fuhrparkansichten.
- Neue Spalte „Voll getankt“ mit Ja/Nein-Auswahl in Excel. Jede Zeile hat Vorrang vor dem Standardwert im Importdialog. Alte Listen ohne diese Spalte bleiben verwendbar.
- Vorschau zählt Voll- und Teilbetankungen. Ungültige Angaben erscheinen im Prüfbericht. Kennzeichnung in der Tankübersicht und im Export.
- Kein automatischer Austausch bestehender Daten. Keine nachträgliche Änderung bisheriger Tankungen.

# 2.5.0 – Sammelbearbeitung, Teileimport und Schraubensätze

- Buchungen nach Text, Betrag und Datum (exakt oder Bereich), Konto, Kategorien und Fuhrparkzuordnung filtern. Spalten sortieren und alle Treffer über die Anzeigegrenze hinaus auswählen.
- Kategoriezuweisung mit optionalen Regeln für identische Buchungstexte. Fuhrparkabgleich für die Auswahl mit globaler Eindeutigkeitsprüfung. Letzte Sammelaktion je Typ innerhalb der Sitzung rückgängig machen.
- CSV/XLSX-Import mit Fahrzeugzuordnungen, Vorschau, manueller Zuordnung unbekannter Namen und Stücklisten für Schrauben.
- Schraubensätze in OEM-Details öffnen oder bei Wartung vollständig verbrauchen. Geöffnete Bestände je Satz getrennt, Restmengen und Rückverweise.
- Freiwillige neue Demo mit Motointegrator und AUTODOC, je 20 Positionen inklusive Lager, Fremdteilen und Elternfahrzeug. Bestehende Daten werden beim Update nicht ersetzt.

# 2.4.0 – Versicherung und Tankungen zuordnen

- Versicherung → Auto sowie Auto → Tanken / Kraftstoff grenzen den Buchungsabgleich ein. Bereits verknüpfte Buchungen bleiben zugänglich, auch nach Kategorieänderungen.
- Versicherungsbeitrag aus einer Abbuchung direkt einem Kennzeichen zuordnen. Gleiche Beiträge im eingestellten Zeitraum werden vor der Neuanlage geprüft. Bestehende Aufteilungen bleiben beim Verknüpfen erhalten.
- Keine leeren Zuordnungslisten bei fehlenden Treffern. Bei fachfremden Kategorien wie Strom entfällt die Schaltfläche. Die manuelle Bestätigung ergänzt leere Kategorien, wenn passende Kategorien existieren.
- 1.098 fiktive Buchungszeilen bei neuer Demo. Kein automatischer Demo-Reset.

# 2.3.0 – Sammelbestellungen und lernender Buchungsabgleich

- Bestellkopf mit mehreren Positionen, Fahrzeug- oder Lagerzuordnung, Fremdpositionen ohne Stamm/Lager, Liefermengen, Retouren, Storno, Versand/Rabatt mit centgenauer Aufteilung, Händlergutschriften und Auslagenerstattungen.
- Einkaufspreise und eigene Wareneingänge bleiben mit OEM-Stamm und Alternativen verzahnt. Versand/Rabatt werden auf Bestellungsebene zugeordnet, nicht auf den Einzelpreis im Lager aufgeschlagen. Historische Einkäufe unverändert, ggf. nach Händler, Bestellnummer und Datum zusammengefasst. Bestehende einzeln verknüpfte Einkäufe bleiben getrennt.
- Abgleich auf Bestellebene statt einzelner Ersatzteile. Exakter Betrag, einstellbare Datumstoleranz, Punktbewertung für Text und Referenzen, lokal gespeicherte Regeln aus bestätigten Zuordnungen. Mehrdeutige Treffer nur manuell; Automatik optional, nur bei hoher Punktzahl und Referenz oder bestätigter Regel. Manuelle Teilzahlungen und positive Gutschriften/Rückzahlungen. Keine neuen Bankbuchungen. Änderungsprotokoll; Verknüpfung aufheben ohne Löschen der Buchungen.
- Fiktive Demo: 1.097 Buchungszeilen, 92 Umbuchungspaare, 3 Fahrzeuge, 80 Tankungen, 33 Wartungs-/Reparatureinträge, 9 Wartungspläne, 60 OEM-Stämme, 150 Alternativen, 300 historische Einkäufe plus 48 neue Sammelbestellungen mit 192 Positionen (32 Fremdteile), 13 Versicherungsbeiträge, Retouren, Teilzahlungen, Gutschriften und Rückzahlungen.
- Testdaten werden beim Update nicht eingespielt. Separater Demo-Reset oder verschlüsselter Testbackup-Download. Neue Exporte für Bestellungen und Abgleichprotokoll.
- Automatisierte Domänen-, UI-Markup- und echte HTTP/SQLite-Tests. Kein Test auf tatsächlichem Home Assistant/Raspberry Pi oder in einer vollständigen Browser-Engine.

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
