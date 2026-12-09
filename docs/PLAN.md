# Plan: Home-Assistant-Integration „Bayernluft“ (`ha-bayernluft`)

Stand: 30.11.2026 · Ziel-HA: 2026.11 (Marketplace eingebaut) · Domain: `bayernluft`

## Entscheidungen

| Thema | Entscheidung |
|---|---|
| Repo | `NobseVomBerg/ha-bayernluft`, **öffentlich** (Marketplace installiert nur aus öffentlichen Repos) |
| Domain | `bayernluft` (im Marketplace-Katalog frei; `bayernluefter` gehört zu mampfes/ha_bayernluefter) |
| Lizenz | MIT; Code selbst geschrieben, bestehende Integrationen nur als Anschauung (mampfes: MIT, ioBroker: MIT, nielstron: Apache-2.0) |
| Datenweg | **WebSocket `/ws` von Anfang an** (Push, wie die Geräte-Startseite), HTTP-Abfrage `?export=live` als Rückfall |
| Übersichtsseite | **eigenes Seitenleisten-Panel** (Web Component ohne Build-Schritt, DE/EN) |
| Datenschutz im Repo | nur GitHub-Handle, keine Klarnamen, keine IPs/MACs/Gerätenamen/Adressen; Testdaten anonymisiert |

## Architektur

```
custom_components/bayernluft/
  pybayernluft/   reiner Python-Client ohne HA-Import: HTTP-Client, Live-Feed, Parser, Modelle, Fehler
  __init__.py     Setup je Config-Entry, runtime_data, Panel- und WebSocket-API-Registrierung
  coordinator.py  Live-Coordinator (WebSocket + Rückfall-Polling), langsamer Coordinator (Betriebsstunden)
  config_flow.py  Einrichtung (Host, HTTPS, Passwort optional), Reconfigure, Reauth, Optionen
  entity.py       Basisklasse (DeviceInfo, unique_id = MAC + Schlüssel, has_entity_name)
  sensor.py binary_sensor.py fan.py number.py button.py update.py
  diagnostics.py  Diagnose-Export mit Redaktion (MAC, IP, Gerätename)
  services.py     Dienst bayernluft.import_logger
  statistics.py   Import der SD-Logger-Daten in die Langzeitstatistik
  frontend/       Panel (ES-Module, keine npm-Abhängigkeiten)
  brand/icon.png  eigenes, neutrales Icon (kein Herstellerlogo)
  strings.json, translations/de.json, translations/en.json, icons.json
```

- **Ein Config-Entry je Gerät**, `unique_id` = MAC (normalisiert) → keine Duplikate; IP-Wechsel über „Neu konfigurieren“.
- **Client mit Allowlist**: nur bekannte Lese-Endpunkte + benannte Befehlsmethoden. Gefährliche Endpunkte (siehe `device-api.md`) sind nicht erreichbar.
- **Varianten**: beim Einrichten Fähigkeiten erkennen (Feld vorhanden + plausibel; z. B. Feuchte dauerhaft 0 → keine Feuchte-Entitäten). Ergebnis im Entry gespeichert, in den Optionen neu erkennbar. Unbekannte Felder erscheinen in der Diagnose.
- **Abhängigkeiten**: keine Python-Requirements (aiohttp kommt von HA).

### Datenweg WebSocket (iot_class `local_push`)

- `ws://<host>/ws` bzw. `wss://` bei HTTPS (selbst signiertes Zertifikat; Prüfung abschaltbar). Das Gerät schickt ~1×/s das komplette Live-JSON; der Client sendet nichts.
- **Rotation**: Das Gerät schließt jede Verbindung nach ~5 s (Code 1000, byte-vertauscht als 59395). Normales Schließen nach gültigen Daten → sofort neu verbinden (0,5 s), kein Rückfall. Gemessen: 55 Frames/60 s, längste Lücke 2 s.
- **Drosselung** gegen Recorder-Last: Zustandswechsel (Ein/Aus, Betriebsart, Stufen, Merker) sofort; Messwerte höchstens alle *n* Sekunden (Option, Vorgabe 30 s).
- **Watchdog**: kein Frame seit 15 s → Neuaufbau mit Backoff (5 s … 5 min). Solange der WebSocket fehlt: `?export=live` alle 30 s. Mehrere Fehlschläge → Entitäten „nicht verfügbar“.
- **Passwort**: Anmeldung per HTTP (Session-Cookie, 30 min Leerlauf-Timeout), Cookie für den WebSocket; alle 10 min `?export=live` als Keep-alive (so macht es auch die Geräteseite).
- Mehrere Clients (HA + offene Geräteseite) teilen sich die Frames; Lücken bis ~10 s, HA fällt dann zeitweise auf HTTP zurück.

