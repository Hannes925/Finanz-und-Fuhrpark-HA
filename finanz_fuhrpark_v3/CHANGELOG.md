# 3.8.0

- Schraubenliste importieren: Eine Excel-Datei mit den Spalten Set, Inhalt, Schraube, Abmessung und OEM-Nummer ergänzt den Inhalt der Schraubensätze. Vorhandene Artikel werden an Hersteller und Nummer erkannt, auch bei abweichender Schreibweise. Fehlende Sets legt die App nach Auswahl an.
- Schrauben und Muttern nach Bezeichnung, Abmessung oder OEM-Nummer suchen. Zu jeder Schraube stehen alle Sets, die sie enthalten. Ein Tippen auf das Set zeigt seinen ganzen Inhalt.
- Der Inhalt eines Sets lässt sich im Ersatzteil bearbeiten.

# 3.7.0

- Fahrzeugübersicht: „Verbaute Filter“ zeigt Öl-, Luft-, Innenraum- und Kraftstofffilter mit Hersteller und Nummer, Einbaudatum und gefahrenen Kilometern. Grundlage sind Wartungen und Bestellungen, die als schon verbaut gespeichert sind.
- Ersatzteile: Suche nach Hersteller und Herstellernummer, Auswahl „Nur Serviceteile“ oder einer Art wie Ölfilter. Leerzeichen und Bindestriche in Nummern spielen keine Rolle.
- Serviceteile erkennt die App an der Bezeichnung. Im Ersatzteil lässt sich die Art ändern.
- Zwei Artikel lassen sich zusammenlegen, samt Bestellungen, Wartungen, Fahrzeugen und Lagerbestand. Einzelne vorhandene Einkäufe lassen sich mit einem Artikel verknüpfen.
- Austauschbare Teile stehen als Alternativen in einem Artikel. Jede Alternative hat Hersteller, Nummer und einen Hinweis, etwa zur Filterleistung. Bei der Wartung wird gewählt, welche verbaut wurde.
- Nummern mit Schrägstrich aus PDF-Rechnungen werden beim nächsten Import wiedererkannt.

# 3.6.3

- Bestellungen mit gleichem Betrag, aber anderer Nummer schlägt die App zum Prüfen vor: beim Import aus Excel und PDF und unter „Doppelte Bestellungen suchen“. Verglichen wird mit und ohne Versand, auch bei anderem Lieferantennamen. Nichts davon ist vorausgewählt.

# 3.6.2

- Bestellungen aus Excel: Vor dem Übernehmen erscheint jede Bestellung mit Datum, Betrag und Haken. Teile aus Bestellungen, die älter als drei Monate sind, gelten auf Wunsch als schon verbaut und erhöhen den Lagerbestand nicht.
- Eine Bestellung ohne Datum hält die übrigen nicht mehr auf. Sie wird ausgelassen und mit ihrer Nummer genannt.
- Eine Bestellung, die schon als PDF-Rechnung gespeichert ist, wird an ihrer Nummer erkannt, auch wenn der Lieferant in der Datei anders heißt. Teile aus der Rechnung werden wiederverwendet und um den Hersteller ergänzt.
- „Stk“, „Stk.“ und „Stück“ gelten als dieselbe Einheit.

# 3.6.1

- Rechnung und Bestellbestätigung derselben Bestellung werden als gleich erkannt, auch wenn die Nummer anders geschrieben ist (ATD-123-… und MIDEATD123…).
- „Doppelte Bestellungen suchen“ findet bereits doppelt gespeicherte und löscht die ausgewählten samt Lagerzugang. Die Bestellung mit verknüpfter Zahlung bleibt.
- Die Rechnungsnummer wird zusätzlich zur Bestellnummer gespeichert. Bei gleichem Lieferanten und Betrag fragt die App vor dem Speichern nach.

# 3.6.0

- Rechnungen und Bestellbestätigungen als PDF bei den Bestellungen importieren, auch mehrere auf einmal. Autodoc und Motointegrator werden erkannt, bei anderen Lieferanten versucht die App es anhand von Menge, Preis und Summe.
- Lieferant, Bestellung, Preise und neue Teile legt die App nach der Prüfung an. Vorhandene Teile werden verwendet, bereits erfasste Bestellungen ausgelassen.
- Bestellungen lassen sich als „schon verbaut“ kennzeichnen. Dann ändern sie den Lagerbestand nicht.

