# Installation – V2.7.0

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


## Neu in V2.3.0

- Fuhrpark → Bestellungen → + Bestellung: Kopf mit Händler, Datum, Nummer, Rechnung, Versand und Rabatt speichern. Anschließend Positionen hinzufügen. Bestellung auswählen, um Positionen, Mengen und Status zu bearbeiten.
- Verwendung: eigenes Fahrzeug, eigenes Lager ohne Fahrzeug oder Fremdteil. Für Fremdteile nur Bezeichnung und optional Empfänger eingeben; sie bleiben in der Bestellung. Erhaltene und retournierte Menge sind kumulierte Mengen. Nur die netto erhaltene eigene Menge wirkt auf das Lager. Bereits verbrauchte Lagerteile können nicht versehentlich zurückgebucht werden.
- Unter Gutschriften & Auslagen können Händlergutschriften und Rückzahlungen von Freunden erfasst werden. Offener Betrag ist eine Schätzung auf Basis der anteiligen Versand-/Rabattkosten und der erfassten Erstattungen. Rückzahlung zu einer positiven Bankbuchung verknüpfen. Lieferanten-Gutschriften sind separate Zahlungsvorgänge; der ursprüngliche Bestellbetrag bleibt erhalten.
- Buchungsabgleich: Einstellungen über Datumstoleranz. Manuell oder gesammelt bestätigen; Automatik nur nach ausdrücklicher Auswahl. Punkte sind eine Heuristik, keine KI-Wahrscheinlichkeit. Automatik verlangt exakten Betrag, gegenseitig eindeutigen Treffer innerhalb der Toleranz, mindestens 98 Punkte und passende Referenz oder mindestens zwei bestätigte gleiche Textregeln. Mehrdeutigkeit niemals automatisch auflösen. Teilzahlungen im manuellen Zuordnungsdialog auswählen; Summe muss exakt passen. Die Buchungsdaten bleiben unverändert.
- Altdaten: bisherige Teilekäufe werden als historische Bestellungen angezeigt. Falls Händler/Bestellnummer/Datum übereinstimmen und keine Einzelverknüpfung besteht, werden sie zusammengefasst; keine neue Lagerbuchung. Historische Käufe im bisherigen Teileverlauf bearbeiten. Preise, Mengen und bestehende Zahlungssummen bleiben erhalten. Keine Umdeutung bereits verknüpfter Einzelkäufe.
- Neue Bestellungen im separaten Menü. Bestellpositionen können auch über den Einkauf aus dem OEM-Stamm begonnen werden. Storno nur, wenn keine netto erhaltenen Positionen verbleiben. Bestellkosten werden nicht automatisch gleichzeitig als Fahrzeug-Reparaturkosten gezählt.


## V2.4 – Kategorien beim Abgleich

Unter Finanzen → Buchungen die Abbuchung als Versicherung → Auto kategorisieren. Über Fuhrpark zuordnen einen vorhandenen Beitrag wählen oder den Beitrag mit optionalem Steueranteil für ein Kennzeichen übernehmen. Bei identischem Betrag am selben Kennzeichen im Zeitfenster wird vor der Neuanlage geprüft. Außerhalb des Zeitfensters vorhandene Zahlungen selbst auswählen. Bei separaten historischen Fahrzeugkosten auf Doppelzählung achten.

Für Auto → Tanken oder Auto → Kraftstoff zuerst die Tankung mit Datum, Litern und Preis im Fuhrpark erfassen. Der Abgleich prüft den centgenauen Betrag und die eingestellte Datumstoleranz. Andere Datumsabstände sind manuell möglich. Fahrzeuge mit deaktivierten Kraftstoffkosten werden übersprungen.

Bei unpassenden Kategorien zuerst die Kategorie bearbeiten. Manuell bestätigte Zuordnungen ergänzen bei leeren Kategorien den passenden vorhandenen Standardwert. Beim Lösen bleibt die Kategorie bestehen. Die optionale Automatik ändert keine Kategorien. Das Update spielt keine Testdaten ein.