## Entitäten (große Variante Comfort BV-WRG-C/FC)

| Plattform | Entitäten |
|---|---|
| `fan` | Lüftung: Ein/Aus (= Geräteregelung), 10 Stufen, Preset „Automatik“ |
| `sensor` | Temperatur Außenluft/Zuluft/Abluft · rel. Feuchte Zu-/Abluft · abs. Feuchte Zu-/Abluft (g/m³, ohne Geräteklasse) · WRG (%) · Feuchtetransport (g/24 h) · Motorstufe Zu-/Abluft · Frostschutz-Stellwert (0–50) · Betriebsart (enum) · Betriebsstunden gesamt (+ je Stufe, standardmäßig deaktiviert) · Wasser ausgelüftet (L, `total`) · Wärme zurückgewonnen (kWh, Schätzung, optional) · Diagnose: WLAN-Signal, Firmware, Abweichung Geräteuhr |
| `binary_sensor` | Frostschutz aktiv · Abtaubetrieb · Stufe eingefroren · Timer aktiv · Querlüftung · Vermietermodus · Warnung „Frostschutz inaktiv (Gerät aus bei Frost)“ (abschaltbar) |
| `number` | Zuluft-Stufe, Abluft-Stufe, Frostschutz-Stellwert – standardmäßig deaktiviert, wirken nur bei ausgeschaltetem Gerät |
| `button` | Timer +1 h · Automatik freigeben |
| `update` | optional (Opt-in): installierte vs. neueste Firmware laut Bayernluft-Changelist; Installation nur per Klick |

Bewusst **nicht** angeboten: Vorlagen-Import, Parameter, Passwort, Datei-Browser, Neustart per HTTP.

## Übersichtsseite (Panel)

Sidebar-Eintrag „Bayernluft“, Web Component ohne Build-Schritt, Texte DE/EN nach HA-Sprache. Daten über die HA-WebSocket-API (`recorder/statistics_during_period`, eigene Befehle `bayernluft/...`), HA-eigene Karten über die Card-Helpers, eigene Diagramme als SVG.

Ansichten: **Übersicht** (alle Geräte, Live-Schema) · **Verlauf** (Temperaturen, Feuchte, Stufen) · **Auswertung** (WRG über Außentemperatur, Wasser je Tag/Monat, Wärme, Stufenverteilung) · **Logger** (SD-Import, CSV-Download) · **Gerät** (Firmware, Infos, Link zur Geräteoberfläche, Betriebsstunden je Stufe als kompakte Liste – eigener Tab am 02.12.2026 auf Wunsch des Besitzers entfernt).

Alle Auswertungen entstehen im Backend als Entitäten/Statistiken – sie sind damit auch in normalen Dashboards und Automationen nutzbar.

## Auswertungen

- **Langzeitstatistik**: alle Messwerte mit `state_class: measurement` (Stundenmittel/-min/-max dauerhaft).
- **WRG**: Gerätewert; „N/A“ → unbekannt. Panel: WRG über Außentemperatur und Stufe.
- **Feuchtetransport**: negativ = ausgelüftetes Wasser; Integration zu „Wasser ausgelüftet“ (L, `total`) → Tages-/Monatssummen.
- **Wärme (Schätzung)**: Volumenstrom je Stufe aus Feuchtetransport ÷ Feuchtedifferenz zurückgerechnet, Wärme = ρ · c<sub>p</sub> · V̇ · (T<sub>Zuluft</sub> − T<sub>Außenluft</sub>) → kWh. Abschaltbar. Achtung: bei aktivem Winter-Frostschutz ist `Temp_Fresh` Mischluft.
- **Betriebsstunden**: `stunden.html`, gesamt und je Stufe.
- **SD-Logger**: sobald eine microSD-Karte im Gerät ist → CSV über `logdata` in die Langzeitstatistik (externe Statistiken), Dienst + nächtlicher Abgleich.

## Teststrategie

