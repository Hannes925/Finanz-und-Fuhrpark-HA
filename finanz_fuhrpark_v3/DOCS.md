# Finanz und Fuhrpark 3.8.0

Eigenständige App für Home Assistant OS. Der bisherige V3-Eintrag erhält die Version 3.8.0. Der Eintrag für V2 bleibt separat. Der Server öffnet ausschließlich seine neue Datenbank unter `/data/fuhrpark31.sqlite`. Es gibt keinen alten Editor, keine eingebetteten Seiten und keinen automatischen Datenimport.

**Vor dem Update die V3.0-Sicherung herunterladen.** V2- und V3.0-Sicherungen lassen sich nicht in 3.1 wiederherstellen. Eine bestehende V3.0-Datenbank bleibt im App-Verzeichnis liegen und wird von 3.1 nicht geöffnet. Wer den alten Stand weiter nutzen will, lässt das Update vorerst aus. Eine Deinstallation kann die lokalen Daten löschen.

## Einstieg

1. Im App-Store das Repository https://github.com/Hannes925/Finanz-und-Fuhrpark-HA aktualisieren. **Finanz und Fuhrpark V3** installieren oder den V3-Eintrag aktualisieren. Beim lokalen Installationspaket den entpackten App-Ordner in die Freigabe local_apps legen und im Store nach Aktualisierungen suchen. Lokale Installationen beziehen keine Updates aus dem GitHub-Repository.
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

### Suchen und Serviceteile

Unter **Ersatzteile** nach Hersteller, Herstellernummer und Teileart filtern. Das Feld Herstellernummer findet auch OEM-Nummern, Leerzeichen und Bindestriche sind egal. **Nur Serviceteile** zeigt Filter, Motoröl, Ölablassschrauben, Kerzen, Scheibenwischer, Bremsflüssigkeit und Kühlmittel. Die App erkennt sie an der Bezeichnung. Im Ersatzteil lässt sich unter **Serviceteil** eine andere Art oder „Kein Serviceteil“ wählen.

### Schraubensätze und ihr Inhalt

Unter **Ersatzteile → Import und Vorlagen** eine Schraubenliste als Excel oder CSV auswählen. Je Schraube, Mutter oder Scheibe eine Zeile mit diesen Spalten:

| SET | Inhalt | Schraube | Abmessung | VW nummer |
| --- | --- | --- | --- | --- |
| Hersteller und Nummer des Sets | Stückzahl im Set | Benennung | z. B. M12x1,5x80 | OEM-Nummer der Schraube |

- Gibt es das Set schon als Artikel, wird sein Inhalt ergänzt. Sonst entsteht ein Artikel „Schraubensatz“ mit Lagerbestand 0. Vorher erscheint eine Liste mit Haken.
- Fehlt die Stückzahl, bleibt sie offen und lässt sich im Ersatzteil unter **Inhalt des Sets** eintragen.
- Ein weiterer Import ergänzt neue Zeilen und Stückzahlen, doppelte Einträge entstehen nicht.
- Eine Schraube nach Abmessung, OEM-Nummer oder Bezeichnung suchen. Darunter stehen alle Sets, die sie enthalten, mit Stückzahl, Lagerbestand und günstigstem Einkauf. Ein Set antippen, um seinen ganzen Inhalt zu sehen. Die gesuchte Schraube ist hervorgehoben.
- Unter **Teileart** listet „Schrauben in Sets“ alle Schrauben auf, „Sets mit Inhalt“ alle Sets.
- Der Lagerbestand zählt Sets, nicht einzelne Schrauben.

### Austauschbare Teile zusammenlegen

Passen zwei Innenraumfilter verschiedener Hersteller, gehören beide als Alternativen in einen Artikel. Jede hat Hersteller, Nummer und einen **Hinweis**, zum Beispiel „bessere Filterleistung“. Sind es schon zwei Artikel, einen öffnen und **Mit anderem Artikel zusammenlegen** wählen. Nummern, Einkäufe, Wartungen, Fahrzeuge und Lagerbestand gehen auf diesen Artikel über, der andere wird entfernt. Das lässt sich nicht rückgängig machen. Der Lagerbestand gilt für alle Alternativen gemeinsam.

