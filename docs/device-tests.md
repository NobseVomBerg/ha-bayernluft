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