- **Fixtures** aus echten Antworten, anonymisiert; synthetische Varianten (ohne Feuchtefühler, WRG „N/A“, Frost, Timer, fehlende Felder, Login-Seite, WS32-Altformat best effort).
- **Lokal (Windows, Python 3.13)**: Parser-/Client-Tests ohne HA.
- **GitHub Actions (Linux)**: HA-Tests mit `pytest-homeassistant-custom-component` (gepinnt) – Config-Flow inkl. Fehler/Duplikat/Reauth/Reconfigure, Entitäten je Variante (Snapshots), Befehle gegen Mocks, WebSocket-Abbruch/Rückfall, Diagnose; dazu ruff, hassfest, `hacs/action` (alle Versionen gepinnt).
- **Am Gerät**: lesende Tests jederzeit; jeder Steuerbefehl einzeln, tagsüber, nur nach ausdrücklichem OK, mit Kontrolle danach.
- **In HA**: Installation über Marketplace „Add from link“, Neustart nur nach OK, 24–48 h Beobachtung (Log, Stabilität, WebSocket-Verbindungen).

## Schritte

0. ✅ Grundgerüst: Ordner, git, Lizenz, `hacs.json`, Plan, Geräte-API-Doku.
1. ✅ API-Client (lesend) inkl. WebSocket, Parser, Fixtures, Tests; Live-Lesetest (30.11.2026).
2. ✅ Integrations-Basis: Config-Flow, Coordinator (WebSocket + Rückfall), Sensoren/Binärsensoren, Diagnose, DE/EN, CI (30.11.2026; HA-Tests, hassfest und Marketplace-Prüfung grün).
3. ✅ GitHub-Repo angelegt (öffentlich), Release v0.1.0b1 (nur lesend), über den Marketplace installiert und eingerichtet (30.11.2026): Verbindung „websocket“, 24 Entitäten, keine Fehler im Log. Offen: 24–48 h Beobachtung.
4. ✅ Steuerung (fan/number/button, Frostrisiko-Warnung), Befehlstest am Gerät bestanden (30.11.2026, [device-tests.md](device-tests.md)); getrennte Zu-/Abluft (`speedIn`/`speedOut` bei Regelung aus) am 01.12.2026 geprüft, Frostschutzausgang (`speedFrM`) noch ungeprüft. Release v0.1.0b2 veröffentlicht und in HA installiert (30.11.2026).
5. ✅ Auswertungs-Entitäten (30.11.2026): Betriebsstunden, Uhrabweichung, Frost-Warnung (Schritt 2/4); Wasser ausgelüftet/eingetragen, Volumenstrom je Stufe (gelernt), Wärme kWh + Leistung (Schätzung), Firmware-Anzeige opt-in ohne Installation. Release v0.1.0b3 veröffentlicht und in HA installiert (30.11.2026).
6. Panel: gebaut (30.11.2026) – Übersicht, Verlauf, Auswertung (WRG über Außentemperatur, Tagesverlauf Feuchtetransport, Wasser/Wärme je Tag/Monat), Betriebsstunden, Gerät; DE/EN nach Benutzerprofil, helles/dunkles Theme; mit Testdaten im Browser geprüft. Release v0.1.0b4 veröffentlicht und installiert (01.12.2026); Panel-Datei und WebSocket-Befehl im echten HA geprüft; alle Ansichten im echten HA (Desktop und Handy) angesehen (01.12.2026). Kleinigkeiten (Tab-Scrollbalken, doppelter Gerätename) für das nächste Release behoben. Zusätzlich auf Wunsch des Besitzers: kompakte Dashboard-Karte `custom:bayernluft-card` (Stufen, Automatik/Manuell, Betriebsart, WRG, Feuchte, Temperaturgrafik) und Option, das Panel abzuschalten. v0.1.0b6: Bedienzeile in der Karte (Ein/Aus mit zweitem Tippen, Stufe A/1–10, Timer +1 h; abschaltbar mit `show_controls: false`), mit Testdaten im Browser geprüft (keine Befehle ans Gerät). v0.1.0b7: getrennte Zu-/Abluft (Aktion `bayernluft.set_split_stages`, −/+ in der Karte) mit Frostwächter (Standard an, ≤ 1 °C) und Option „Feuerstätte im Raum“ (Abluft nie über Zuluft, Befehlsreihenfolge ohne Zwischenstand Abluft > Zuluft) – Anlass: Besitzer will leichten Überdruck gegen Radon, raumluftabhängige Gasheizung im Raum. 0.1.10 (Versionen ab jetzt ohne „b“): statt Sperre ab 1 °C übernimmt die Integration im getrennten Betrieb den Frostschutz (Frostschutz-Lüfter wie das Gerät, Notfall: Regelung wieder an), Warnung „Raum zu kalt“ (Standard 10 °C), neue Lüfterbox (Ein/Aus und Timer oben, zwei Stufenleisten, Klammer, Auto). Die Frostschutz-Beschreibung des Herstellers ist nicht öffentlich – nachgebaut nach Gerätehilfe und Einstellungen; Praxistest bei echtem Frost steht aus.
7. SD-Logger-Import: **zurückgestellt (09.12.2026).** Karte steckt seit 07.12.2026, Format dokumentiert, Abruf und Parser sind fertig. Der Logger des Geräts zeichnet aber nur bei eingeschalteter Geräteregelung auf – im getrennten Betrieb (Dauerbetrieb hier: Zuluft 10 / Abluft 8) seit 07.12. 18:42 kein einziger Satz. Ein Import hätte damit nichts zu importieren und ließe sich nicht mit echten Daten prüfen. Wieder aufnehmen, wenn der Hersteller das ändert oder das Gerät wieder mit Regelung läuft. Entwurf für später: Stundenwerte aus dem Logger nur in Stunden schreiben, für die die Langzeitstatistik der Sensoren keine Zeile hat (Lücken füllen, nie überschreiben); Dienst + nächtlicher Abgleich; Summen (Wasser) erst in einem zweiten Schritt.
7a. Wiederherstellen nach Unterbrechung (0.1.15): Anlass Stromausfall am 07.12.2026 – das Gerät kam mit Regelung aus und stehenden Lüftern zurück, der getrennte Betrieb war weg. Die Integration merkt sich den Betrieb (Speicher je Eintrag) und stellt ihn nach einer Unterbrechung oder einem HA-Start wieder her, wenn das Gerät 2 Minuten lang anders läuft (Option, Standard an; Benachrichtigung; Bedienung über HA in der Wartezeit hat Vorrang). Am Gerät geprüft (07.12.2026, Stecker gezogen): nach 2 min wieder 10/8 ✅, siehe [device-tests.md](device-tests.md).
7b. Feuerstätten-Wächter (09.12.2026, auf Wunsch des Besitzers): „Feuerstätte im Raum“ galt bisher nur für Befehle über die Integration und beim Einschalten des Schalters. Jetzt prüft der Coordinator jeden Datensatz: Abluft über Zuluft → Abluft sofort auf die Zuluftstufe (steht die Zuluft: aus); bei Regelung an → Gerät aus; Benachrichtigung, bei Fehlschlag Warnung und neuer Versuch alle 10 s. Grenze: Das Gerät meldet nur Stufen, keine Drehzahl – ein stehender Lüfter mit gesetzter Stufe ist nicht erkennbar. Offen: Plausibilitätsprüfung über die Temperaturen (dazu Messung „Zuluft aus, Abluft an“ bei ausgeschalteter Feuerstätte nötig) oder Hardware am Schaltkontakt des Geräts (Unterdruckwächter).
8. Optional: MQTT-Modus.
9. v1.0; optional Antrag auf Aufnahme in den Katalog (hacs/default).