# 3.5.0

- Folgeimporte setzen beim letzten Import fort: Vorhandene Buchungen werden ohne Rückfrage ausgelassen, nur neue übernommen. Die Reihenfolge in der Datei ist egal. Unklare Fälle erscheinen als Liste mit Haken.
- Excel-Dateien im alten Format (.xls), wie Bank Austria sie exportiert, lassen sich direkt importieren.
- Ist der Verwendungszweck im Export leer, kommen die Angaben aus den Belegdaten, ohne Rahmenzeichen. Empfänger und Zahlungsgrund daraus zählen beim Lernen mit.

# 3.4.1

- Finanzübersicht: Ein Klick oder Doppelklick auf eine Unterkategorie zeigt ihre Buchungen direkt darunter. Bisher standen sie erst am Ende der Liste, und ein Doppelklick schloss sie sofort wieder.

# 3.4.0

- Liste mit Haken statt einfacher Rückfrage: Beim automatischen Zuordnen, beim Import und beim Verbinden mit dem Fuhrpark lässt sich jede Buchung einzeln oder als Gruppe an- und abwählen. Abgewählte bleiben offen und sind beim nächsten Mal nicht vorausgewählt.
- Versicherungszahlungen werden über das Kennzeichen im Verwendungszweck erkannt und nach dem Bankimport oder im Abgleich zum Verknüpfen angeboten, auch vorhandene.
- Nach dem Bankimport bietet die App eindeutige Tankungen gleich zum Verbinden an. Ein Cent Unterschied durch gerundete Liter ist erlaubt.
- Filial- und Terminalnummern bei Kartenzahlungen gelten nicht mehr als Vertragsnummer.

# 3.3.1

- Automatisches Zuordnen funktioniert auch mit Buchungen, die mit einer älteren Version gespeichert wurden. Bisher brach es mit „Daten konnten nicht verarbeitet werden“ ab, auch beim Import.
- Kennzeichen im Verwendungszweck unterscheiden Verträge wie Polizzennummern.
- Bleiben alle Buchungen offen, nennt die App den Grund.
- Unerwartete Fehler stehen mit ihrer Stelle im Protokoll der App, ohne persönliche Daten.

# 3.3.0

- Selbstlernende Zuordnung: Ab drei gleich zugeordneten Buchungen mit ähnlichem Text ordnet die App weitere selbst zu, beim Import und auf Knopfdruck für offene Buchungen. Amazon und PayPal sind ausgenommen.
- Der Verwendungszweck zählt mit: Wiederkehrende Nummern wie Polizzennummern trennen Verträge beim selben Empfänger.
- Nicht erkannte Umbuchungen von Hand zuordnen: vorhandene Gegenbuchung verknüpfen oder anlegen, später wieder lösen.
- Ein Sparkonto bucht nur mit seinem verknüpften Konto um.
- Automatische Zuordnungen sind gekennzeichnet und lassen sich filtern.
- In geöffneten Umbuchungen steht wieder der Betrag statt „NaN“.

# 3.2.1

- Nur der erste Import legt Kategorien an. Folgeimporte verwenden ausschließlich vorhandene, freigegebene Kategorien. Buchungen mit unbekannter Kategorie werden importiert und stehen unter „Nicht zugeordnet“.
- „Gespeicherte Kategorien übernehmen“ und „Nur fehlende Kategorien ergänzen“ legen ebenfalls keine Kategorien mehr an.
- Beim Zuordnen ist die Kategorie aus der Datei vorausgefüllt und lässt sich dort bewusst anlegen.

# 3.2.0

**Import**
- Beträge wie „-1.200“ werden als 1.200 Euro gelesen, nicht mehr als 1,20 Euro. Das gilt auch für Preise und Kilometerstände. Bitte bereits importierte Daten kontrollieren.
- Export der Bank Austria wird erkannt. Kopfzeile wird automatisch gefunden, Dateien ohne Kopfzeile sind möglich.
- Mögliche Dubletten werden auch ohne Bank-ID angezeigt und ausgelassen.
- Getrennte Spalten für Soll und Haben, weitere Datumsformate, UTF-16, Summenzeilen.
- „Sparen“ ohne Sparkonto lässt nur diese Buchung offen und bricht den Import nicht mehr ab.

