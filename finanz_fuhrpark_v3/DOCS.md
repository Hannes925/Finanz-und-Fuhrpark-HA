# Finanz und Fuhrpark 3.1.15

Eigenständige App für Home Assistant OS. Der bisherige V3-Eintrag erhält die Version 3.1.15. Der Eintrag für V2 bleibt separat. Der Server öffnet ausschließlich seine neue Datenbank unter `/data/fuhrpark31.sqlite`. Es gibt keinen alten Editor, keine eingebetteten Seiten und keinen automatischen Datenimport.

**Vor dem Update die V3.0-Sicherung herunterladen.** V2- und V3.0-Sicherungen lassen sich nicht in 3.1 wiederherstellen. Eine bestehende V3.0-Datenbank bleibt im App-Verzeichnis liegen und wird von 3.1 nicht geöffnet. Wer den alten Stand weiter nutzen will, lässt das Update vorerst aus. Eine Deinstallation kann die lokalen Daten löschen.

## Einstieg

1. Im App-Store das Repository https://github.com/Hannes925/Finanz-und-Fuhrpark-HA aktualisieren. **Finanz und Fuhrpark V3.1** installieren oder den V3-Eintrag aktualisieren. Beim lokalen Installationspaket den entpackten App-Ordner in die Freigabe local_apps legen und im Store nach Aktualisierungen suchen. Lokale Installationen beziehen keine Updates aus dem GitHub-Repository.
2. App starten. Die Einrichtung bietet erfundene Testdaten, ein leeres Girokonto oder die Wiederherstellung einer verschlüsselten 3.1-Sicherung. Standard ist ein leeres Girokonto. Die Testdaten werden nur auf Wunsch eingerichtet. Für den späteren Wechsel zu eigenen Daten steht in den Finanzeinstellungen „Mit leerem Bestand starten“ bereit.
3. App-Passwort und vierstellige Finanz-PIN festlegen. Beide sicher verwahren. Ohne PIN ist der Zugriff auf die Finanzen nur über eine vorhandene 3.1-Sicherung mit eigenem Sicherungspasswort in einer frischen Installation möglich.
4. Zum Sichern unter Finanzen → Einstellungen → Sicherung und Sicherheit ein separates Passwort wählen und die heruntergeladene JSON-Datei geschützt verwahren. Die Datei enthält beide Bereiche.

## Von Testdaten zum leeren Bestand

Unter **Finanzen → Einstellungen → Mit leerem Bestand starten** die Anzahl der Einträge prüfen. Der Wechsel entfernt **alle** Daten beider Bereiche aus dem aktiven Bestand, auch eigene Einträge. Bei gemischten Daten vorher prüfen, welche Angaben noch benötigt werden. Erst nach Eingabe des App-Passworts und des Wortes **LEER** sowie Bestätigung von **Sichern und leeren** wird die Änderung wirksam. Alle Sitzungen enden. Mit demselben App-Passwort und derselben PIN erneut anmelden. Im Fuhrpark das erste Fahrzeug, unter Finanzen das erste Konto anlegen.

Die App speichert automatisch eine verschlüsselte Wechsel-Sicherung in ihrer lokalen Datenbank. Das Sicherungspasswort ist das zum Zeitpunkt des Wechsels gültige App-Passwort. Nach der Anmeldung im selben Menü über **Wechsel-Sicherung herunterladen** eine externe Kopie sichern. Die reguläre JSON-Sicherung enthält nur den aktiven Bestand. Bei einer Deinstallation kann die lokale Wechsel-Sicherung verloren gehen. Ein weiterer Wechsel überschreibt sie nur nach zusätzlicher Zustimmung.

Unter **Finanzen → Einstellungen → Sicherung und Sicherheit → Sicherung wiederherstellen** lässt sich die heruntergeladene Datei einlesen. Das ersetzt den aktuellen Bestand. Vorher neue Daten separat sichern.

## Navigation und Einstellungen

Der Zurück-Pfeil in der Kopfzeile und die Browser-Zurück-Funktion schließen zunächst das offene Formular. Geänderte Einträge lassen sich nach Rückfrage verwerfen. Aus dem Konto geht es zur Kontenliste und von dort zur Finanzübersicht. Beim Wechsel in die Werkstatt sperrt sich der Finanzbereich. Auf der obersten Ebene fragt die App vor dem Verlassen nach. Wenn das Mobilgerät die Zurück-Taste direkt an die Host-App leitet, den Pfeil in der Kopfzeile verwenden.