Gehören nur einzelne Einkäufe zu einem Artikel, dort **Vorhandene Bestellungen verknüpfen** wählen. Vorgeschlagen werden Positionen mit einer Nummer dieses Artikels, die Suche findet auch andere. Der Lagerbestand wandert vom bisherigen Artikel mit. Eine neue Nummer wird als Alternative ergänzt.

### Verbaute Filter

Die Fahrzeugübersicht zeigt je Fahrzeug Öl-, Luft-, Innenraum- und Kraftstofffilter. Maßgeblich ist die jüngste Wartung mit dem Filter als Position. Dort unter **Verbaut** die eingebaute Alternative wählen. Für ältere Einkäufe zählt eine Bestellung, die als „schon verbaut“ gespeichert ist, wenn das Fahrzeug in der Position oder im Ersatzteil angehakt ist. Ist ein Filter nur zugeordnet, steht das dabei.

## Kategorien verwalten und importieren

Unter **Finanzen → Einstellungen → Kategorien** auf den Namen einer Hauptkategorie tippen. Die Tabelle zeigt die Anzahl aktiver und aller Unterkategorien. Über das Drei-Punkte-Menü die ganze Gruppe freigeben oder sperren. Über **Kategorie hinzufügen** eine neue Gruppe anlegen.

Im Formular den Namen der Hauptkategorie und die zugehörigen Unterkategorien gemeinsam bearbeiten. Bei mehr als acht Zeilen blättern. Häkchen entfernen, um Einträge für neue Buchungen zu sperren. Unterkategorien mit Buchungen sind vor Löschung geschützt. Umbenennen wirkt auch auf die Anzeige früherer Buchungen. **Speichern** übernimmt alle Seiten zusammen. **Abbrechen** verwirft den Entwurf. Alte Einträge ohne Unterkategorie bleiben separat zugänglich.

Über **Importieren** eine Excel- oder CSV-Vorlage herunterladen oder eine bestehende Datei mit den beiden Überschriften **Hauptkategorie** und **Unterkategorie** auswählen. Das aktive Tabellenblatt verwenden und beide Werte pro Unterkategorie angeben. Weitere Spalten werden ignoriert. In der Vorschau sind neue und gesperrte Unterkategorien vorausgewählt. Unerwünschte Einträge abwählen, dann übernehmen und bestätigen. Bereits aktive Unterkategorien bleiben unverändert. Unvollständige Zeilen und mehrdeutige Zuordnungen werden mit Zeilennummer angezeigt und übersprungen. Dieser Import erzeugt keine Buchungen und löscht keine vorhandenen Kategorien.

## Excel-Buchungen und Kategorien

Vor jeder Korrektur über **Finanzen → Einstellungen → Sicherung und Sicherheit** eine Sicherung herunterladen. Im betroffenen Konto **Neue Buchungen importieren → Bestehende Buchungen korrigieren** wählen. Die ursprüngliche Datei mit korrekten Spalten auswählen. Dieser Modus aktualisiert nur Kategorie und Verwendungszweck passender Buchungen. Der Abgleich verwendet die Bank-ID und prüft Datum, Betrag und Buchungstext. Fehlt die ID, müssen Datum, Betrag und Text einen eindeutigen Treffer ergeben. Mehrdeutige oder fehlende Treffer sowie bestehende Umbuchungen werden übersprungen. Die Vorschau nennt die Anzahl. Es entstehen keine neuen Ausgangsbuchungen. Bei Sparen können Gegenbuchungen entstehen. Unbenutzte alte Kategorien bleiben erhalten.