**Zuordnung**
- Vorschläge aus früheren Buchungen, ähnliche Texte gemeinsam zuordnen, Regeln für künftige Importe.
- Kategorien und Unterkategorien direkt anlegen, Verwendungszweck ergänzen, zurückblättern und rückgängig machen.
- Gesperrte Kategorien bleiben bei alten Buchungen und in der Auswertung erhalten.

**Fuhrpark**
- Kosten pro Kilometer aus den Kilometerständen berechnet.
- Hinweis auf fällige Wartungen beim Tanken. Rückfrage bei unplausiblen Kilometerständen und doppelten Tankungen.
- Vorschau für Tank- und Teileimport. Letzter Einkaufspreis bei Wartungen.
- Zu hoher Rabatt, doppelte OEM-Nummern, Kilometerstand 0 und Datumsangaben weit in der Zukunft werden abgelehnt.

**Allgemein**
- Die Sitzung bleibt beim Tippen offen. Lange Eingaben gehen nicht mehr verloren.
- Der Datenbestand aus 3.1 bleibt beim Update erhalten.

# 3.1.16

- Vollständige Kategorien beim Import übernehmen. Fehlende Angaben im Konto Schritt für Schritt zuordnen.
- Vorhandene offene Buchungen anhand gespeicherter Angaben oder der Originaldatei ergänzen.
- Spalten mit Beispielwerten auswählen. Eine Zuordnung pro Konto speichern und beim Folgeimport anhand der Überschriften laden.

# 3.1.15

- Neue Buchungen auch ohne Kategoriespalten importieren. Offene Buchungen standardmäßig später zuordnen.
- Neuer Reiter „Nicht zugeordnet“ pro Konto mit Anzahl, Suchfunktion, Einzel- und Mehrfachzuordnung.
- Ursprüngliche Kategorieangaben bei offenen Buchungen als Hinweis anzeigen. Der Verwendungszweck bleibt separat.

# 3.1.14

- Direkter Buchungsimport bei leerer Kategorienliste. Neue Unterkategorien gruppiert prüfen und gezielt freigeben.
- Offene Zeilen einzeln zuordnen. Kategorien und Buchungen erst nach Abschlussbestätigung gemeinsam speichern.
- Kategorieimport mit getrennter Anzahl der Haupt- und Unterkategorien sowie eingeklappten Zeilenhinweisen.

# 3.1.13

- Überhöhte Zeilen auf dem Handy behoben. Kompakte Tabelle mit Aktionsmenü je Hauptkategorie.
- Gemeinsames Formular für Hauptkategorie und Unterkategorien mit acht Zeilen je Seite, Freigaben und geschütztem Löschen.
- Änderungen zusammen speichern oder verwerfen. Vorhandene Buchungsverknüpfungen bleiben beim Umbenennen erhalten.

# 3.1.12

- Aufklappbare Hauptkategorien mit Suche, Buchungsanzahl, Umbenennen und gemeinsamer Freigabe.
- Excel- und CSV-Vorlagen für den Kategorieimport. Vorschau mit Auswahl, Dublettenprüfung und Zeilenhinweisen.
- Alte Einträge ohne Unterkategorie separat anzeigen.

# 3.1.11

- Getrennte, voneinander abhängige Auswahlfelder für Buchungen, Filter und Mehrfachzuordnung.
- Bestehende Paare in den Einstellungen einzeln freigeben. Ungeklärte Buchungen gezielt filtern.
- Excel- und CSV-Import mit Einzelprüfung unbekannter und unvollständiger Paare vor der Bestätigung. Keine automatische Anlage von Kategorien.

# 3.1.10

- Buchungen über benannte Spalten importieren. Verwendungszweck als eigenen Text einschließlich Leerzeichen und Zeilenumbrüchen erhalten.
- Kategorien beim ersten Kategorieimport anlegen und spätere Dateien gegen den Katalog prüfen.
- Vorhandene Buchungen mit der Originaldatei korrigieren. Vorschau vor der Übernahme.
- Sparen / Sparen als Umbuchung auf das zugeordnete Sparkonto erfassen.
- Hauptkategorien, Unterkategorien und einzelne Buchungen in der Übersicht aufklappen.

# 3.1.9

