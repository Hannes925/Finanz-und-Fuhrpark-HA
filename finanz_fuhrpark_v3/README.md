# Finanz und Fuhrpark 3 · Beta 1

Diese Test-App wird separat neben 2.7.2 installiert. Sie hat einen eigenen Eintrag, ein eigenes Passwort und eine eigene Datenbank. Die produktive V2 bleibt verfügbar. Änderungen werden zwischen beiden Installationen nicht synchronisiert.

## Installation

1. In Home Assistant den App-Store öffnen und die Suche nach Aktualisierungen starten. Das Repository https://github.com/Hannes925/Finanz-und-Fuhrpark-HA muss nur einmal hinzugefügt werden.
2. **Finanz und Fuhrpark 3 · Test** auswählen, installieren und starten. Beim ersten lokalen Build werden Node- und Python-Pakete heruntergeladen.
3. Zuerst mit erfundenen Testdaten ausprobieren. Als Alternative ein leeres Konto anlegen oder gleich beim ersten Start eine verschlüsselte Sicherung auswählen. Bei einer leeren Installation das Startdatum vor dem historischen Buchungsimport setzen.

## Sicherung aus Version 2

- In 2.7.2 unter Einstellungen → Backup & Export die verschlüsselte JSON-Sicherung herunterladen. Das Original getrennt aufbewahren. Eine Excel-Datei enthält keinen vollständigen App-Datenbestand.
- In der neuen App zum ersten Start **V2- oder V3-Sicherung** auswählen. Passwort der Sicherung eingeben und Kopie übernehmen. Eine bestehende Finanz-PIN bleibt bestehen. Wer bereits mit Testdaten gestartet hat, kann unter Verwaltung → Datensicherung eine Sicherung wiederherstellen. Das ersetzt den V3-Testbestand. Vorher sichern.
- Salden, Anfangsdaten, Buchungen, Zuordnungen und Lagerbestände mit V2 vergleichen. V2 während der Testphase weiter als führende Installation verwenden. Keine parallele Pflege echter Daten.
- Beim Wechsel in den Fuhrpark wird der optionale Finanz-Sichtschutz wieder aktiv. Die PIN ist für den Werkstattbetrieb gedacht. Das App-Passwort bleibt für die Verschlüsselung erforderlich. Für echte Daten nur HTTPS verwenden.

## Stand der Umstellung

Vue und TypeScript übernehmen die Hauptansichten, Konten, Buchungen, Umbuchungen, Filter, Ausgabengruppen, Tankerfassung und Bestellübersicht. Über **Alle Funktionen** und einzelne Bearbeitungsaktionen öffnen sich die Werkzeuge aus 2.7.2 in der neuen App. Darunter sind Datenimport, komplexe Wartungen, OEM- und Lagerpflege, Buchungsabgleich und PIN-Einstellungen. Dialog abschließen und über **Zurück zu V3** in die Übersicht wechseln.

FastAPI speichert verschlüsselte Zeilen in SQLite. Die lokalen Dateien zeigen Tabellen, Anzahl und Positionsverweise. Inhalte und fachliche IDs sind verschlüsselt. Verschachtelte Details wie Bestellpositionen gehören in dieser Beta noch zum jeweiligen Datensatz. Die App lädt den gesamten Bestand beim Öffnen und prüft beim Schreiben den gesamten Stand. Unveränderte Zeilen am selben Platz bleiben erhalten. Die Größenbegrenzung für den unverschlüsselten Datenbestand beträgt 24 MiB. Bei einer Änderung auf einem zweiten Gerät den aktuellen Stand neu öffnen.

## Entwicklung

Im Ordner ui mit Node 24 erst npm ci und dann npm run build ausführen. Die Python-Abhängigkeiten stehen in requirements.txt. Die App wird ausschließlich über Ingress bereitgestellt. Für lokale Tests FF_LOCAL=1 mit FF_DIR auf ein leeres Testverzeichnis setzen und uvicorn main:app --host 127.0.0.1 --no-proxy-headers aufrufen.

python tests/storage_test.py prüft das Speichern. python tests/browser.py benötigt zusätzlich Playwright, Chromium und den V2.7.2-Server im Nachbarordner finanz_fuhrpark. CHROMIUM und V2_DIR können abweichende Pfade angeben. Der Test erzeugt alle Daten in einem temporären Verzeichnis.