Die Spalten dürfen in beliebiger Reihenfolge stehen. Im ersten Tabellenblatt in Zeile 1 die Überschriften ID, Datum, Buchungstext, Betrag, Hauptkategorie, Unterkategorie und Verwendungszweck verwenden. Die ID ist optional. Verwendungszwecke mit führenden Nullen in Excel als Text speichern. Bei CSV mit Trennzeichen im Text das Feld in doppelte Anführungszeichen setzen. Der Text der Zelle einschließlich Leerzeichen und Zeilenumbrüchen bleibt erhalten. Bereits vorhandene Buchungen werden auch ohne Bank-ID erkannt, siehe **Dubletten**.

Im Konto **Neue Buchungen importieren** öffnen. Die Kopfzeile wird automatisch gesucht und lässt sich ändern (1–100). Für Dateien ohne Überschriften **Datei hat keine Kopfzeile** ankreuzen, die Spalten heißen dann „Spalte 1“, „Spalte 2“ usw. **Spalten zuordnen** zeigt die erste Datenzeile als Beispiel. Datum, Buchungstext und entweder ein Betrag mit Vorzeichen oder getrennte Spalten für Soll und Haben sind Pflicht. Verwendungszweck, Hauptkategorie, Unterkategorie, Bank-ID, Empfänger, Auftraggeber, Notiz und Währung sind optional. Empfänger, Auftraggeber und Notiz werden an den Verwendungszweck angehängt. Andere Währungen als Euro werden abgelehnt. Jede Quellspalte nur einmal verwenden. Kontostand und nicht ausgewählte Felder werden ignoriert. CSV und XLSX mit bis zu 1.024 Spalten werden unterstützt. Mit **Spaltennamen für dieses Konto merken** wird beim bestätigten Import eine Zuordnung pro Konto gespeichert. Bei geänderter Spaltenreihenfolge werden eindeutige Namen wiedererkannt. Kopfzeile bei Bedarf erneut einstellen.

**Kategorien übernehmen, Rest später zuordnen** ist die Voreinstellung. Haupt- und Unterkategorie werden gemeinsam ausgewertet. **Nur der allererste Import** legt Kategorien aus der Datei an. Er gilt als erster, solange die App in keinem Konto eine Buchung enthält. Alle weiteren Importe, auch in andere Konten, verwenden nur vorhandene, freigegebene Kategorien. Buchungen mit unbekannter oder gesperrter Kategorie werden importiert und bleiben offen. Neue Kategorien danach selbst anlegen, beim Zuordnen oder unter **Einstellungen → Kategorien** (dort auch als Liste importierbar). Die Vorschau zeigt die Anzahl vor dem Speichern. Bei leeren, unvollständigen oder mehrdeutigen Angaben bleibt die Zeile offen. Für manuelle Kontrolle **Vor dem Import prüfen** auswählen. Für Sparen / Sparen zuerst das Sparkonto festlegen.

**Bereits importierte Buchungen aus 3.1.15** im betroffenen Konto mit **Gespeicherte Kategorien übernehmen** prüfen. Die Schaltfläche erscheint, wenn offene Buchungen mit beiden ursprünglichen Kategorieangaben vorliegen. Sie ordnet nur Kategorien zu, die es bereits gibt. Die Aktion gilt für das ganze Konto und lässt vorhandene Zuordnungen unberührt. Falls die Angaben fehlen, **Neue Buchungen importieren → Nur fehlende Kategorien ergänzen** mit der Originaldatei wählen. Die Vorschau berücksichtigt nur eindeutige Treffer. Verwendungszweck und Beträge bleiben erhalten. Es entstehen keine neuen Ausgangsbuchungen. Sparen kann Gegenbuchungen auslösen.

**Nicht zugeordnet → Zuordnung starten** öffnet die gefilterten offenen Buchungen des Kontos. Wähle die beiden Kategorien und **Speichern und weiter**. Der Assistent speichert jeden Schritt sofort. Die Option für denselben Buchungstext gilt nur für die offenen Treffer der aktuellen Auswahl. Übersprungene Buchungen bleiben für später erhalten. Alternativ mehrere Zeilen in der Liste markieren und gemeinsam zuordnen. Suche und Filter begrenzen die Auswahl.