## Weg zu v1.0

- **v0.1.0b5** (01.12.2026) ist die letzte Funktionsänderung vor 1.0.
- **Beobachtungswoche 01.–08.12.2026** – Ergebnis der Prüfung am 08.12.2026 (Version 0.1.15, HA 2026.12.0):
  - ✅ HA-Log: Das Core-Log der ganzen Woche enthält von `custom_components.bayernluft` nur zwei „Timeout“-Fehler am 07.12. (18:35 und 20:08), beide während der Stromunterbrechungen.
  - ✅ WebSocket: 99,99 % der Zeit verbunden; 17 Neuverbindungen (HA-Neustarts, Releases, zwei Stromunterbrechungen), zusammen unter einer Minute. Seit dem letzten Start jede Sekunde ein Frame, keiner verworfen. Das HA-Update auf 2026.12.0 (08.12., drei Neustarts in der Nacht) lief ohne Befund; das Wiederherstellen hat dabei zu Recht nichts gesendet.
  - ✅ Summen: Wasser 3,57 L und Wärme 10,2 kWh steigen über alle Neustarts durchgehend (je Tag 0,3–0,6 L und 0,8–1,5 kWh).
  - ✅ Volumenstrom: Stufe 4 = 10,0 m³/h (200 Messwerte), Stufe 8 = 16,1, Stufe 9 = 18,0, Stufe 10 = 19,6 (38 Messwerte). Die Wärmeleistung von rund 57 W passt zu den Tageswerten (≈ 1,4 kWh).
  - ✅ Diagramme: Verlauf (24 h, 7 Tage) und Analyse (30 Tage) im Panel angesehen – Temperaturen, Wärmerückgewinnung, Feuchte, Punktwolke, Tagesprofil, Wasser und Wärme je Tag sind schlüssig und passen zur Statistik.
  - ⚠️ Firmware WSCR264900: Das Gerät meldet bei Regelung aus `Stufe` = `0`, auch wenn die Lüfter getrennt laufen. Folgen seit dem 07.12.: Sensor „Lüfterstufe“ zeigt 0 statt 10, der Verlauf „Lüfterstufe“ im Panel ist eine Nulllinie, der Tooltip der Analyse nennt „Stufe 0“, die Lüfter-Entität meldet 0 %. Karte und Geräteschema im Panel sind nicht betroffen (sie nutzen die Zu- und Abluftstufe). Behoben am 08.12.2026 (in 1.0.0): Meldet das Gerät `0` und ein Motor läuft, gilt wieder die höhere Motorstufe. Die Nulllinie vom 07./08.12. bleibt im Verlauf stehen.
  - Beobachtung: Der Betriebsstundenzähler des Geräts steht im getrennten Betrieb still (er zählt nur bei Regelung an). Am 09.12. kam dazu: Auch der SD-Logger schreibt in diesem Betrieb nichts. **Der Besitzer meldet beides dem Hersteller – daran erinnern, bis es erledigt ist.**
