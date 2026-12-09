# Befehlstest am echten Gerät

Durchgeführt am 30.11.2026, 22:31–22:33 (mit OK des Besitzers), Firmware WSCR264602. Antwort auf jeden Befehl: HTTP 200 mit der Startseite.

Jeder Befehl wird einzeln gesendet und nur mit ausdrücklichem OK des Besitzers.
Werkzeug: `python scripts/command_test.py <host> <befehl> --yes` (liest vorher und nachher; sendet zwischen 22 und 7 Uhr nur mit `--allow-night`, also wenn der Besitzer es ausdrücklich erlaubt).

Ausgangslage vor dem Test notieren: Betriebsart, Regelung an, Stufe, Merker.

| # | Befehl | Erwartung | Zurück auf Ausgangslage | Ergebnis |
|---|---|---|---|---|
| 1 | `stage-5` | Speed_In/Out 5, SpeedFrozen 1 (Behaglichkeits-/Kellermode) | Test 2 | ✅ wie erwartet; in HA nach 1–2 s |
| 2 | `auto` (`?speed=auto`) | SpeedFrozen 0, Automatik wählt die Stufe | – | ✅ SpeedFrozen 0, Automatik nach < 6 s wieder auf Stufe 4 |
| 3 | `timer` | TimerActiv 1, Timer-Stufe | `power-off` + `power-on` (eine gesetzte Stufe beendet den Timer **nicht**) | ⚠️ TimerActiv 1, Stufe ging auf **3** (eingestellte Timer-Stufe, nicht Maximum); `stage-4` + `auto` ließen den Timer weiterlaufen, `power-off` beendete ihn |
| 4 | `power-off` | SystemOn 0, Stufen 0, Lüfter stehen | Test 5 | ✅ wie erwartet, Timer beendet |
| 5 | `power-on` | SystemOn 1, Automatik läuft wieder | – | ✅ sofort wieder Automatik, Stufe 4 |
| 6 | `sync-time` | Abweichung der Geräteuhr ≈ 0 s (braucht Internet) | – | ✅ vorher −4 s, danach < 1 s |
| 7 | `power-off`, `supply-9`, `extract-8` | Speed_In 9, Speed_Out 8 bei SystemOn 0 | `power-on` + `stage-9` | ✅ 01.12.2026, 20:28–20:31, Außenluft 4,3 °C: Werte nach < 3 s, über 2 min stabil (alle 20 s gelesen); WRG fiel von 69 % auf 65 % (weniger warme Abluft durch den Tauscher). `power-on` startet die Automatik (SpeedFrozen 0, Stufe 4), `stage-9` stellte die Ausgangslage her |

Außerdem prüfen:

- Antwort des Geräts auf Befehle: **HTTP 200** mit der Startseite (der Client akzeptiert auch eine Weiterleitung).
- Zeit bis zur Anzeige in Home Assistant: **1–2 s** über den WebSocket.
- `?speed=auto` **wirkt**; `?speed=0` (alte Doku) wird nicht verwendet – laut MQTT-Doku heißt 0 „Lüfter aus“.

## Getrennte Zu-/Abluft (01.12.2026)

Anlass: Der Besitzer will einen leichten Überdruck (Zuluft > Abluft), im Raum steht eine raumluftabhängige Gasheizung.

- `speedIn`/`speedOut` wirken nur bei `SystemOn=0`, dann sofort und dauerhaft (2 min beobachtet, keine Rückkehr der Regelung).
- In diesem Zustand sind Feuchteautomatik **und Frostschutz** aus. Frostschutz des Geräts laut Einstellungen: ein ab −1 °C, aus ab +1 °C Außenluft.
- Die Firmware kennt keinen Dauer-Überdruck: Querlüftung (Zuluft-Modus) ist ein Sommer-Bypass und unter 5 °C außen gesperrt; **AutoAdapt** gleicht Asymmetrie aus und darf laut Gerätehilfe *keinesfalls* mit einer raumluftabhängigen Feuerstätte aktiviert werden (hier aus, Stand 30.11.2026).
- Bei Feuerstätte im Raum nie Abluft > Zuluft (Unterdruck kann Abgas zurückziehen).