### Export der Bank Austria

Die App erkennt die Überschriften Buchungsdatum, Valutadatum, Buchungstext, Interne Notiz, Währung, Betrag und Belegdaten, auch in der längeren Form mit Auftraggeber, Empfänger und Zahlungsgrund. Die Belegnummer wird nicht als Bank-ID vorgeschlagen, weil nicht gesichert ist, dass sie eindeutig ist. Die Datei kann direkt als .xls importiert werden. Ist der Verwendungszweck leer, übernimmt die App die Belegdaten.

### Zahlen und Datum

„-1.200“ und „-1.200,00“ sind beide minus 1.200 Euro. Bei Litern und Literpreisen gilt der Punkt als Komma („1.599“ = 1,599). Bei Stückzahlen wird „1.500“ als nicht eindeutig abgelehnt. Als Datum gelten auch „10.12.26“, „10/12/2026“ (Tag zuerst) und Angaben mit Uhrzeit. Summen- und Hinweiszeilen ohne Datum werden ausgelassen und in der Vorschau genannt.

### Folgeimporte und Dubletten

Die App merkt sich je Konto, bis zu welchem Tag importiert wurde, und zeigt diesen Tag vor dem Import an. Der nächste Export darf sich beliebig überschneiden, die neueste Buchung kann oben oder unten stehen. Stimmen Datum, Betrag und Buchungstext mit einer vorhandenen Buchung überein, wird die Zeile ohne Rückfrage ausgelassen. Gleiche Buchungen am selben Tag werden gezählt: Enthält die Datei eine mehr als der Bestand, wird genau eine ergänzt. Alles nach dem letzten Import ist neu.

Unklare Zeilen aus dem bereits importierten Zeitraum erscheinen als Liste und werden ohne Haken ausgelassen:

- gleicher Betrag im Abstand von höchstens drei Tagen, aber anderer Text, zum Beispiel aus einer eigenen Tabelle
- Betrag einer vorhandenen Umbuchung
- Buchungen, die in diesem Zeitraum bisher fehlen

Buchungen vor dem ersten importierten Tag gelten als Ergänzung und werden übernommen.

### Vorschläge und Regeln

Beim Zuordnen schlägt die App die Kategorie vor, die bei ähnlichen Buchungen überwiegend verwendet wurde. Filialnummern, Kartennummern und Datumsangaben im Text spielen dabei keine Rolle. Ein Vorschlag wird erst mit **Speichern und weiter** übernommen. **Alle ähnlichen offenen Buchungen zuordnen** bearbeitet sie gemeinsam. **Neue Kategorie anlegen** ergänzt auch eine Unterkategorie zu einer vorhandenen Hauptkategorie. Der Verwendungszweck lässt sich dabei ergänzen, eine Amazon-Bestellnummer im Text kopieren. **Zurück** blättert, **Letzte Zuordnung rückgängig** nimmt den letzten Schritt samt Regel und Gegenbuchung zurück.

Mit **Künftig automatisch zuordnen** entsteht eine Regel, zum Beispiel „HOFER DANKT“ → Haushalt / Lebensmittel. Sie gilt für alle Konten, sofort für offene Buchungen und danach bei jedem Import. Vollständige Kategorien aus der Datei haben Vorrang. Regeln unter **Finanzen → Einstellungen → Zuordnungsregeln** ändern oder löschen.

### Selbstlernende Zuordnung

Wurden mindestens drei Buchungen mit ähnlichem Text zugeordnet und haben alle dieselbe Kategorie, ordnet die App weitere davon selbst zu. Sie lernt aus allen bereits zugeordneten Buchungen aller Konten, auch aus dem ersten Import. Einnahmen und Ausgaben zählen getrennt. Steht im Buchungstext nur „Lastschrift“ oder Ähnliches, nutzt sie die ersten Wörter des Verwendungszwecks. Kommt derselbe Text in verschiedenen Kategorien vor, bleibt die Buchung offen.

