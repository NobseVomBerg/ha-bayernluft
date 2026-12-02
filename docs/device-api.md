# Lokale Schnittstelle des BAYERNLÜFTERs (Firmware WSCR)

Erkundet am 30.11.2026 an einem Comfort BV-WRG-C/FC, Platine Rev 2.1, Firmware WSCR264602 – **nur lesend**.
Befehle sind aus Herstellerunterlagen und bestehenden Integrationen übernommen und am Gerät noch **nicht** geprüft.
Platzhalter: `<host>` = IP oder `<MAC>.local`, `<MAC>` = 12 Hex-Zeichen ohne Trenner.

## Live-Daten

| Weg | Inhalt |
|---|---|
| `GET /index.html?export=live` | JSON (Content-Type `text/plain`), Vorlage `export_live.txt` im Gerät |
| `WebSocket /ws` | dasselbe JSON etwa 1×/s als Text-Frame; der Client sendet nichts. Die Geräte-Startseite (`live.js`) nutzt diesen Weg |
| `GET /index.html?export=1` | YAML-ähnlich (`Schlüssel: Wert`), Vorlage `export.txt`, beginnt mit Kommentarzeilen |
| `?export=iobroker` / `?export=xml` / `?export=mini` | weitere Vorlagen; `iobroker` enthält zusätzlich `lastTemplate`, `lastTemplateEdited` |

Alle Vorlagen sind Dateien im Gerät und können vom Nutzer geändert werden. Unveränderte Vorlagen ersetzt ein Firmware-Update.

### Verhalten des WebSockets (gemessen 30.11.2026, WSCR264602)

- Das Gerät **schließt jede Verbindung nach wenigen Sekunden selbst**: mit einem Client nach ~5 s (≈ 5 Frames), mit zwei Clients nach ~2–3 s. Close-Code ist 1000 („normal“), aber mit vertauschten Bytes gesendet → kommt als **59395** (0xE803) an. Pings des Clients ändern daran nichts.
- Die eigene Startseite verbindet sich dann einfach neu (`live.js`: nach 5 s).
- Mit sofortigem Neuverbinden (0,5 s) liefert ein einzelner Client lückenlos Daten: 55 Frames in 60 s, längste Lücke 2 s, HTTP bleibt erreichbar.
- Zwei gleichzeitige Clients (z. B. Home Assistant + offene Geräteseite) teilen sich die Frames; einzelne Verbindungen werden dann ohne Daten geschlossen, Lücken bis ~10 s.
- Kein Set-Cookie ohne Passwort; der Client sendet nichts.
- Nachtrag 01.12.2026: Mit Home Assistant als einzigem Client blieb die Verbindung nach dem Start über Minuten bestehen (70 Frames, keine Neuverbindung). Die schnelle Rotation trat bei den Messungen am 30.11. wohl nur auf, weil mehrere Clients verbunden waren (Testskript, Browser, HA). Die Integration kommt mit beidem zurecht.

### Felder (`export=live`)

| Feld | Bedeutung | Format / Einheit |
|---|---|---|
| `Date`, `Time` | Geräteuhr (Lokalzeit) | `TT.MM.JJJJ`, `HH:MM:SS` |
| `DeviceName`, `MAC`, `LocalIP`, `RSSI` | Gerätename, MAC ohne Trenner, IP, WLAN-Pegel | –, –, –, dBm |
| `FW_MainController`, `FW_WiFi` | Platinen-Revision, WLAN-Firmware | z. B. `Rev2.1`, `WSCR264602` |
| `SystemMode` | Betriebsart | z. B. `Behaglichkeitsmode`, `Kellermode`, `Zeitgesteuert` |
| `SystemOn` | Geräteregelung ein | `0`/`1` |
| `Speed_In`, `Speed_Out` | Motorstufe Zuluft / Abluft | `00`–`10` |
| `Speed_AntiFreeze` | Frostschutzausgang (roher Stellwert) | `00`–`50` |
| `Temp_In` / `Temp_Out` / `Temp_Fresh` | Zuluft (ins Haus) / Abluft (aus dem Haus) / Außenluft (bei aktivem Winter-Frostschutz: Mischluft) | °C, Dezimalkomma |
| `rel_Humidity_In`, `rel_Humidity_Out` | rel. Feuchte Zu-/Abluft | %, Dezimalkomma |
| `abs_Humidity_In`, `abs_Humidity_Out` | abs. Feuchte Zu-/Abluft | g/m³, Dezimalkomma |
| `Efficiency` | Wirkungsgrad der Wärmerückgewinnung | %, `N/A` bei < 2 K Temperaturdifferenz |
| `Humidity_Transport` | Feuchtetransport, **negativ = ausgelüftetes Wasser** | g/24 h |
| `FrostschutzAktiv`, `AbtauMode`, `SpeedFrozen`, `TimerActiv`, `QuerlueftungAktiv`, `VermieterMode` | Zustandsmerker | `0`/`1` |

