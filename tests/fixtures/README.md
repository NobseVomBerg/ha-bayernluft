# Test fixtures

| File | Source |
|---|---|
| `export_live.json` | real answer of `index.html?export=live` (WSCR264602), anonymized |
| `export_1.txt` | real answer of `index.html?export=1` (Latin-1), anonymized |
| `stunden.html` | real `stunden.html`, anonymized |
| `logdata_no_card.txt` | real answer of `logdata?n=…` without SD card |
| `sd_list_no_card.json` | real answer of `browser.html?list=1&fs=sd&dir=/log` without SD card |
| `logdata_sample.txt` | **synthetic**, built from the parser in the device's `diagramm.html`; the last line is deliberately cut off |

Anonymization: MAC `A0B1C2D3E4F5`, IP `192.0.2.10` (documentation range), device name `Bayernluefter_Test`.
Raw answers of real devices never go into this folder.
