# Pioneer PDP RS-232 (Home Assistant)

Custom integration om een Pioneer plasma-tv uit de 2007-serie (PDP-4280XD /
PDP-428XD) via de RS-232C-poort te besturen. Gebouwd naar het voorbeeld van
[`cods4/ha-pioneer-rs232`](https://github.com/cods4/ha-pioneer-rs232) en gebruikt
dezelfde async seriële laag (`serialx`), zodat zowel een lokale seriële poort als
een ESPHome serial proxy werkt — bijvoorbeeld **RS-232 Port 2** van een
Home Assistant Connect AUX-2.

## Protocol

Pioneer's plasma's uit deze generatie spreken een eigen frame:

```
STX (0x02) + "**" + commando (3) [+ parameter (3)] + ETX (0x03)
```

`**` is de ID voor consumentenmodellen. De tv antwoordt met een gelijk geframede
echo of statuswaarde (bijv. `INPS01`), met `XXX` als het commando in de huidige
toestand niet kan, en `ERR` bij een onbekend commando.

| Functie | Commando |
| --- | --- |
| Aan / standby | `PON` / `POF` |
| Volume status / absoluut | `VOL` / `VOLxxx` (000-060) |
| Volume stap | `VOLUPx` / `VOLDWx`, `VOLUP0`/`VOLDW0` (=10), `VOLUPF`/`VOLDWF` (max/min) |
| Audio mute | `AMTS01` (aan) / `AMTS00` (uit), status: `AMT` |
| Ingang | `INPS01` … `INPS08`, status: `INP` |
| Beeldmodus (AV selection) | `AVSS01` … `AVSS10`, status: `AVS` |
| Beeldformaat | `SZMS01` … `SZMS05`, status: `SZM` |
| Multi-window | `MSTS00` … `MSTS08` |
| OSD | `OSDS00` / `OSDS01` |
| Afstandsbediening-toets | `RMCSxx` |

Serieel: **9600 8N1**, geen handshake, rechte (straight) kabel.

## Installatie

Via HACS als custom repository (categorie *Integration*), of handmatig:
kopieer `custom_components/pioneer_pdp_rs232/` naar `config/custom_components/`.

Daarna is een **volledige herstart van Home Assistant** nodig; integration-code
kent geen reload.

Ga naar **Instellingen → Apparaten & diensten → Integratie toevoegen →
Pioneer PDP RS-232** en kies de seriële poort (bijv. `RS-232 Port 2` van de
AUX-2).

## Entities

| Entity | Type | Wat |
| --- | --- | --- |
| `media_player.pdp_4280xd` | media_player (tv) | aan/uit, volume, mute, bron, beeldmodus |
| `select.pdp_4280xd_screen_size` | select | beeldformaat (4:3 / Full / Zoom / Cinema / Wide) |
| `sensor.pdp_4280xd_last_response` | sensor (diagnose) | laatste ontvangen frame |

## Service

```yaml
action: pioneer_pdp_rs232.send_command
target:
  entity_id: media_player.pdp_4280xd
data:
  command: "VOL"      # zonder framing
  timeout: 1.0
response_variable: result
```

`result` is bijvoorbeeld `{"command": "VOL", "replies": ["VOL030"]}`. Handig om
commando's te testen die de integratie niet aanbiedt.

## Nog te verifiëren op het toestel

1. **Ingangsmapping.** De protocoltabel nummert `S01`-`S07` plus `S08` = PC; welke
   `INPS0x` bij welke fysieke ingang van de 4280XD hoort, blijkt pas uit de
   praktijk. De integratie toont daarom neutraal `INPUT 1` … `INPUT 7` en `PC`.
   Na testen zijn de labels in `strings.json` / `translations/en.json` aan te
   passen.
2. **Aan/uit-status.** Het protocol heeft geen power-statusvraag. De integratie
   houdt de stand daarom optimistisch bij (en herstelt die na een herstart).
   Zet de tv aan met de AB, dan ziet HA dat pas na een handeling vanuit HA.
3. **Standby-gedrag.** Als blijkt dat de tv in standby wél op statusvragen
   antwoordt, kan een poll worden toegevoegd; nu wordt er bewust niets gestuurd
   bij het opstarten, omdat elk frame de tv kan wekken.

## Bronnen

- Pioneer RS-232C commandolijst 2007 plasma's (o.a. PRO-1150HD, juni 2007)
- Service manual PDP-4280XA/4280XD/428XD (alleen service/factory-commando's)