Fehlende Fühler melden `0`. Die laufende Stufe steht nicht im JSON (nur die Motorstufen); `live.js` würde `Stufe`/`SollStufe` auswerten, wenn vorhanden.

Plausibilitätsprüfung: WRG = (T<sub>Zuluft</sub> − T<sub>Außen</sub>) / (T<sub>Abluft</sub> − T<sub>Außen</sub>), z. B. (13,0 − 3,5) / (15,8 − 3,5) = 77,2 %.

## Weitere Lese-Endpunkte

| Endpunkt | Inhalt |
|---|---|
| `GET /stunden.html` | Betriebsstunden je Stufe 1–10 (Stunden + angefangene Minuten) und gesamt, nur als HTML; Zählung im Minutentakt in der gepufferten Uhr, Sicherung einmal täglich |
| `GET /logdata?n=<Anzahl>&ab=<JJJJMMTTHHMM>&bis=<JJJJMMTTHHMM>` | Logger-Daten, siehe unten; ohne Karte `#fehler=keine Daten` |
| `GET /browser.html?list=1&fs=sd&dir=%2Flog` | Dateiliste als JSON (`card`, `total`, `used`, `items[{n,s,d}]`); `fs=spiffs` für den internen Speicher |
| `GET /browser.html?fs=sd&dir=%2Flog&download=<Datei>` | Datei herunterladen (Jahresdatei des Loggers) |
| `GET /diagramm.html` | Diagrammseite des Geräts; zeigt Logger-Zustand (an/aus, Intervall, SD-Karte erkannt) |

### Logger-Format (`logdata`)

Laut Parser der Geräteseite `diagramm.html` (mit SD-Karte noch nicht gesehen):

- Kopfzeilen: `#von=TT.MM.JJJJ;HH:MM`, `#bis=…`, `#iv=<min>`, `#sep=<Dezimaltrenner>` (Vorgabe `,`), `#jahr=`, `#jahre=`, `#fehler=`.
- Datenzeilen, `;`-getrennt: Datum; Uhrzeit; Frischluft °C; Abluft °C; Zuluft °C; rel. Feuchte Abluft; rel. Feuchte Zuluft; abs. Feuchte Abluft; abs. Feuchte Zuluft; WRG %; Feuchtetransport g/24 h; *WG (unbekannt)*; Stufe Abluft; Stufe Zuluft; Frostschutz; *ZU (unbekannt)*.
- Endet die Antwort nicht mit einem Zeilenumbruch, war die Übertragung abgebrochen – letzte Zeile verwerfen.
- Der Logger schreibt nicht, solange kein Lüfter läuft; eine Datei je Jahr.

## Befehle (HTTP-GET auf `/index.html?…`)

Geprüft am 30.11.2026 an WSCR264602 (Tests 1–6 in [device-tests.md](device-tests.md)). Antwort jeweils HTTP 200 mit der Startseite, keine Weiterleitung; die Änderung kommt nach 1–2 s über den WebSocket.

