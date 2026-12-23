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