## Frostschutz-Lüfter bei Regelung aus (02.12.2026)

- 07:21–07:22, mit OK des Besitzers; Ausgangslage: Regelung aus, Zuluft 10 / Abluft 8, Frostschutz 0, Frischluft 3,5 °C.
- `antifreeze-10` (`speedFrM=10`): Speed_AntiFreeze nach < 4 s auf 10, über 50 s stabil (alle 10 s gelesen). Danach `antifreeze-0`: zurück auf 0. ✅ Befehl wirkt.
- Die Temperatur am Frischluft-Eintritt blieb dabei konstant bei 3,5 °C. Mögliche Gründe: Stellwert 10 von 50 zu klein oder zu kurz – oder der **geschlossene Sommer-Einschub** steckt statt des Winter-Einschubs (mit Fenster und weißem Vlies). Ohne Winter-Einschub kann der Frostschutz-Lüfter keine Raumluft beimischen (gilt auch für den geräteeigenen Frostschutz). **Ergebnis:** Es steckte der geschlossene Sommer-Einschub; der Besitzer hat am 02.12.2026 den Winter-Einschub eingesetzt.
- Die Frostschutz-Übernahme der Integration (0.1.10) arbeitet mit genau diesem Befehl; ihr Notfall (volle Stellung 10 min ohne Wirkung → Regelung wieder ein) greift auch, wenn die Beimischung nicht wirkt.

## Frostschutz-Beimischung mit Winter-Einschub (02.12.2026)

- 07:48–07:50, mit OK des Besitzers; Regelung aus, Zuluft 10 / Abluft 8, Winter-Einschub eingesetzt, Frischluft vorher 3,6 °C.
- `antifreeze-30` gesendet. Die Frostschutz-Übernahme der Integration (0.1.10) hat den Wert sofort auf 25 und danach jede Minute um 5 gesenkt (25 → 20 → 15 …), weil die Eintrittsluft über +1 °C lag – so wie vorgesehen.
- Wirkung: Die Temperatur am Frischluft-Eintritt (bei laufendem Frostschutz-Lüfter = Mischluft) stieg von 3,6 auf 4,5 °C bei Stellwert 20–25. Die Beimischung wirkt; mit Sommer-Einschub war vorher keine Änderung zu sehen.
- Bei echtem Frost (unter −1 °C) steht der Praxistest der Regelung noch aus.

## Wiederherstellen nach Stromausfall (07.12.2026, 0.1.15)

- 20:08, mit OK des Besitzers: Netzteil gezogen und nach etwa 10 s wieder eingesteckt; vorher getrennter Betrieb Zuluft 10 / Abluft 8, Frostschutz-Lüfter 10 (Frischluft −0,8 °C). Keine Taste gedrückt, nichts über HA bedient. Gerät lesend alle 3 s abgefragt.
- 20:08:15 Gerät weg; 20:08:36 wieder da: Regelung aus, beide Motoren `0`, Frostschutzausgang `0`. Das Gerät lief in den folgenden zwei Minuten **nicht** von selbst an.
- 20:10:37 Integration: Zuluft 10, Abluft 8 (Regelung bleibt aus) – zwei Minuten nach der Rückkehr, wie vorgesehen. Die Benachrichtigung „Betrieb wiederhergestellt“ erschien in HA (vom Besitzer bestätigt). ✅
- Kein neues Firmware-Update (WSCR264900 ist aktuell). Im HA-Log einmal „Timeout“ während des Ausfalls (Meldung des Coordinators, erwartet).
- Frostschutz-Lüfter danach `0`: Die Frischluft lag mit −0,8 °C im Band zwischen −1 und +1 °C, in dem der Stellwert gehalten wird; er steigt wieder ab −1 °C (wie beim Gerät selbst).

## SD-Logger im getrennten Betrieb (09.12.2026, Beobachtung)