Unter **Finanzen → Einstellungen** stehen Kategorien, Unterkategorien, Sicherungen und Sicherheitsoptionen. Vor der Wiederherstellung eine Sicherung des aktuellen Standes herunterladen. Die Wiederherstellung einer 3.1-Datei ersetzt nach Bestätigung beide Datenbereiche und meldet alle Geräte ab. Das aktuelle App-Passwort und die PIN bleiben gültig.

## Einkaufsliste und Preisvorschlag

Bei jedem Ersatzteil erscheint der niedrigste positive Stückpreis aus den gespeicherten Bestellpositionen mit Lieferant und Datum. Bei gleichem Preis hat der jüngere Einkauf Vorrang. Beim direkten Einkauf werden diese Angaben vorgeschlagen. Die Preise stammen aus der eigenen Historie. Rabatte auf die gesamte Bestellung und Versand sind im Stückpreisvergleich nicht enthalten.

Die Einkaufsliste schlägt zunächst den günstigsten bekannten Lieferanten für jedes Teil vor. Über **Lieferant** lässt sich auch ein teurerer Anbieter aus den vorhandenen Bestellungen auswählen. Der angezeigte Stückpreis ist der niedrigste bisherige Preis beim jeweiligen Lieferanten. Fehlt ein Preis, bitte den Stückpreis eingeben. Die Auswahl **Automatisch** stellt den günstigsten Vorschlag wieder her.

Beim Wechsel wird das Teil sofort der neuen Gruppe zugeordnet. Leere Gruppen und ihre Versandkosten entfallen. Auswahl und eingegebene Stückpreise bleiben während der aktuellen Sitzung bis zum Erreichen des Mindestbestands erhalten. Beim Sperren der gesamten App werden sie zurückgesetzt.

Beträge in **Versandkosten** werden einmal pro Gruppe addiert. **Versandkosten speichern** hinterlegt den Wert für spätere Einkäufe. Ungespeicherte Eingaben gelten für die aktuelle Ansicht und den daraus erstellten Entwurf. Die Versandkosten ändern die Lieferantenzuordnung nicht. Teile ohne positiven Einkaufspreis stehen separat und sind in der Summe nicht enthalten.

**Bestellung vorbereiten** öffnet die Positionen zum Prüfen. Erst **Speichern** bucht den Wareneingang. Die gespeicherten Versandkosten sind in der verschlüsselten Sicherung enthalten. Ältere 3.1-Sicherungen lassen sich weiterhin einlesen.

## Lieferanten

Beim Anlegen und Bearbeiten einer Bestellung den Lieferanten auswählen oder **+ Neuer Lieferant** verwenden. Der Name wird beim Speichern der Bestellung übernommen. Die Auswahl entsteht aus allen vorhandenen Bestellungen einschließlich importierter Einkäufe. Wenn die letzte Bestellung eines Lieferanten entfernt wird, verschwindet er auch aus der Auswahl. Abweichende Großschreibung und zusätzliche Leerzeichen erzeugen keinen zweiten Eintrag. Der Hersteller wird unabhängig davon für jede Position erfasst.

Über **Ersatzteile → Ersatzteil öffnen → Einkauf erfassen** entsteht eine Bestellung mit dem Artikel als erster Position. Sind mehrere Alternativen vorhanden, die passende wählen. Weitere Positionen können ergänzt werden. Beim Speichern wird der Lagerbestand aktualisiert. Über **Bestellung öffnen** lässt sich der gesamte zugehörige Einkauf bearbeiten. Eine Änderung am Lieferanten gilt für alle Positionen dieser Bestellung. Die Listen für Bestellungen und Ersatzteile lassen sich nach Lieferant filtern.

## Ersatzteile und Bestellungen

Ein Ersatzteil antippen, um Alternativen und bisherige Einkäufe zu sehen. Für jede Alternative einen Hersteller wählen oder über „+ Neuer Hersteller“ anlegen und die Zubehörnummer als Freitext eingeben. Die Auswahl entsteht aus den gespeicherten Alternativen und Bestellpositionen. Alte Sammeltexte bleiben als „Bisherige Angaben“ erhalten.

