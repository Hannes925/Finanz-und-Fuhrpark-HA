# Installation – V2.2.0 (OEM, Kennzeichen und Buchungsabgleich)

1. In Home Assistant: Einstellungen → Apps (früher Add-ons) → App-Store → Drei-Punkte-Menü → Repositorys. `https://github.com/Hannes925/Finanz-und-Fuhrpark-HA` hinzufügen.
2. Die App „Finanz und Fuhrpark“ auswählen und installieren. Home Assistant baut das Image lokal; dazu muss der Rechner die Containerregistry und Paketserver erreichen können.
3. Starten und „Weboberfläche öffnen“. Optional in Seitenleiste anzeigen.
4. Beim ersten Start ein **eigenes** Testpasswort mit mindestens 8 Zeichen festlegen und auf „Testdaten erstellen“ drücken. Auf weiteren Geräten dasselbe App-Passwort verwenden; es wird kein zweiter Datenbestand erstellt.

Bei neuen Versionen prüft der App-Store auf Updates. Vor dem Update eine verschlüsselte Sicherung erstellen. Nicht deinstallieren, bevor eine Datensicherung erstellt wurde.

## Testdaten nach einem Update neu laden

Ein Update ersetzt keinen Datenbestand. Neue Felder werden bei Bedarf ergänzt, ohne bestehende Buchungen, Fahrzeuge, Lagerbestände oder Einkäufe zu löschen. Die alten Daten bleiben beim ersten Öffnen auch in der SQLite-Datei unverändert. Bei einem noch als Demo markierten Datenbestand kannst du unter Einstellungen → Backup & Export → Datenbestand verwalten auf „Neue fiktive Testdaten laden“ drücken. Vorher sichern: Diese Funktion ersetzt nach deiner Bestätigung den gesamten Testdatenbestand inklusive manueller Änderungen. Nach Import echter Buchungen oder Löschung der Testdaten ist die Schaltfläche nicht verfügbar.

## Datensicherheit

- Die zentrale SQLite-Datei liegt im privaten App-Datenordner `/data/finanz.sqlite3`. Darin liegt ein verschlüsselter gemeinsamer Datenbestand, nicht einzelne Klartextbuchungen. Schlüssel und Passwort werden nicht auf die Festplatte geschrieben. SQLite schreibt revisionsgeprüft, ein veralteter Browserstand kann neuere Daten nicht überschreiben.
- Zugriff ausschließlich über Ingress; kein veröffentlichter HTTP-Port. Home-Assistant-Administratoren können die App im Menü sehen und benötigen zusätzlich das App-Passwort. Für echte Daten Home Assistant über HTTPS verwenden. Über HTTP gelangen Schlüssel, Passwort und entschlüsselte Buchungen unverschlüsselt zwischen Browser und Home Assistant. Deshalb V2 zunächst nur mit Testdaten im vertrauenswürdigen Netz betreiben.
- V16-/V17-verschlüsselte JSON-Sicherungen lassen sich beim ersten Start oder nach dem Entsperren über Einstellungen → Backup & Export wiederherstellen. Bestehende Daten werden dabei ersetzt; zuvor sichern. Erstelle zusätzlich Home-Assistant-Backups inklusive App-Daten. Die App hat noch keine eigene zeitgesteuerte Backup-Funktion.
- Beim gleichzeitigen Speichern schützt ein Konfliktdialog vor Überschreiben; Änderungen des unterlegenen Geräts können in einer separaten Sicherung exportiert werden. Weitere Bearbeitung erst nach Neuladen. Automatische Sperre nach fünf Minuten im normalen Betrieb.
- Testdaten entfernen: erst Sicherung anlegen, dann Einstellungen → Backup & Export → Alle Buchungen und Fuhrparkdaten entfernen. Konten/Kategorien bleiben bestehen. Diese Funktion löscht auch echte Daten, falls solche importiert wurden. Mit Testdaten starten; keine echten Daten bis der Home-Assistant-Test erfolgreich war.
- Updates: Nach neuen Versionen im App-Store suchen und aktualisieren. Vorher sichern. Bei einem Wechsel von einer lokal installierten App zur Repository-App ist eine Migration per verschlüsselter Sicherung erforderlich.

## Neuerungen V2.1