**Nummern im Verwendungszweck** unterscheiden Verträge beim selben Empfänger, etwa die Polizzennummern für Auto und Haushalt bei UNIQA. Sobald eine Nummer mehrmals vorkommt, lernt die App die Kategorie je Nummer. Kennzeichen wie „W-12345A“ zählen genauso. Eine neue Polizze oder ein neues Kennzeichen bleibt daher zunächst offen. Einmalige Nummern wie Rechnungs- oder Belegnummern, Datumsangaben und Beträge werden ignoriert. Bei Kartenzahlungen gilt das auch für Filial- und Terminalnummern.

Beim Import steuert das die Option **Bekannte Buchungen automatisch zuordnen**. Für bereits vorhandene offene Buchungen gibt es unter **Nicht zugeordnet** die gleichnamige Schaltfläche. Beide zeigen vor dem Speichern, was wohin zugeordnet wird. Kategorien aus der Datei und eigene Regeln haben Vorrang.

**Amazon und PayPal** sind ausgenommen, ebenso Texte ohne erkennbaren Empfänger wie „Überweisung“ und die Kategorie Sparen / Sparen. Vorschläge beim Zuordnen und selbst angelegte Regeln funktionieren dort weiterhin.

Automatische Zuordnungen sind in der Liste mit „automatisch“ gekennzeichnet und über **Filter → Nur automatisch gelernte Zuordnungen** zu finden. Zum Korrigieren die Buchung öffnen und eine andere Kategorie speichern. Danach gilt der Text als uneinheitlich und wird nicht mehr selbst zugeordnet. Automatische Zuordnungen zählen selbst nicht als Lernbeispiel, solange sie nicht von Hand gespeichert wurden.

## Sparen

Das Sparkonto zuerst unter **Konten** anlegen. Im Ausgangskonto unter **Kontoeinstellungen → Sparkonto für Sparen / Sparen** das Ziel wählen. Ohne feste Auswahl erkennt die App genau ein Konto mit „Sparkonto“ im Namen. Bei mehreren Konten die Zuordnung für jedes Ausgangskonto festlegen. Wenn beide Kategorien „Sparen“ heißen, erzeugt die App beim Import, Korrigieren und Zuordnen eine Umbuchung mit umgekehrtem Vorzeichen auf dem Sparkonto. Der Verwendungszweck bleibt auf beiden Seiten erhalten. Umbuchungen sind von Einnahmen und Ausgaben ausgenommen.

### Umbuchungen von Hand

Eine importierte Buchung öffnen und **Als Umbuchung zuordnen** wählen, auch im Ablauf unter **Nicht zugeordnet**. Danach das andere Konto auswählen. Gibt es dort eine Buchung mit umgekehrtem Betrag im Abstand von höchstens sieben Tagen, wird sie vorgeschlagen und verknüpft. Sonst legt die App die Gegenbuchung an. Umbuchungen zählen nicht als Einnahme oder Ausgabe. **Umbuchung lösen** macht das rückgängig, importierte Buchungen bleiben erhalten.

Ein Sparkonto kann nur mit dem Konto umbuchen, in dessen Kontoeinstellungen es ausgewählt ist, nicht mit anderen Konten und nicht direkt mit einem zweiten Sparkonto. Als Sparkonto gilt jedes so verknüpfte Konto und jedes mit „Sparkonto“ im Namen. Bei zwei Sparkonten daher zuerst beide in den Einstellungen ihrer Konten auswählen.

Bereits separat importierte Sparkontobewegungen vorab prüfen. Abweichende Texte und Buchungstage können die Erkennung einer schon gebuchten Gegenbewegung verhindern. Gegenbuchungen nicht zusätzlich manuell eintragen.

## Fahrzeuge