## V2.5 – Viele Buchungen bearbeiten

Unter Finanzen → Buchungen bei Bedarf „Alle Jahre“ wählen. Für die Volltextsuche „Suche“, für den reinen Empfängernamen „Buchungstext“ verwenden. Ausgaben mit negativem Vorzeichen angeben. Text, Betrags- und Datumsfelder mit „Filter anwenden“ bestätigen. Spaltenköpfe sortieren. „Alle … ohne Umbuchungen auswählen“ schließt alle gefilterten Zeilen auch außerhalb der sichtbaren 150 ein. Die Auswahl wird beim Eingrenzen reduziert.

„Kategorie ändern“ zeigt die Zahl der betroffenen Buchungen. Auf Wunsch bei aktiven Importvorschlägen Regeln für exakt gleiche Buchungstexte ohne Kategorie anwenden. „Fuhrpark abgleichen“ bestätigt nur gegenseitig eindeutige Treffer, prüft auch Treffer außerhalb der Auswahl und berücksichtigt die globale Datumstoleranz. Bei aktivierter Automatik läuft unabhängig davon die bisherige automatische Zuordnung beim Speichern. Letzten manuellen Sammelabgleich und letzte Sammelkategorieänderung jeweils innerhalb der offenen Sitzung rückgängig machen. Vor großen Änderungen sichern.

## Fahrzeugzuordnung und Stücklisten

Fuhrpark → Ersatzteile → Importvorlage CSV. Die Spalte Fahrzeuge erlaubt Fahrzeugnamen oder IDs, mit Semikolon getrennt. Bei CSV das Feld mit mehreren Namen in doppelte Anführungszeichen setzen. Alternativ „Alle Fahrzeuge“, „Ohne Zuordnung“ oder leer. Fehlt die Spalte, gilt das aktuell gewählte Fahrzeug. Die Vorschau verlangt für unbekannte Namen eine Entscheidung. Bestehende OEM-Stämme behalten Bestand und vorhandene Zuordnungen. Neue Einträge in der Vorlage verwenden Stückmengen und Einzelpreise in Euro.

Schrauben und Satz als eigene Artikel in Kategorie Schrauben anlegen. Im Satz die Spalte Stückliste etwa mit „S01:4;S02:2“ füllen. S01 und S02 müssen eindeutige Teilenummern einzelner Schrauben sein. Alternativ OEM-Details → Artikel als Schraubensatz definieren. Keine verschachtelten Sätze. Zuordnung und Bestand eines Satzes bleiben von losen Einzelschrauben getrennt.

Für den kompletten Verbrauch den Satz in der Wartung auswählen. Bei Einzelverbrauch in OEM-Details zuerst einen Satz öffnen. Der Vorgang zerlegt einen vollständigen Satz dauerhaft in eigene Bestandsvarianten. Beim Service die passende Satzvariante auswählen. Bewertung nach Einzelpreisen, bei fehlendem Preis gleichmäßig je Stück, Rundungsreste centgenau. Pro Schraubenstamm kann je Wartung eine Variante gewählt werden.

## Neue Testfälle

In der neuen Demo unter Bestellungen TEST-MI-2026-001 und TEST-AD-2026-002 auswählen. Die Beispielpreise sind erfunden. Motointegrator ist vollständig zugeordnet, AUTODOC enthält zwei separate Abbuchungen, eine Retoure und eine ausstehende Lieferung. Der Honda Jazz ist das Elternfahrzeug. Fremdteile bleiben ausschließlich in den Bestellungen. Die Demo wird beim Update nicht automatisch geladen.


## V2.6 – Importvorlagen

Unter Einstellungen → Import gibt es pro Liste eine Excel- und CSV-Vorlage mit Kopfzeile. Die erste Datenzeile ist Zeile 2. Datumsformat TT.MM.JJJJ. CSV mit Semikolon als Trennzeichen und UTF-8 verwenden.