- Fahrzeuge bearbeiten: Anschaffungsdatum und Preis; Kostenarten individuell einschalten. Anschaffung zählt einmal im Kaufjahr. Wartung/Reparatur und Materialkosten separat filterbar.
- Pickerl durchgeführt: Prüfdatum, Kilometer, Kosten und nächsten Fälligkeitsmonat manuell angeben. Historie unter Wartung; Löschen stellt die vorherige Fälligkeit wieder her, sofern kein manueller Termin gesetzt wurde.
- Kennzeichen: Fahrzeuge zuordnen, Beiträge manuell oder aus einer Kontobuchung übernehmen. Aufteilung gleichmäßig, nach erfassten Jahreskilometern, Prozenten oder auf ein Fahrzeug; Anteile werden pro Zahlung gespeichert. Motorbezogene Steuer kann als Teilbetrag separat angegeben werden. Historische direkt erfasste Versicherungsbeträge werden nicht automatisch umgebucht. Doppelerfassung vermeiden.
- Buchungsabgleich: Ausgaben mit exakt gleichem Betrag und standardmäßig sieben Tagen Abstand. Vorschläge auch nach späteren Importen; eindeutige Treffer gesammelt bestätigen, mehrdeutige einzeln prüfen. Manuell ist eine Zuordnung außerhalb des Zeitfensters möglich. Ein Vorgang und eine Buchung können nur je einmal verknüpft sein. Änderungen/Löschungen werden im Abgleich als zu prüfende Verknüpfungen angezeigt. Es werden keine neuen Finanzbuchungen erzeugt.
- Wartung: Nur zugeordnete Standard-Serviceteile (Öl-, Luft-, Innenraum-, Diesel-/Kraftstofffilter für Diesel, Ölablassschraube, Motoröl) werden vorgegeben. Zusätzliche Teile suchen, Fahrzeugfilter umschalten, Alternative und Menge wählen. Beim Speichern werden Fahrzeugzuordnungen ergänzt. Lageränderungen werden zuerst vollständig geprüft.
- Ersatzteile: OEM-Hauptnummer, alternative OEM-Nummern, Zubehörhersteller und -artikelnummern, Variantenbestand, Mindestbestand. Bestehende Teile bleiben eigenständige Stämme; alte Freitext-Alternativen und unbekannte Hersteller bleiben erhalten. Keine ungeprüfte Zusammenführung oder Zuordnung alter Einkäufe. Pro Wartung kann je OEM-Stamm eine Variante mit Menge erfasst werden.
- OEM-Details: Einkaufschronik mit Händler, Variante, Datum, Menge, Einzelpreis, Bestellung, Rechnung, Versandkosten und Rabatt. Preis für Material wird beim Einbau gespeichert; Versand/Rabatt werden bei der Bankabstimmung des Einkaufs berücksichtigt, aber nicht automatisch auf den Einbaupreis umgelegt.
- Einkaufsliste: Mindestbestand standardmäßig 0, manuelle Vormerkmenge, Nachbestellmenge, geschätzte Kosten und Händlervorschlag aus den letzten bekannten Preisen je Händler/Variante. Keine Livepreise.
- Export: Neue Felder in Zusatzblättern; vollständige verschlüsselte JSON-Sicherung enthält alle Daten.

## Neuerungen V2.2

In allen Dialog-Datumsfeldern direkt TT.MM.JJJJ (oder TTMMJJJJ) schreiben; für Pickerl-Monate MM.JJJJ (oder MMJJJJ). Über Kalender können Jahr, Monat und gegebenenfalls Tag direkt gewählt werden. ISO-Eingabe ist weiterhin möglich. Der Import bleibt unverändert.

Baujahr und Erstzulassung unter Fahrzeug bearbeiten erfassen. Der Kaufpreis ist der Ausgangswert am Anschaffungsdatum. Bei fehlender Erstzulassung gilt rechnerisch 1. Jänner des Baujahrs. Die jährlichen Schätzraten richten sich nach dem damaligen Fahrzeugalter: 18 % unter 3 Jahren, 12 % unter 6, 8 % unter 11, 5 % unter 16, danach 3 %. Taggenauer gleitender Schätzwert (365,2425 Tage pro Jahr), keine Marktwertbewertung. Eigene Rate optional, Mindestrestwert standardmäßig 0 €. Eine manuelle Bewertung mit Datum ersetzt ab diesem Stichtag den Ausgangswert; Wertsteigerungen können zu negativem Wertverlust führen. Bei fehlenden Angaben wird kein Fahrzeugwert geraten.

Unter Kosten & Statistik die Kostenbasis umschalten: Anschaffung einmal im Kaufjahr (bisheriger Standard), Wertverlust im gewählten Zeitraum statt Anschaffung, oder nur laufende Kosten. Der Fahrzeug-Kostenschalter für Anschaffung gilt auch für Wertverlust. Fehlende Bewertung wird sichtbar gemeldet; keine doppelte Erfassung. Pro-km-Wert basiert auf den erfassten Tankkilometern.

## Tests

Fixture: 4 fiktive Konten, 796 Buchungszeilen, 92 Umbuchungspaare, 3 fiktive Fahrzeuge, 48 Tankvorgänge, 15 Wartungen/Reparaturen, 60 OEM-Stämme, 40 alternative OEM-Nummern, 150 Zubehöralternativen, 300 Einkäufe, 10 zusätzliche fiktive Händler, 6 Wartungspläne und 9 weitere Kosten sowie ein Kennzeichenbeitrag. Alle Angaben erfunden. Die Testdatei kann auch separat als verschlüsselte Sicherung heruntergeladen werden, ohne den aktuellen Bestand zu ändern.

Automatisierte Domänen-, Migrations-, Template- und HTTP/SQLite-Tests bestanden. Der echte Docker-Build auf ARM64 und die Anzeige im Home-Assistant-Ingress müssen noch am Raspberry Pi getestet werden. Insbesondere CSV/XLSX-Import und -Export sowie Touch-Bedienung prüfen.