Unter **Fuhrpark → Übersicht** ein Fahrzeug anlegen oder die gewünschte Karte auswählen und auf **Bearbeiten** tippen. Unter **Technische Daten** stehen Fahrgestellnummer, Motorcode, Getriebecode, Lacknummer und PR-Nummern. Die PR-Liste kann mehrere Zeilen enthalten. Alle fünf Angaben sind optional. Über **Alle Fahrzeuge** lassen sich die Karten gemeinsam anzeigen.

## Bestellimport und Tankungen

### Rechnungen als PDF

Unter **Fuhrpark → Bestellungen → Rechnung als PDF** eine oder mehrere Dateien auswählen. Die App liest Lieferant, Bestellnummer, Datum, Teile, Hersteller, Artikelnummern, Mengen, Preise, Versand und Rabatt und zeigt sie zur Prüfung. Jede Position lässt sich ändern oder abwählen. Darunter steht, ob die Summe mit dem PDF übereinstimmt.

- Getestet sind Rechnungen von Autodoc und Motointegrator sowie Bestellbestätigungen von Motointegrator. Bei anderen Lieferanten sucht die App Zeilen, in denen Menge mal Preis die Summe ergibt. Diese Angaben genau vergleichen. Eingescannte PDFs enthalten keinen Text und werden nicht gelesen.
- Alle Preise werden inklusive Mehrwertsteuer gespeichert, damit sie zur Zahlung am Konto passen. Nettopreise von Autodoc rechnet die App um. Gebühren und Rundungscent stehen bei Versand.
- Autodoc nennt keinen Hersteller. Er lässt sich ergänzen, sonst wird das Teil über die Artikelnummer geführt.
- Ein Teil gilt als vorhanden, wenn Hersteller und Artikelnummer oder die OEM-Nummer übereinstimmen. Sonst wird es neu angelegt.
- **Teile sind schon verbaut** ist bei Rechnungen vorausgewählt, die älter als drei Monate sind. Der Lagerbestand bleibt dann gleich. Das lässt sich später in der Bestellung ändern.
- Bestellungen mit gleicher Bestell- oder Rechnungsnummer werden ausgelassen, auch wenn die Bestätigung die Nummer anders schreibt als die Rechnung. Gibt es eine Bestellung mit gleichem Betrag, zeigt die App sie zum Vergleichen und fragt vor dem Speichern nach.
- **Doppelte Bestellungen suchen** listet bereits doppelt gespeicherte mit Haken auf. Beim Löschen wird der Lagerzugang zurückgenommen. Ist eine der beiden mit einer Zahlung verknüpft, bleibt diese. Haben beide eine eigene Zahlung, bleiben beide. Passt nur der Betrag, steht das dabei und der Haken fehlt.
- **Gleicher Betrag** heißt: Warenwert oder Gesamtbetrag stimmen auf 5 Cent überein, und die Daten liegen höchstens 60 Tage auseinander. Lieferant und Nummer dürfen verschieden sein. Die App zeigt die Teile beider Bestellungen, die Entscheidung bleibt bei dir.

### Bestellungen aus Excel

Unter Fuhrpark → Bestellungen → Import und Vorlagen gibt es CSV und Excel. Pro Position eine Zeile eintragen, auch bei einer Sammelbestellung. Lieferant, Bestellnummer und Datum müssen in jeder Zeile derselben Bestellung übereinstimmen. Menge und Einzelpreis sind Pflicht. Versand und Rabatt als positive Gesamtbeträge einmal pro Bestellung angeben. Identisch wiederholte Werte zählen nur einmal. Ein Rabatt über Warenwert plus Versand wird abgelehnt.