Eine Bestellung antippen, um die Positionen zu öffnen. Bei einem Lagerartikel lässt sich eine gespeicherte Alternative übernehmen. Die Angaben pro Bestellung bleiben unabhängig von späteren Änderungen am Artikel. Die Ersatzteilvorlage enthält die zusätzliche Spalte Hersteller.

## Kategorien verwalten und importieren

Unter **Finanzen → Einstellungen → Kategorien** auf den Namen einer Hauptkategorie tippen. Die Tabelle zeigt die Anzahl aktiver und aller Unterkategorien. Über das Drei-Punkte-Menü die ganze Gruppe freigeben oder sperren. Über **Kategorie hinzufügen** eine neue Gruppe anlegen.

Im Formular den Namen der Hauptkategorie und die zugehörigen Unterkategorien gemeinsam bearbeiten. Bei mehr als acht Zeilen blättern. Häkchen entfernen, um Einträge für neue Buchungen zu sperren. Unterkategorien mit Buchungen sind vor Löschung geschützt. Umbenennen wirkt auch auf die Anzeige früherer Buchungen. **Speichern** übernimmt alle Seiten zusammen. **Abbrechen** verwirft den Entwurf. Alte Einträge ohne Unterkategorie bleiben separat zugänglich.

Über **Importieren** eine Excel- oder CSV-Vorlage herunterladen oder eine bestehende Datei mit den beiden Überschriften **Hauptkategorie** und **Unterkategorie** auswählen. Das aktive Tabellenblatt verwenden und beide Werte pro Unterkategorie angeben. Weitere Spalten werden ignoriert. In der Vorschau sind neue und gesperrte Unterkategorien vorausgewählt. Unerwünschte Einträge abwählen, dann übernehmen und bestätigen. Bereits aktive Unterkategorien bleiben unverändert. Unvollständige Zeilen und mehrdeutige Zuordnungen werden mit Zeilennummer angezeigt und übersprungen. Dieser Import erzeugt keine Buchungen und löscht keine vorhandenen Kategorien.

## Excel-Buchungen und Kategorien

Vor jeder Korrektur über **Finanzen → Einstellungen → Sicherung und Sicherheit** eine Sicherung herunterladen. Im betroffenen Konto **Neue Buchungen importieren → Bestehende Buchungen korrigieren** wählen. Die ursprüngliche Datei mit korrekten Spalten auswählen. Dieser Modus aktualisiert nur Kategorie und Verwendungszweck passender Buchungen. Der Abgleich verwendet die Bank-ID und prüft Datum, Betrag und Buchungstext. Fehlt die ID, müssen Datum, Betrag und Text einen eindeutigen Treffer ergeben. Mehrdeutige oder fehlende Treffer sowie bestehende Umbuchungen werden übersprungen. Die Vorschau nennt die Anzahl. Es entstehen keine neuen Ausgangsbuchungen. Bei Sparen können Gegenbuchungen entstehen. Unbenutzte alte Kategorien bleiben erhalten.

Die Spalten dürfen in beliebiger Reihenfolge stehen. Im ersten Tabellenblatt in Zeile 1 die Überschriften ID, Datum, Buchungstext, Betrag, Hauptkategorie, Unterkategorie und Verwendungszweck verwenden. Die ID ist optional. Verwendungszwecke mit führenden Nullen in Excel als Text speichern. Bei CSV mit Trennzeichen im Text das Feld in doppelte Anführungszeichen setzen. Der Text der Zelle einschließlich Leerzeichen und Zeilenumbrüchen bleibt erhalten. Ohne Bank-ID kann ein erneuter normaler Import Duplikate anlegen.

Im Konto unter **Neue Buchungen importieren → Offene Kategorien** ist **Später zuordnen** voreingestellt. Beim ersten Import und bei Folgeimporten werden bekannte freigegebene Kategorien übernommen. Die Spalten Hauptkategorie und Unterkategorie dürfen fehlen. Buchungen ohne eindeutigen Treffer werden ohne Kategorie gespeichert und zählen ab dem Kontostart wie bisher zum Saldo. Bereits vorhandene Bank-IDs im Zielkonto werden übersprungen. Der Korrekturmodus prüft Zuordnungen weiterhin vor dem Speichern.