- **Firmware WSCR264900** (Auto-Update am 07.12.2026): neue Live-Felder `Stufe`/`SollStufe`, `Kanal`, `BSSID` (in der Diagnose geschwärzt), `LastTemplate`, `LastTemplateEdited`.
- **Vor 1.0 klären:** Frostschutz-Lüfter (`speedFrM`): Befehl ✅ 02.12.2026, Wirkung der Beimischung bei Frost noch zu beobachten (Winter-Einschub prüfen); Zu-/Abluft getrennt: ✅ 01.12.2026; Passwort/HTTPS: in der README als „noch nicht getestet“ gekennzeichnet (08.12.2026).
- **v1.0.0** (Release 09.12.2026, erstes Release ohne „Pre-release“): Version und README angehoben, Beta-Hinweis entfernt. Am 09.12. eingebaut: Sensor „Lüfterstufe“ zeigt im getrennten Betrieb wieder 10, Zuluft 10 / Abluft 8 unverändert, Log ohne Einträge. SD-Logger-Import zurückgestellt (siehe Schritt 7). Optional: Antrag auf Aufnahme in den Marketplace-Katalog (hacs/default).

## Offene Punkte

- HA 2026.11 braucht Python ≥ 3.14.2 (lokal nur 3.13) → HA-Tests nur in GitHub Actions. `pytest-homeassistant-custom-component` gibt es bisher nur bis HA 2026.10.4 (0.13.375); der Code nutzt deshalb nur APIs, die es in 2026.10 und 2026.11 gibt (`async_setup_entry` gibt `True` zurück, `async_unload_platforms`). Sobald das Plugin 2026.11 kennt: hochziehen.
- HA 2026.11 nutzt `probatio` statt `voluptuous` für Schemas.

- Laufende Stufe: steht nicht im Live-JSON (nur Motorstufen); vorerst Maximum aus Zu- und Abluftstufe (AutoAdapt drosselt nur die Zuluft). MQTT liefert `speed`.
- `?speed=auto` (WSCR-Oberfläche) vs. `?speed=0` (alte Doku: Automatik; MQTT: 0 = Lüfter aus) → am Gerät prüfen.
- Login-Ablauf bei gesetztem Benutzer-Passwort (Formular, Cookie-Name) → mit Testpasswort prüfen.
- CSV-Spaltenformat des Loggers: ✅ 07.12.2026 mit SD-Karte gesehen, siehe [device-api.md](device-api.md#logger-format-logdata).