- Über die Finanzeinstellungen von der Demo zu einem leeren Bestand wechseln. Das Update selbst verändert keine Einträge.
- Den alten Bestand beim Wechsel verschlüsselt sichern. App-Passwort und Finanz-PIN bleiben erhalten.
- Erstes Konto direkt aus der leeren Finanzübersicht anlegen.

# 3.1.8

- Lieferant je Artikel in der Einkaufsliste frei aus bisherigen Lieferanten wählen. „Automatisch“ stellt die günstigste Auswahl wieder her.
- Fehlende Stückpreise eingeben. Warenwert und Versandkosten werden nach jedem Wechsel neu berechnet.
- Lieferant, Menge und Preis der gewählten Gruppe in die Bestellung übernehmen.

# 3.1.7

- Günstigsten bisherigen Einkauf pro Ersatzteil mit Datum anzeigen und für neue Einkäufe vorschlagen.
- Fehlmengen je Lieferant zusammenstellen und Versand pro Gruppe speichern. Warenwert und Gesamtbetrag direkt berechnen.
- Aus einer Lieferantengruppe eine Bestellung vorbereiten. Artikel ohne bekannte Preise separat anzeigen.

# 3.1.6

- Gemeinsame Lieferantenauswahl für Bestellungen, Einkaufsliste und Einkäufe aus dem Ersatzteil. Bereits gespeicherte und importierte Lieferanten sind direkt auswählbar.
- Einkauf aus dem Ersatzteil erfassen und zugehörige Bestellungen aus der Historie öffnen.
- Lieferantenfilter in beiden Listen. Hersteller bleiben je Position getrennt.
- Die Oberfläche zeigt die vollständige Versionsnummer.

# 3.1.5

- Zurück-Pfeil und Browsernavigation mit Verlassen-Abfrage und Warnung bei geänderten Einträgen.
- Vier Finanzreiter mit Kategorien, Sicherung und Wiederherstellung unter Einstellungen.
- Hersteller-Auswahl und eigene Zubehörnummern für Ersatzteile und Bestellpositionen. Alternativen und Einkäufe stehen im geöffneten Ersatzteil.

# 3.1.4

- Fahrzeuge direkt in der Fuhrparkübersicht auswählen, anlegen und bearbeiten.
- Technische Daten mit Fahrgestellnummer, PR-Nummern, Motorcode, Getriebecode und Lacknummer auf jeder Fahrzeugkarte aufklappen.
- Bestehende Fahrzeuge aus 3.1 benötigen keine neuen Pflichtangaben.

# 3.1.3

- Ein Tipp auf ein Konto öffnet seine Buchungen. Der eigene Reiter Buchungen entfällt.
- Import und Kontoeinstellungen stehen direkt beim Kontostand. Die Kontoauswahl bleibt beim Zurücksetzen der Filter erhalten.
- Unter Konten bleibt die gemeinsame Ansicht „Alle Buchungen“ verfügbar.

# 3.1.2

- Beim Bestellimport müssen Lagerartikel über eine OEM-Nummer oder Hersteller und Artikelnummer identifizierbar sein. Die Prüfung läuft in Vorschau und Import.
- Hinweise in Excel-Vorlage und Importdialog. Bestehende Artikel und Mitbestellungen für Dritte bleiben unverändert.

# 3.1.1

- CSV- und Excel-Import von Sammelbestellungen mit Vorschau und automatischer Artikelanlage.
- Prüfung auf bekannte Bestellungen, abweichende Zuordnungen und Mitbestellungen ohne Lagerzugang.
- Neue Tankungen mit leerem Pflichtfeld für den Kilometerstand und Warnung bei unverändertem oder niedrigerem Wert.
- Datenbank und Sicherungsformat bleiben mit 3.1.0 kompatibel.

# 3.1.0

- Neuer Datenbestand ohne Migration. Vor dem Update V3.0 separat sichern.
- Alle Oberflächen als Vue-Komponenten ohne eingebetteten Editor. Skripte und Styles ausschließlich aus eigenen Dateien.
- Server prüft Finanz-PIN vor Datenfreigabe. Sitzung und Finanzfreigabe können getrennt beendet werden.
- Verschlüsselte Datensätze, gezielte Schreibvorgänge mit Versionskontrolle und atomare Lagerbewegungen.
- Neue Erfassungsformulare, Importvorlagen, Bestellungen, Konten, Abgleich und Sicherungsformat.
