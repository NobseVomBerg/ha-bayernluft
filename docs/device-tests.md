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
| 7 | optional, nur bei Außenluft > 5 °C: `power-off`, `supply-2`, `extract-3` | Speed_In 2, Speed_Out 3 bei SystemOn 0 | `power-on` | ausgelassen (Außenluft 4,9 °C) |

Außerdem prüfen:

- Antwort des Geräts auf Befehle: **HTTP 200** mit der Startseite (der Client akzeptiert auch eine Weiterleitung).
- Zeit bis zur Anzeige in Home Assistant: **1–2 s** über den WebSocket.
- `?speed=auto` **wirkt**; `?speed=0` (alte Doku) wird nicht verwendet – laut MQTT-Doku heißt 0 „Lüfter aus“.