- Für Lagerartikel die OEM-Nummer oder die Kombination aus Hersteller und Artikelnummer angeben. Die Prüfung berücksichtigt auch alternative OEM-Nummern. Fehlen die Angaben, nennt die Vorschau die betroffene Zeile. Der Lieferant dient nur zur Zuordnung der Bestellung. Für neue Artikel eine Bezeichnung eintragen. Der Mindestbestand beginnt bei 0.
- Fahrzeugname genau wie im Fuhrpark eintragen oder für Lagerware leer lassen. Bisherige Fahrzeugzuordnungen bleiben bestehen. Für Mitbestellungen „Für wen“ ausfüllen und Fahrzeug leer lassen. Diese Positionen bleiben ausschließlich in der Bestellung.
- Die Vorschau speichert noch nichts. Sie listet alle neuen Bestellungen mit Haken auf, abgewählte werden nicht übernommen. Vorhandene Bestellungen desselben Lieferanten mit gleicher Bestellnummer werden komplett übersprungen. Ab sieben Zeichen genügt die gleiche Nummer bei höchstens 60 Tagen Abstand, auch wenn der Lieferant anders heißt. Fehler führen zum Abbruch der gesamten Datei.
- Neue Bestellungen, deren Betrag zu einer vorhandenen passt, stehen in einer eigenen Gruppe ohne Haken. Nur anhaken, wenn es wirklich eigene Bestellungen sind.
- Ist der Haken **schon verbaut** gesetzt, bleibt der Lagerbestand bei Bestellungen, die älter als drei Monate sind, gleich. Alle anderen erhöhen ihn sofort um die importierten Mengen. Das lässt sich später in jeder Bestellung ändern.
- Bestellungen ohne Datum werden ausgelassen und genannt. Das Datum in der Datei ergänzen und sie noch einmal importieren, die übrigen werden dabei übersprungen.
- Enthält die Datei zu einer vorhandenen Bestellung mehr Positionen als gespeichert, nennt die Vorschau die Bestellnummer. Die fehlenden Positionen dort selbst ergänzen.
- Tank- und Teileimporte zeigen vor dem Speichern Anzahl, Zeitraum, Kilometerstände und Gesamtwert.
- Beim Tanken erscheint ein Hinweis, wenn eine Wartung in weniger als 2.000 km oder innerhalb von 30 Tagen fällig ist. Grundlage sind die Felder „Nächste Wartung km“ und „Nächster Termin“ der jeweils letzten gleichnamigen Arbeit.
- Bei einer Wartung wird der letzte Einkaufspreis des Ersatzteils vorgeschlagen.
- Neue Tankungen benötigen einen positiven Kilometerstand in ganzen Kilometern. Ein gleicher oder niedrigerer Stand kann bei historischen Tankungen nach Bestätigung gespeichert werden.

## Bedienung

