# Befehlstest am echten Gerät

Jeder Befehl wird einzeln gesendet, nur tagsüber und nur mit ausdrücklichem OK des Besitzers.
Werkzeug: `python scripts/command_test.py <host> <befehl> --yes` (liest vorher und nachher, sendet nachts nichts).

Ausgangslage vor dem Test notieren: Betriebsart, Regelung an, Stufe, Merker.

| # | Befehl | Erwartung | Zurück auf Ausgangslage | Ergebnis |
|---|---|---|---|---|
| 1 | `stage-5` | Speed_In/Out 5, SpeedFrozen 1 (Behaglichkeits-/Kellermode) | Test 2 | |
| 2 | `auto` (`?speed=auto`) | SpeedFrozen 0, Automatik wählt die Stufe | – | |
| 3 | `timer` | TimerActiv 1, Maximalstufe | `stage-<alt>`, dann `auto` (eine gesetzte Stufe bricht den Timer ab) | |
| 4 | `power-off` | SystemOn 0, Stufen 0, Lüfter stehen | Test 5 | |
| 5 | `power-on` | SystemOn 1, Automatik läuft wieder | – | |
| 6 | `sync-time` | Abweichung der Geräteuhr ≈ 0 s (braucht Internet) | – | |
| 7 | optional, nur bei Außenluft > 5 °C: `power-off`, `supply-2`, `extract-3` | Speed_In 2, Speed_Out 3 bei SystemOn 0 | `power-on` | |

Außerdem prüfen:

- Antwort des Geräts auf Befehle (HTTP 200 oder Weiterleitung) – der Client akzeptiert beides.
- Zeit bis zur Anzeige in Home Assistant (WebSocket: erwartet ≈ 1 s).
- Ob `?speed=auto` wirkt; die alte Doku nennt `?speed=0` für die Automatik, laut MQTT-Doku heißt 0 aber „Lüfter aus“ – `speed=0` wird nicht getestet.