| Parameter | Wirkung laut Unterlagen |
|---|---|
| `power=on` / `power=off` | ✅ Geräteregelung ein/aus. **Aus setzt die Stufe auf 0 und schaltet den Frostschutz ab**, beendet auch einen laufenden Timer. Ein: Automatik fährt sofort wieder ihre Stufe. |
| `button=power` | Ein/Aus umschalten |
| `button=timer` | ✅ Timer, jeder Aufruf +1 h (bis 7 Tage). Läuft mit der **am Gerät eingestellten Timer-Stufe** (hier 3 – kann also auch absenken). Eine gesetzte Stufe beendet ihn **nicht** (anders als `cmd/fan` per MQTT), `power=off` schon. |
| `speed=1…10` | ✅ Stufe setzen; im Behaglichkeits-/Kellermode friert das die Automatik ein (`SpeedFrozen=1`) |
| `speed=auto` | ✅ Automatik freigeben (`SpeedFrozen=0`), die Automatik regelt binnen Sekunden nach. `speed=0` (alte Doku) nicht verwenden. |
| `speedIn=0…10`, `speedOut=0…10`, `speedFrM=0…50` | Zuluft / Abluft / Frostschutzausgang einzeln – nur bei ausgeschalteter Regelung (`SystemOn=0`) wirksam; `speedIn`/`speedOut` ✅ geprüft (01.12.2026), `speedFrM` ✅ geprüft (02.12.2026, Rückmeldung in `Speed_AntiFreeze`). Frostschutz und Feuchteautomatik sind dann aus |
| `TimeSync=1` | ✅ Uhrzeit mit Atomzeit abgleichen (Internet nötig); danach Abweichung < 1 s |
| `updatecheck=1` | nach Firmware suchen und ggf. sofort installieren |

### Betriebsart (Systemmodus)

Kein eigener Befehl. Die Einstellungsseite `lcconfig.html` liefert den ganzen Parameterblock (128 Byte, Hex in `<textarea id="BinData">`) und speichert ihn per POST (multipart: `BinData`, `Zusatz=Daten auf Controller laden`, `expname`). Byte 12 = Systemmodus: 0 ohne Feuchtesensoren (Gerät meldet „Zeitgesteuert“), 1 Kellermodus, 2 Behaglichkeitsmodus. Die Integration liest den Block frisch, ändert nur Byte 12, schreibt ihn ohne Neustart zurück und liest zur Kontrolle erneut (`async_set_system_mode`). Die Sprungmarken oben auf der Seite (Timer, Kellermodus, …) sind nur Anker innerhalb der Seite.

## Nie aufrufen

`?testversion=…` (spielt Firmware ein), `?template=…` (Vorlagen-Import mit Neustart), `?decimal=…` (ändert das Zahlenformat global), `?SetDate=`/`?SetTime=`, `?changepwd=1`, `?logout=1`, Datei-Browser mit `delete`, `rename`, `move`, `mkdir`, `save`, `format`, Konfigurationsseiten mit POST (`ipconfig.html`, `mqttconfig.html`; `lcconfig.html` nur für den Systemmodus wie oben beschrieben, nie mit „neu starten“ und nie mit Vorlagen).

## Anmeldung

Optionales Benutzer-Passwort. Die Oberfläche arbeitet mit einem Session-Cookie (30 min Leerlauf-Timeout); ohne gültige Session liefert das Gerät die Login-Seite statt der Aktion. `live.js` hält die Session mit `?export=live` alle 10 min am Leben. Das Mini-Dashboard nutzt `?export=mini&password=…`. Login-Formular und Cookie-Name sind noch zu prüfen. Option „HTTP deaktivieren“ → nur noch HTTPS (selbst signiert).

## MQTT (Gerät, optional)

Dokumentiert in [MQTT-Topics.pdf](https://www.bayernluft.de/de/download/MQTT-Topics.pdf) („verbindlich, Topic-Namen werden nicht umbenannt“):
Basis `bayernluft/<MAC>` (änderbar); `…/status` (online/offline, LWT, retained), `…/state` (JSON, enthält zusätzlich `speed` = laufende Stufe, `deviceTime`, `template`), Einzel-Topics `system/…`, `fan/…`, `temp/…`, `humidity/…`, `eff/…`, `info/…`; Befehle `cmd/power`, `cmd/fan`, `cmd/fan/in|out|frost`, `cmd/timer`, `cmd/auto`, `cmd/reboot`, `cmd/template` (nie retained senden). Das Gerät bringt eine eigene Home-Assistant-Discovery mit (`bayernluft_<mac>`) – bei gleichzeitiger Nutzung dieser Integration abschalten, sonst doppelte Entitäten.