- Die Werkstatt öffnet sich ohne Finanzdaten. Finanzen benötigt die PIN. Vor der Weitergabe des Gerätes **Finanzen sperren** oder **Sperren** wählen. Nur über HTTPS und Home Assistant Ingress verwenden.
- Unter **Finanzen → Konten** ein Konto öffnen. **Neue Buchungen importieren** öffnet die Vorlagen und den Import für dieses Konto. **Alle Buchungen** in der Kontenliste ermöglicht die kontoübergreifende Suche.
- In der Finanzübersicht eine Hauptkategorie öffnen. Ein Klick oder Doppelklick auf eine Unterkategorie zeigt ihre Buchungen im gewählten Zeitraum direkt darunter. Ein Klick auf eine Buchung öffnet sie.
- In den **Kontoeinstellungen** das Startdatum und den Anfangssaldo festlegen oder mit einem bekannten Tagesendsaldo berechnen. Alle Buchungen ab Startdatum bis einschließlich Stichtag müssen vollständig sein. Der Import verändert diese Felder nicht. Neues leeres Girokonto ab 01.01.2017 mit 0 Euro.
- CSV- und Excel-Vorlagen gibt es in Buchungen, Tanken und Ersatzteile. Negative Beträge sind Ausgaben. Wiederholungen werden anhand der Bank-ID oder von Datum, Betrag und Text erkannt. Mehrfachzuordnung gilt für alle gefilterten Treffer außer Umbuchungen.
- Im Abgleich werden Zahlungen mit passendem Betrag und Datum vorgeschlagen, bei Tankungen mit einem Cent Spielraum für gerundete Liter. Sammelzuordnung erst nach Bestätigung. Nach jedem Bankimport bietet die App eindeutige Tankungen, auch ältere, gleich zum Verbinden an.
- **Versicherungen** erkennt die App am Kennzeichen und bietet sie nach jedem Bankimport zum Verknüpfen an, auch bereits vorhandene Zahlungen. Dafür muss das Kennzeichen im Fuhrpark angelegt sein und im Buchungstext oder Verwendungszweck stehen, die Schreibweise ist egal (W-12345A, W 12345 A). Außerdem muss Text oder Kategorie auf eine Versicherung hinweisen, damit Maut oder Strafen nicht mitzählen. Mehrere Kennzeichen in einer Buchung bleiben offen. Ohne Import geht es über **Abgleich → Versicherungen nach Kennzeichen verknüpfen**.
- **Listen mit Haken:** Alles ist vorausgewählt. Ohne Haken bleibt eine Buchung offen. Sie steht beim nächsten Mal wieder in der Liste, aber ohne Haken. Nach dem Import werden abgewählte oder gelöste Verknüpfungen nicht mehr angeboten, im Abgleich schon.
- Versicherungsbeiträge werden unter Finanzen gleichmäßig zwischen den aktuell aktivierten Fahrzeugen geteilt. Die Werkstattstatistik enthält keine Versicherungen.
- Bestellungen buchen Katalogteile direkt ins Lager. Freie Positionen für andere Personen bleiben in der Bestellung. Eine Wartung verbraucht Teile und ergänzt die Fahrzeugzuordnung. Unter Mindestbestand erscheint ein Einkaufsbedarf mit dem günstigsten erfassten Stückpreis.
- OEM-Alternativen und importierte Stücklisten werden als Text verwaltet. Es gibt keine automatische Auflösung von Satzmengen. Für jede Bestellung ist eine zugehörige Zahlung vorgesehen. Teilzahlungen und Retouren werden nicht gesondert geführt. Umbuchungen können als Paar gelöscht und neu erfasst werden.

## Technik

Vue, TypeScript, FastAPI und SQLite. Jede Änderung läuft in einer Transaktion mit Versionsprüfung je Datensatz. Verschlüsselte Inhalte und getrennte Schlüssel für Werkstatt und Finanzen. Technische Kennungen, Beziehungen und Satzarten sind in SQLite sichtbar. Eine vierstellige PIN bietet begrenzten Schutz bei Offline-Zugriff. Nach sechs Fehlversuchen greift eine zeitliche Begrenzung auf dem Server. Nach fünf Minuten ohne Eingabe sperrt sich die App. Solange du tippst, bleibt die Sitzung offen. Der Browser erhält nach dem Entsperren die Listen des Finanzbereichs. Beim Sperren werden sie aus dem Anwendungszustand entfernt. Vollständiges Lesen bleibt beim Laden von Listen und für die explizite Sicherung erforderlich.

## Entwicklung

Im Ordner ui mit Node 24 `npm ci` und `npm run build` ausführen. Das Ergebnis liegt in public. Vorab gebaute Dateien ersparen dem Raspberry Pi den Node-Build. Für die Python-Umgebung requirements.txt installieren. Für die Tests zusätzlich httpx und Playwright mit Chromium bereitstellen. Aus diesem Ordner alle Dateien unter `tests` ausführen, zum Beispiel `python tests/imports.py`. `mobile.py` und `workflow.py` benötigen den Browser. Die Variable CHROMIUM legt den Pfad zur Chromium-Datei fest. Die Tests verwenden temporäre Datenbanken. Für lokale Entwicklung FF_LOCAL=1 mit FF_DIR in einem leeren Testordner und uvicorn nur an 127.0.0.1 binden.