**Konten → Konto öffnen → Nicht zugeordnet** zeigt offene Buchungen des Kontos ohne Umbuchungen. Suche nach Text, Verwendungszweck oder ursprünglichen Kategorieangaben. Diese bleiben als Hinweis getrennt vom Verwendungszweck. Tippe auf die Buchung und wähle Haupt- und Unterkategorie oder markiere mehrere Buchungen. **Alle Treffer markieren** erfasst die gesamte gefilterte Liste, auch weitere Seiten. Änderungen der Filter löschen die Auswahl. Nach dem Speichern verschwinden die zugeordneten Buchungen aus dieser Ansicht. Bereits zugeordnete, nachträglich gesperrte Kategorien findest du weiterhin unter **Alle Buchungen → Filter → Nur ungeklärte Buchungen**.

Mit **Vor dem Import prüfen** kannst du neue oder gesperrte Unterkategorien auf einmal freigeben. Offene Zeilen ordnest du vor der Bestätigung einzeln zu. Die Vorschau verändert keine Buchungen. Beim Abbrechen oder Ablaufen der Sitzung gehen noch offene Entwürfe verloren.

## Sparen

Das Sparkonto zuerst unter **Konten** anlegen. Im Ausgangskonto unter **Kontoeinstellungen → Sparkonto für Sparen / Sparen** das Ziel wählen. Ohne feste Auswahl erkennt die App genau ein Konto mit „Sparkonto“ im Namen. Bei mehreren Konten die Zuordnung für jedes Ausgangskonto festlegen. Wenn beide Kategorien „Sparen“ heißen, erzeugt die App beim Import, Korrigieren und Zuordnen eine Umbuchung mit umgekehrtem Vorzeichen auf dem Sparkonto. Der Verwendungszweck bleibt auf beiden Seiten erhalten. Umbuchungen sind von Einnahmen und Ausgaben ausgenommen.

Bereits separat importierte Sparkontobewegungen vorab prüfen. Abweichende Texte und Buchungstage können die Erkennung einer schon gebuchten Gegenbewegung verhindern. Gegenbuchungen nicht zusätzlich manuell eintragen.

## Fahrzeuge

Unter **Fuhrpark → Übersicht** ein Fahrzeug anlegen oder die gewünschte Karte auswählen und auf **Bearbeiten** tippen. Unter **Technische Daten** stehen Fahrgestellnummer, Motorcode, Getriebecode, Lacknummer und PR-Nummern. Die PR-Liste kann mehrere Zeilen enthalten. Alle fünf Angaben sind optional. Über **Alle Fahrzeuge** lassen sich die Karten gemeinsam anzeigen.

## Bestellimport und Tankungen

Unter Fuhrpark → Bestellungen → Import und Vorlagen gibt es CSV und Excel. Pro Position eine Zeile eintragen, auch bei einer Sammelbestellung. Lieferant, Bestellnummer und Datum müssen in jeder Zeile derselben Bestellung übereinstimmen. Menge und Einzelpreis sind Pflicht. Versand und Rabatt als positive Gesamtbeträge einmal pro Bestellung angeben. Identisch wiederholte Werte zählen nur einmal.

- Für Lagerartikel die OEM-Nummer oder die Kombination aus Hersteller und Artikelnummer angeben. Die Prüfung berücksichtigt auch alternative OEM-Nummern. Fehlen die Angaben, nennt die Vorschau die betroffene Zeile. Der Lieferant dient nur zur Zuordnung der Bestellung. Für neue Artikel eine Bezeichnung eintragen. Der Mindestbestand beginnt bei 0.
- Fahrzeugname genau wie im Fuhrpark eintragen oder für Lagerware leer lassen. Bisherige Fahrzeugzuordnungen bleiben bestehen. Für Mitbestellungen „Für wen“ ausfüllen und Fahrzeug leer lassen. Diese Positionen bleiben ausschließlich in der Bestellung.
- Die Vorschau speichert noch nichts. Erst bestätigen, wenn die angezeigten Mengen plausibel sind. Lagerbestände erhöhen sich sofort um die importierten Mengen. Das gilt auch für historische Bestellungen. Vorhandene Bestellungen desselben Lieferanten mit gleicher Bestellnummer werden komplett übersprungen. Fehler führen zum Abbruch der gesamten Datei.
- Neue Tankungen benötigen einen positiven Kilometerstand in ganzen Kilometern. Ein gleicher oder niedrigerer Stand kann bei historischen Tankungen nach Bestätigung gespeichert werden.

