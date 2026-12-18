# Installation – V2.0.1 (fiktive Testdaten)

1. In Home Assistant: Einstellungen → Apps (früher Add-ons) → App-Store → Drei-Punkte-Menü → Repositorys. `https://github.com/Hannes925/Finanz-und-Fuhrpark-HA` hinzufügen.
2. Die App „Finanz und Fuhrpark“ auswählen und installieren. Home Assistant baut das Image lokal; dazu muss der Rechner die Containerregistry und Paketserver erreichen können.
3. Starten und „Weboberfläche öffnen“. Optional in Seitenleiste anzeigen.
4. Beim ersten Start ein **eigenes** Testpasswort mit mindestens 8 Zeichen festlegen und auf „Testdaten erstellen“ drücken. Auf weiteren Geräten dasselbe App-Passwort verwenden; es wird kein zweiter Datenbestand erstellt.

Bei neuen Versionen prüft der App-Store auf Updates. Vor dem Update eine verschlüsselte Sicherung erstellen. Nicht deinstallieren, bevor eine Datensicherung erstellt wurde.

## Testdaten nach einem Update neu laden

Ein Update löscht oder ändert keine gespeicherten Buchungen oder Fahrzeuge. Bei einem noch als Demo markierten Datenbestand kannst du unter Einstellungen → Backup & Export → Datenbestand verwalten auf „Neue fiktive Testdaten laden“ drücken. Vorher sichern: Diese Funktion ersetzt nach deiner Bestätigung den gesamten Testdatenbestand inklusive manueller Änderungen. Nach Import echter Buchungen oder Löschung der Testdaten ist die Schaltfläche nicht verfügbar.

## Datensicherheit

- Die zentrale SQLite-Datei liegt im privaten App-Datenordner `/data/finanz.sqlite3`. Darin liegt ein verschlüsselter gemeinsamer Datenbestand, nicht einzelne Klartextbuchungen. Schlüssel und Passwort werden nicht auf die Festplatte geschrieben. SQLite schreibt revisionsgeprüft, ein veralteter Browserstand kann neuere Daten nicht überschreiben.
- Zugriff ausschließlich über Ingress; kein veröffentlichter HTTP-Port. Home-Assistant-Administratoren können die App im Menü sehen und benötigen zusätzlich das App-Passwort. Für echte Daten Home Assistant über HTTPS verwenden. Über HTTP gelangen Schlüssel, Passwort und entschlüsselte Buchungen unverschlüsselt zwischen Browser und Home Assistant. Deshalb V2 zunächst nur mit Testdaten im vertrauenswürdigen Netz betreiben.
- V16-/V17-verschlüsselte JSON-Sicherungen lassen sich beim ersten Start oder nach dem Entsperren über Einstellungen → Backup & Export wiederherstellen. Bestehende Daten werden dabei ersetzt; zuvor sichern. Erstelle zusätzlich Home-Assistant-Backups inklusive App-Daten. Die App hat noch keine eigene zeitgesteuerte Backup-Funktion.
- Beim gleichzeitigen Speichern schützt ein Konfliktdialog vor Überschreiben; Änderungen des unterlegenen Geräts können in einer separaten Sicherung exportiert werden. Weitere Bearbeitung erst nach Neuladen. Automatische Sperre nach fünf Minuten im normalen Betrieb.
- Testdaten entfernen: erst Sicherung anlegen, dann Einstellungen → Backup & Export → Alle Buchungen und Fuhrparkdaten entfernen. Konten/Kategorien bleiben bestehen. Diese Funktion löscht auch echte Daten, falls solche importiert wurden. Mit Testdaten starten; keine echten Daten bis der Home-Assistant-Test erfolgreich war.
- Updates: Nach neuen Versionen im App-Store suchen und aktualisieren. Vorher sichern. Bei einem Wechsel von einer lokal installierten App zur Repository-App ist eine Migration per verschlüsselter Sicherung erforderlich.

## Tests

Fixture: 4 fiktive Konten, 772 Buchungszeilen, 92 Umbuchungspaare, 3 fiktive Fahrzeuge, 48 Tankvorgänge, 15 Wartungen/Reparaturen, 24 Ersatzteile, 27 Einkäufe, 6 Wartungspläne, 9 weitere Kosten. Alle Angaben erfunden.

Automatisierte Domänen- und HTTP/SQLite-Tests bestanden. Der echte Docker-Build auf ARM64 und die Anzeige im Home-Assistant-Ingress müssen noch am Raspberry Pi getestet werden. Insbesondere CSV/XLSX-Import und -Export sowie Touch-Bedienung prüfen.
