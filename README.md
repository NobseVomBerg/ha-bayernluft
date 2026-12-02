# Bayernluft for Home Assistant

[![Validate](https://github.com/NobseVomBerg/ha-bayernluft/actions/workflows/validate.yml/badge.svg)](https://github.com/NobseVomBerg/ha-bayernluft/actions/workflows/validate.yml)
[![Tests](https://github.com/NobseVomBerg/ha-bayernluft/actions/workflows/tests.yml/badge.svg)](https://github.com/NobseVomBerg/ha-bayernluft/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/NobseVomBerg/ha-bayernluft?include_prereleases&sort=semver)](https://github.com/NobseVomBerg/ha-bayernluft/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Status: Beta** – v1.0 nach einer Woche Alltagsbetrieb / v1.0 after a week of everyday use.

Custom Integration für BAYERNLÜFTER-Lüftungsgeräte mit WLAN – lokal, ohne Cloud.
Custom integration for BAYERNLÜFTER ventilation units with Wi-Fi – local, no cloud.

<p>
  <img src="docs/images/card-de.png" alt="Dashboard-Karte (hell, Deutsch) / dashboard card (light, German)" width="270">
  <img src="docs/images/panel-analysis-en.png" alt="Panel: Auswertung (dunkel, Englisch) / panel: analysis (dark, English)" width="300">
  <img src="docs/images/panel-device-de.png" alt="Panel: Gerät mit Betriebsstunden (hell, Deutsch) / panel: device with operating hours (light, German)" width="290">
</p>
<sub>Dashboard-Karte, Panel-Auswertung, Panel-Gerät mit Betriebsstunden – Abbildungen mit Testdaten / dashboard card, panel analysis, panel device page with operating hours – screenshots with test data.</sub>

## Deutsch

### Voraussetzungen

- Home Assistant 2026.11 oder neuer (Marketplace eingebaut)
- BAYERNLÜFTER mit WLAN-Platine Rev 2.x und Firmware **WSCR** (getestet mit WSCR264602 an einem Comfort BV-WRG-C/FC)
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
- Diagnose-Download ohne MAC, IP und Gerätenamen
- Steuerung: Ein/Aus, Stufe, Automatik, Timer
- **Zu- und Abluft getrennt** (z. B. leichter Überdruck: Zuluft über Abluft) – in der Karte mit −/+ oder per Aktion `bayernluft.set_split_stages`. Das Gerät nimmt getrennte Stufen nur bei **ausgeschalteter Geräteregelung** an; dann laufen weder Feuchteautomatik noch **Frostschutz**. Darum:
  - **Frostwächter** (Option, Standard an): ab 1 °C Außenluft keine getrennten Stufen, und die Regelung wird wieder eingeschaltet (mit Benachrichtigung)
  - **Feuerstätte im Raum** (Option, Standard aus): Abluft nie über Zuluft – für raumluftabhängige Heizungen/Öfen, bei denen Unterdruck Abgas in den Raum ziehen kann. Dann auch AutoAdapt am Gerät aus lassen (Herstellervorgabe)
  - Einzelregler Zu-/Abluft/Frostschutz-Lüfter als Entitäten (standardmäßig deaktiviert, gleiche Schutzregeln)
- Auswertungen: Wasser ausgelüftet (L), gelernter Volumenstrom, zurückgewonnene Wärme (Schätzung), optional Firmware-Anzeige
- **Seitenleisten-Panel „Bayernluft“** mit Übersicht (Luftstrom-Grafik mit allen Messwerten, dazu dieselbe Bedienung wie die Karte), Verlauf, Auswertung und Gerät (Infos, Verbindung, gelernter Volumenstrom, Betriebsstunden je Stufe; in den Optionen abschaltbar)
- **Dashboard-Karte** für jedes Dashboard – wird automatisch geladen, im Karten-Editor unter „Bayernluft“:

  ```yaml
  type: custom:bayernluft-card
  hours: 24            # Zeitraum der Temperaturgrafik: 6, 12, 24 oder 48
  show_graph: true
  show_humidity: true
  show_controls: true  # Bedienung: Ein/Aus, Stufe A/1–10, Timer +1 h, Zu-/Abluft −/+
  show_name: true      # Gerätename in der Kopfzeile
  # device: <Eintrags-ID>   # optional, sonst das erste Gerät
  ```

  Im Karten-Editor steht sie unter **„Karte hinzufügen“ → Reiter „Nach Karte“** (Suche „Bayernluft“). Bedienung: **A** gibt die Automatik frei, **1–10** stellt eine feste Stufe für Zu- und Abluft ein, **Ein/Aus** schaltet die Geräteregelung (Ausschalten mit zweitem Tippen, weil dabei auch der Frostschutz ausgeht), **+1 h** startet bzw. verlängert den Timer, **−/+** neben Zu- und Abluft stellt beide getrennt ein (beim ersten Mal mit Bestätigung, weil die Regelung ausgeht; „→ zur Automatik“ schaltet sie wieder ein). Die Betriebsart (Behaglichkeits-, Keller-, zeitgesteuerter Modus) wird am Gerät eingestellt und nur angezeigt.

- Geplant: Import des SD-Loggers – siehe [docs/PLAN.md](docs/PLAN.md)

### Gut zu wissen

- Sind mehrere WebSocket-Verbindungen offen (z. B. zusätzlich die Weboberfläche des Geräts), trennt die Firmware sie nach wenigen Sekunden; die Integration verbindet sich sofort neu, und beide teilen sich die Daten (kurze Lücken).
- Schnittstelle des Geräts: [docs/device-api.md](docs/device-api.md)

## English

### Requirements

- Home Assistant 2026.11 or newer (built-in Marketplace)
- BAYERNLÜFTER with Wi-Fi board rev 2.x and firmware **WSCR** (tested with WSCR264602 on a Comfort BV-WRG-C/FC)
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
- Diagnostics download without MAC, IP and device name
- Control: on/off, stage, automatic, timer
- **Supply and extract apart** (e.g. slight overpressure: supply above extract) – in the card with −/+ or with the action `bayernluft.set_split_stages`. The unit takes separate stages only while its **control is off**; then neither the humidity automatic nor the **frost protection** runs. Hence:
  - **Frost guard** (option, on by default): no separate stages at 1 °C outdoor air or below, and the control is switched back on (with a notification)
  - **Fireplace in the room** (option, off by default): extract never above supply – for open-flue heaters/stoves where underpressure can draw flue gas into the room. Then also leave AutoAdapt off on the unit (manufacturer's rule)
  - Single supply/extract/frost-fan values as entities (disabled by default, same guards)
- Analytics: water removed (L), learned air flow, recovered heat (estimate), optional firmware display
- **Sidebar panel "Bayernluft"** with overview (air-flow diagram with all readings, plus the same controls as the card), history, analysis and device (info, connection, learned air flow, operating hours per stage; can be switched off in the options)
- **Dashboard card** for any dashboard – loaded automatically, in the card picker under **Add card → "By card"** as "Bayernluft" (`type: custom:bayernluft-card`, options as above). Controls: **A** releases the automatic, **1–10** sets a fixed stage for supply and extract, **on/off** switches the unit control (switching off needs a second tap, since it also stops the frost protection), **+1 h** starts or extends the timer, **−/+** next to supply and extract sets them apart (first time with a confirmation, since the control goes off; "→ back to automatic" switches it on again). The operating mode (comfort, basement, timed) is set on the unit and only shown.
- Planned: import of the SD logger – see [docs/PLAN.md](docs/PLAN.md) (German)

## Hinweis / Disclaimer

Dies ist ein privates Projekt und steht in keiner Verbindung zur BAYERNLUFT GmbH. Marken- und Produktnamen gehören ihren Inhabern.
This is a private project, not affiliated with BAYERNLUFT GmbH. Trademarks belong to their owners.

## Lizenz / License

[MIT](LICENSE)