## Bedienung

- Die Werkstatt öffnet sich ohne Finanzdaten. Finanzen benötigt die PIN. Vor der Weitergabe des Gerätes **Finanzen sperren** oder **Sperren** wählen. Nur über HTTPS und Home Assistant Ingress verwenden.
- Unter **Finanzen → Konten** ein Konto öffnen. **Neue Buchungen importieren** öffnet die Vorlagen und den Import für dieses Konto. **Alle Buchungen** in der Kontenliste ermöglicht die kontoübergreifende Suche.
- In den **Kontoeinstellungen** das Startdatum und den Anfangssaldo festlegen oder mit einem bekannten Tagesendsaldo berechnen. Alle Buchungen ab Startdatum bis einschließlich Stichtag müssen vollständig sein. Der Import verändert diese Felder nicht. Neues leeres Girokonto ab 01.01.2017 mit 0 Euro.
- CSV- und Excel-Vorlagen gibt es in Buchungen, Tanken und Ersatzteile. Negative Beträge sind Ausgaben. Bank-IDs ermöglichen die Erkennung von Wiederholungen. Ohne Bank-ID werden Buchungen bei erneutem Import doppelt angelegt. Mehrfachzuordnung gilt für alle gefilterten Treffer außer Umbuchungen.
- Im Abgleich werden Zahlungen mit passendem Betrag und Datum vorgeschlagen. Automatische Sammelzuordnung erst nach Bestätigung. Versicherungen manuell dem Kennzeichen zuordnen. Beiträge werden unter Finanzen gleichmäßig zwischen den aktuell aktivierten Fahrzeugen geteilt. Die Werkstattstatistik enthält keine Versicherungen.
- Bestellungen buchen Katalogteile direkt ins Lager. Freie Positionen für andere Personen bleiben in der Bestellung. Eine Wartung verbraucht Teile und ergänzt die Fahrzeugzuordnung. Unter Mindestbestand erscheint ein Einkaufsbedarf mit dem günstigsten erfassten Stückpreis.
- OEM-Alternativen und importierte Stücklisten werden als Text verwaltet. Schraubensätze können mit Einzelschrauben verknüpft werden. Es gibt keine automatische Auflösung von Satzmengen. Für jede Bestellung ist eine zugehörige Zahlung vorgesehen. Teilzahlungen und Retouren werden nicht gesondert geführt. Umbuchungen können als Paar gelöscht und neu erfasst werden.

## Technik

Vue, TypeScript, FastAPI und SQLite. Jede Änderung läuft in einer Transaktion mit Versionsprüfung je Datensatz. Verschlüsselte Inhalte und getrennte Schlüssel für Werkstatt und Finanzen. Technische Kennungen, Beziehungen und Satzarten sind in SQLite sichtbar. Eine vierstellige PIN bietet begrenzten Schutz bei Offline-Zugriff. Nach sechs Fehlversuchen greift eine zeitliche Begrenzung auf dem Server. Sitzung nach fünf Minuten ohne API-Zugriff neu öffnen. Der Browser erhält nach dem Entsperren die Listen des Finanzbereichs. Beim Sperren werden sie aus dem Anwendungszustand entfernt. Vollständiges Lesen bleibt beim Laden von Listen und für die explizite Sicherung erforderlich.

## Entwicklung

Im Ordner ui mit Node 24 `npm ci` und `npm run build` ausführen. Das Ergebnis liegt in public. Vorab gebaute Dateien ersparen dem Raspberry Pi den Node-Build. Für die Python-Umgebung requirements.txt installieren. Für die Tests zusätzlich httpx und Playwright mit Chromium bereitstellen. Aus diesem Ordner `python tests/api.py` und `python tests/mobile.py` ausführen. Die Variable CHROMIUM legt den Pfad zur Chromium-Datei fest. Die Tests verwenden temporäre Datenbanken. Für lokale Entwicklung FF_LOCAL=1 mit FF_DIR in einem leeren Testordner und uvicorn nur an 127.0.0.1 binden.
