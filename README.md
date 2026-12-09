# Bayernluft for Home Assistant

[![Validate](https://github.com/NobseVomBerg/ha-bayernluft/actions/workflows/validate.yml/badge.svg)](https://github.com/NobseVomBerg/ha-bayernluft/actions/workflows/validate.yml)
[![Tests](https://github.com/NobseVomBerg/ha-bayernluft/actions/workflows/tests.yml/badge.svg)](https://github.com/NobseVomBerg/ha-bayernluft/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/NobseVomBerg/ha-bayernluft?sort=date)](https://github.com/NobseVomBerg/ha-bayernluft/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Status: stabil / stable** – v1.0 nach einer Woche Alltagsbetrieb an einem Gerät geprüft / v1.0, checked in a week of everyday use on one unit.

Custom Integration für BAYERNLÜFTER-Lüftungsgeräte mit WLAN – lokal, ohne Cloud.
Custom integration for BAYERNLÜFTER ventilation units with Wi-Fi – local, no cloud.

## Ansichten / Screenshots

<sub>Alle Abbildungen mit Testdaten, hell oder dunkel passend zur eigenen GitHub-Darstellung / all screenshots with test data, light or dark to match your GitHub theme.</sub>

### Dashboard-Karte / Dashboard card

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/card-dark.png"><img src="docs/images/card-light.png" alt="Dashboard-Karte mit Ein/Aus, Timer, Stufenleisten für Zu- und Abluft, Klammer, Auto und Temperaturverlauf / dashboard card" width="420"></picture>

### Seitenleisten-Panel / Sidebar panel

<table>
  <tr>
    <td align="center" valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/panel-overview-dark.png"><img src="docs/images/panel-overview-light.png" alt="Panel: Übersicht mit Luftstrom-Grafik und Bedienung / panel: overview" width="420"></picture><br><sub>Übersicht / Overview</sub></td>
    <td align="center" valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/panel-history-dark.jpg"><img src="docs/images/panel-history-light.jpg" alt="Panel: Verlauf / panel: history" width="420"></picture><br><sub>Verlauf / History</sub></td>
  </tr>
  <tr>
    <td align="center" valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/panel-analysis-dark.jpg"><img src="docs/images/panel-analysis-light.jpg" alt="Panel: Auswertung / panel: analysis" width="420"></picture><br><sub>Auswertung / Analysis</sub></td>
    <td align="center" valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/panel-device-dark.jpg"><img src="docs/images/panel-device-light.jpg" alt="Panel: Gerät mit Betriebsstunden / panel: device" width="420"></picture><br><sub>Gerät / Device</sub></td>
  </tr>
</table>

## Deutsch

### Voraussetzungen

- Home Assistant 2026.11 oder neuer (Marketplace eingebaut)
- BAYERNLÜFTER mit WLAN-Platine Rev 2.x und Firmware **WSCR** (getestet mit WSCR264602 und WSCR264900 an einem Comfort BV-WRG-C/FC)
- Home Assistant erreicht das Gerät per HTTP (Port 80) oder HTTPS (Port 443)

### Installation

1. **Einstellungen → Marketplace → Add from link**: `https://github.com/NobseVomBerg/ha-bayernluft`, Kategorie *Integration*.
2. Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Bayernluft**, IP-Adresse des Geräts eingeben. Für jedes weitere Gerät wiederholen.

### Funktionen

- Live-Werte per WebSocket (das Gerät schickt sekündlich), Rückfall auf HTTP-Abfrage
- Entitäten nur für die Werte, die das Gerät hat (z. B. keine Feuchte-Entitäten ohne Feuchtefühler)
- Temperaturen, Feuchte, Feuchtetransport, Wärmerückgewinnung, Lüfterstufen, Betriebsart, Betriebsstunden, Zustandsmerker
- Messwerte höchstens alle 30 s an Home Assistant (einstellbar), Zustandswechsel sofort
- Diagnose-Download ohne MAC-Adressen (Gerät und Access Point), IP und Gerätenamen
- Steuerung: Ein/Aus, Stufe, Automatik, Timer, **Betriebsart** (Behaglichkeits-, Keller-, zeitgesteuerter Modus – als Auswahl in HA und in der Karte; das Gerät speichert dafür seinen ganzen Parameterblock, die Integration ändert darin nur die Betriebsart und prüft das Ergebnis)
- **Zu- und Abluft getrennt** (z. B. leichter Überdruck: Zuluft über Abluft) – in der Karte mit zwei Stufenleisten oder per Aktion `bayernluft.set_split_stages`. Das Gerät nimmt getrennte Stufen nur bei **ausgeschalteter Geräteregelung** an; dann laufen weder Feuchteautomatik noch sein **Frostschutz**. Darum:
  - **Frostschutz-Übernahme** (Option, Standard an): Die Integration fährt den Frostschutz-Lüfter wie das Gerät – ab −1 °C am Frischluft-Eintritt in 5er-Schritten bis 50, ab +1 °C wieder herunter. Reicht auch der volle Frostschutz 10 Minuten nicht, schaltet sie die Geräteregelung wieder ein (mit Benachrichtigung). So bleiben Lüftung und Überdruck auch bei Frost möglich
  - **Warnung „Raum zu kalt“** (Option, Standard 10 °C, 0 = aus): Binärsensor und Benachrichtigung, wenn die Raumluft (Ablufttemperatur) darunter fällt – z. B. für Wasserleitungen an Außenwänden
  - **Feuerstätte im Raum** (Schalter, Standard aus – auch in Karte und Panel, Ausschalten mit zweitem Tippen): Abluft nie über Zuluft – für raumluftabhängige Heizungen/Öfen, bei denen Unterdruck Abgas in den Raum ziehen kann. Als Entität automatisierbar, z. B. nach dem Strom der Therme (im Sommer aus). Die Integration prüft das bei jedem Datensatz des Geräts (etwa jede Sekunde), egal wer die Stufen gestellt hat: Läuft die Abluft über der Zuluft, senkt sie die Abluft sofort auf die Zuluftstufe; steht die Zuluft, schaltet sie die Abluft ab. Bei eingeschalteter Geräteregelung lässt sich die Abluft nicht einzeln stellen, dann schaltet sie das Gerät aus. Dazu kommt eine Benachrichtigung. **Grenzen:** Das Gerät meldet nur die Stufe, mit der es einen Lüfter ansteuert, nicht ob er sich dreht – ein defekter oder blockierter Zuluftlüfter ist so nicht zu erkennen. Ohne WLAN oder Home Assistant greift der Schutz nicht. Er ersetzt keine zugelassene Sicherheitseinrichtung (Unterdruckwächter oder Abgasthermostat am Schaltkontakt des Geräts; Schornsteinfeger fragen). AutoAdapt am Gerät aus lassen (Herstellervorgabe)
  - Einzelregler Zu-/Abluft/Frostschutz-Lüfter als Entitäten (standardmäßig deaktiviert, gleiche Schutzregeln)
- **Betrieb nach Unterbrechung wiederherstellen** (Option, Standard an): Nach einem Stromausfall startet das Gerät mit ausgeschalteter Regelung und stehenden Lüftern – getrennte Stufen gehen verloren, auch wenn es später von selbst in der Automatik anläuft. Läuft das Gerät nach einer Unterbrechung (auch nach einem Neustart von Home Assistant) zwei Minuten lang anders als vorher, stellt die Integration den zuletzt gesehenen Betrieb wieder her (getrennt, Automatik oder feste Stufe) und benachrichtigt. Wer in dieser Zeit selbst über Home Assistant bedient, behält seine Einstellung; war das Gerät vorher aus, bleibt es aus
- Auswertungen: Wasser ausgelüftet (L), gelernter Volumenstrom, zurückgewonnene Wärme (Schätzung), optional Firmware-Anzeige
- **Seitenleisten-Panel „Bayernluft“** mit Übersicht (Luftstrom-Grafik mit allen Messwerten, dazu dieselbe Bedienung wie die Karte), Verlauf, Auswertung und Gerät (Infos, Verbindung, gelernter Volumenstrom, Betriebsstunden je Stufe; in den Optionen abschaltbar)
- **Dashboard-Karte** für jedes Dashboard – wird automatisch geladen, im Karten-Editor unter „Bayernluft“:

  ```yaml
  type: custom:bayernluft-card
  hours: 24            # Zeitraum der Temperaturgrafik: 6, 12, 24 oder 48
  show_graph: true
  show_humidity: true
  show_controls: true  # Bedienung: Ein/Aus, Timer, Stufenleisten Zu-/Abluft, Klammer, Auto
  show_heat_recovery: true
  show_name: true      # Gerätename in der Kopfzeile
  # device: <Eintrags-ID>   # optional, sonst das erste Gerät
  ```

  Im Karten-Editor steht sie unter **„Karte hinzufügen“ → Reiter „Nach Karte“** (Suche „Bayernluft“). Bedienung: oben **Ein/Aus** (Ausschalten mit zweitem Tippen) und **+1 h** (Timer); darunter je eine **Stufenleiste 1–10 für Zu- und Abluft**. Rechts verbindet eine **Klammer** die beiden Leisten: geschlossen setzt ein Tipp beide Lüfter auf die Stufe, geöffnet stellt jede Leiste nur ihren Lüfter (beim ersten Mal mit Bestätigung, weil die Geräteregelung ausgeht); ein Tipp auf die offene Klammer setzt beide wieder auf die Zuluftstufe. **Auto** gibt die Automatik frei und schließt die Klammer. In schmalen Karten stehen Klammer und Auto als Knöpfe unter den Leisten. Oben rechts lässt sich die Betriebsart umstellen.

- Zurückgestellt: Import des SD-Loggers – siehe [docs/PLAN.md](docs/PLAN.md)

### Gut zu wissen

- Sind mehrere WebSocket-Verbindungen offen (z. B. zusätzlich die Weboberfläche des Geräts), trennt die Firmware sie nach wenigen Sekunden; die Integration verbindet sich sofort neu, und beide teilen sich die Daten (kurze Lücken).
- Das Gerät sucht ab Werk bei jedem Neustart nach neuer Firmware und spielt sie sofort ein (Weboberfläche des Geräts: WLAN-Einstellungen → Automatik). Wer Firmware-Wechsel lieber selbst bestimmt, schaltet das dort aus und nutzt die Firmware-Anzeige der Integration.
- Betriebsstundenzähler und SD-Logger des Geräts laufen nur bei eingeschalteter Geräteregelung, nicht im getrennten Betrieb von Zu- und Abluft (beobachtet mit WSCR264900).
- Noch nicht getestet: Geräte mit gesetztem Benutzer-Passwort und der Betrieb nur über HTTPS. Rückmeldungen dazu gern als [Issue](https://github.com/NobseVomBerg/ha-bayernluft/issues).
- Schnittstelle des Geräts: [docs/device-api.md](docs/device-api.md)

## English

### Requirements

- Home Assistant 2026.11 or newer (built-in Marketplace)
- BAYERNLÜFTER with Wi-Fi board rev 2.x and firmware **WSCR** (tested with WSCR264602 and WSCR264900 on a Comfort BV-WRG-C/FC)
- Home Assistant can reach the unit via HTTP (port 80) or HTTPS (port 443)

### Installation

1. **Settings → Marketplace → Add from link**: `https://github.com/NobseVomBerg/ha-bayernluft`, category *Integration*.
2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → Bayernluft**, enter the unit's IP address. Repeat for every unit.

### Features

- Live values via WebSocket (the unit pushes every second), falling back to HTTP polling
- Entities only for values the unit has (e.g. no humidity entities without humidity sensors)
- Temperatures, humidity, moisture transport, heat recovery, fan stages, operating mode, operating hours, state flags
- Measured values reach Home Assistant at most every 30 s (configurable), changes of state at once
- Diagnostics download without MAC addresses (unit and access point), IP and device name
- Control: on/off, stage, automatic, timer, **operating mode** (comfort, basement, timed – as a select in HA and in the card; the unit stores its whole parameter block for this, the integration changes only the mode in it and checks the result)
- **Supply and extract apart** (e.g. slight overpressure: supply above extract) – in the card with two stage bars or with the action `bayernluft.set_split_stages`. The unit takes separate stages only while its **control is off**; then neither the humidity automatic nor its **frost protection** runs. Hence:
  - **Frost protection takeover** (option, on by default): the integration runs the frost-protection fan like the unit – from −1 °C at the fresh-air inlet in steps of 5 up to 50, down again from +1 °C. If even the full frost protection is not enough for 10 minutes, it switches the unit control back on (with a notification). Ventilation and overpressure stay possible in frost
  - **"Room too cold" warning** (option, 10 °C by default, 0 = off): binary sensor and notification when the room air (extract air temperature) drops below – e.g. for water pipes near outer walls
  - **Fireplace in the room** (switch, off by default – also in card and panel, switching off needs a second tap): extract never above supply – for open-flue heaters/stoves where underpressure can draw flue gas into the room. Can be automated as an entity, e.g. by the boiler's power draw (off in summer). The integration checks this on every data frame of the unit (about once a second), whoever set the stages: if the extract fan runs above the supply fan, it lowers the extract fan to the supply stage at once; if the supply fan stands still, it switches the extract fan off. With the unit control on, the extract fan cannot be set on its own, so it switches the unit off. A notification follows. **Limits:** the unit only reports the stage it drives a fan with, not whether the fan turns – a broken or blocked supply fan cannot be detected this way. Without Wi-Fi or Home Assistant the guard does not act. It does not replace an approved safety device (underpressure monitor or flue-gas thermostat on the unit's switching contact; ask your chimney sweep). Leave AutoAdapt off on the unit (manufacturer's rule)
  - Single supply/extract/frost-fan values as entities (disabled by default, same guards)
- **Restore the operation after an interruption** (option, on by default): after a power cut the unit starts with its control off and the fans stopped – separate stages are lost, even if it later starts its automatic by itself. If the unit runs differently for two minutes after an interruption (also after a Home Assistant restart), the integration restores the last operation it saw (separate, automatic or a fixed stage) and sends a notification. If you operate it through Home Assistant in the meantime, your setting stays; if the unit was off before, it stays off
- Analytics: water removed (L), learned air flow, recovered heat (estimate), optional firmware display
- **Sidebar panel "Bayernluft"** with overview (air-flow diagram with all readings, plus the same controls as the card), history, analysis and device (info, connection, learned air flow, operating hours per stage; can be switched off in the options)
- **Dashboard card** for any dashboard – loaded automatically, in the card picker under **Add card → "By card"** as "Bayernluft" (`type: custom:bayernluft-card`, options as above). Controls: **on/off** (switching off needs a second tap) and **+1 h** (timer) at the top; below, one **stage bar 1–10 each for supply and extract**. A **bracket** on the right links the bars: closed, a tap sets both fans; open, each bar sets only its fan (first time with a confirmation, since the unit control goes off); a tap on the open bracket sets both to the supply stage again. **Auto** releases the automatic and closes the bracket. In narrow cards bracket and Auto become buttons below the bars. The operating mode can be switched at the top right.
- On hold: import of the SD logger – see [docs/PLAN.md](docs/PLAN.md) (German)

### Good to know

- By default the unit looks for new firmware on every restart and installs it at once (unit's web interface: WLAN settings → automatic). If you prefer to decide on firmware changes yourself, switch that off there and use the integration's firmware display.
- The unit's operating-hours counter and SD logger only run while the unit control is on, not while supply and extract run at separate stages (observed with WSCR264900).
- Not tested yet: units with a user password set, and HTTPS-only operation. Feedback is welcome as an [issue](https://github.com/NobseVomBerg/ha-bayernluft/issues).

## Hinweis / Disclaimer

Dies ist ein privates Projekt und steht in keiner Verbindung zur BAYERNLUFT GmbH. Marken- und Produktnamen gehören ihren Inhabern.
This is a private project, not affiliated with BAYERNLUFT GmbH. Trademarks belong to their owners.

## Lizenz / License

[MIT](LICENSE)