- Buchungen pro Konto importieren. Ausgaben negativ eintragen. ID ist optional. Alte Saldenfelder werden ignoriert. Auch der erste Import lässt Anfangssaldo und Startdatum unverändert.
- Unter Finanzen → Konten → Bearbeiten kannst du das Startdatum und den Anfangssaldo direkt ändern. Das Startdatum sollte bei einem vollständigen Import spätestens der erste Buchungstag sein.
- Unter Konten → Anfangssaldo berechnen trägst du den Endsaldo laut Bank an einem Stichtag ein. Die App zieht alle Beträge dieses Kontos vom Startdatum bis einschließlich Stichtag ab. Prüfe, ob die Buchungen vollständig und frei von Duplikaten sind. Erst Speichern und Bestätigen übernimmt die Werte.
- Tankungen pro Fahrzeug unter Fuhrpark → Tanken importieren. Datum, Kilometerstand, Liter und Literpreis sind Pflichtfelder. Strecke und Wartung sind optional. Für Vollbetankungen „Ja“, für Teilbetankungen „Nein“ auswählen. Auch 1/0 und Wahr/Falsch werden erkannt. Für fehlende Werte und alte Listen ohne Spalte gilt das Kontrollkästchen im Dialog, standardmäßig Teilbetankung. Ungültige Werte werden mit Zeilennummer gemeldet und übersprungen. Verbrauch wird zwischen zwei Vollbetankungen inklusive dazwischen getankter Mengen berechnet.
- Ersatzteile unter Fuhrpark → Ersatzteile importieren. Dieselbe Vorlage gilt für Schrauben und Sätze. Mehrere Fahrzeuge oder Stücklisten mit Semikolon innerhalb eines CSV-Felds in doppelte Anführungszeichen setzen.

Bestehende Tankungen werden beim Update nicht geändert. Ein erneuter Import überschreibt keine erkannten Duplikate. Zum Korrigieren einzelner Vollbetankungen den vorhandenen Eintrag bearbeiten.


## V2.7 – Werkstattansicht

1. Wie bisher mit dem App-Passwort anmelden. Die App startet unter Fuhrpark → Fahrzeuge.
2. Unter Einstellungen → Finanz-PIN → PIN einrichten zweimal vier Ziffern eingeben und speichern. Der Sichtschutz ist zunächst ausgeschaltet und wird erst durch das Einrichten aktiv. Er gilt für den gemeinsamen Datenbestand.
3. Zum Öffnen von Finanzen, Buchungsabgleich oder Einstellungen die PIN eingeben. Bei vergessenem Code kann das App-Passwort die Ansicht freigeben. Anschließend unter Einstellungen → Finanz-PIN den Code ändern oder deaktivieren.
4. Zum Sperren auf Fuhrpark oder einen normalen Werkstattbereich wie Fahrzeuge wechseln. Wer die App komplett sperren möchte, wählt Sperren. Die bisherige Inaktivitätssperre bleibt erhalten.

Die Freigabe gilt pro geöffnetem Tab. Nach einem Update oder einer PIN-Änderung andere geöffnete Geräte und Tabs neu laden. Fahrzeugkosten, Preise und eigene Werkstattdaten sind weiterhin sichtbar. Unter Kennzeichen bleiben Kontobuchungsauswahl und Zahlungsnotizen geschützt. Die Freigabe einzelner Zahlungsdialoge entsperrt die übrigen Finanzansichten nicht.

Die PIN ist ein Sichtschutz gegen beiläufiges Öffnen innerhalb der angemeldeten App. Finanzdaten bleiben im Browser geladen. Für getrennte Zugriffsrechte oder die Weitergabe an Dritte ist die PIN nicht vorgesehen. Die App speichert einen Prüfwert im verschlüsselten Datenbestand. Ein Demo-Reset behält die PIN. Beim Wiederherstellen bleibt eine bereits eingerichtete PIN erhalten, sonst gilt eine gegebenenfalls in der Sicherung vorhandene PIN.