- Nur gelesen (`logdata`, Dateiliste, `diagramm.html`), nichts geschaltet. Firmware WSCR264900, Logger eingeschaltet, Intervall 15 min, Karte erkannt.
- `/log/2026.csv` enthält genau zwei Sätze: 07.12. 18:37 und 18:39 – beide aus den Minuten mit eingeschalteter Regelung (Automatik, Stufe 4). Seit 18:42 läuft das Gerät getrennt (Regelung aus, Zuluft 10 / Abluft 8); die Datei ist seitdem unverändert 986 Byte groß.
- `diagramm.html` am 09.12. 06:11: „Logger: eingeschaltet | Intervall: 15 min | Aufrufe seit Start: 0 | geschriebene Saetze: 0“ (letzter Start: 07.12. 20:08).
- Schluss: Der Logger zeichnet nur bei eingeschalteter Geräteregelung auf, so wie der Betriebsstundenzähler. Gegenprobe siehe unten.

## SD-Logger und Betriebsstunden: Gegenprobe mit Regelung an (09.12.2026)

- Mit OK des Besitzers: 06:32 Automatik ein (`fan.turn_on`, Preset „auto“ → Regelung an, Stufe 4), 07:04 zurück auf getrennt Zuluft 10 / Abluft 8 (`bayernluft.set_split_stages`). Dazwischen und danach jede Minute nur gelesen (`diagramm.html`, Dateiliste, `logdata`, `?export=live`).
- Vorher (06:32): „Aufrufe seit Start: 0 | geschriebene Saetze: 0“, `2026.csv` 986 Byte, Betriebsstunden 38,22 h.
- Regelung an: Sätze um 06:33, 06:48 und 07:03 (Intervall 15 min, `Zustand` = 1), Zähler der Geräteseite 1 → 2 → 3, Datei 1062 → 1138 → 1214 Byte. Betriebsstunden stiegen auf 38,73 h (+31 min). ✅
- Wieder getrennt (ab 07:04): Der um 07:18 fällige Satz blieb aus, bis 07:21 unverändert 3 Sätze und 1214 Byte; die Betriebsstunden stehen wieder. ✅
- Ergebnis: Logger und Betriebsstundenzähler arbeiten mit WSCR264900 genau dann, wenn die Geräteregelung an ist – nicht im getrennten Betrieb, obwohl beide Lüfter laufen.
- `wlan.csv` wächst dagegen weiter: alle 15 min „Pegel dauerhaft schwach“ bei −77 dBm (142 Einträge in 35 Stunden).

## Stromausfall und Firmware-Update (07.12.2026, Beobachtung)

- Kein Test von uns: Der Besitzer hat vor dem Einstecken der SD-Karte das Netzteil getrennt (getrennter Betrieb Zuluft 10 / Abluft 8 lief).
- 18:35:49 Verbindung weg, 18:36:34 wieder da: Regelung aus, beide Motoren `0`; 18:36:38 Ein/Aus-Taste am Gerät → Automatik, Stufe 4. 18:38 Auto-Update auf WSCR264900 (nur WLAN-Modul neu gestartet, Lüfter liefen weiter). 18:42 getrennter Betrieb 10/8 per Handy wieder eingestellt.
- Integration: einmal „Timeout“ im Log während des Ausfalls, danach selbst wieder verbunden (WebSocket). Folge: Wiederherstellen nach Unterbrechung (0.1.15).

## Betriebsart über den Parameterblock (02.12.2026)

- 08:16, mit OK des Besitzers; Werkzeug `command_test.py … mode-<n>` (Client `async_set_system_mode`). Vorher Sicherung des Blocks (`local/`, nicht im Repo).
- `mode-1`: SystemMode „Behaglichkeitsmode“ → „Kellermode“ nach < 7 s; Vergleich des ganzen Blocks mit der Sicherung: nur Byte 12 geändert (2 → 1). ✅
- `mode-2`: zurück auf „Behaglichkeitsmode“; Block danach **byte-genau gleich** der Sicherung. ✅
- Der getrennte Betrieb (Regelung aus, Zuluft 10 / Abluft 8) lief währenddessen unverändert weiter.
