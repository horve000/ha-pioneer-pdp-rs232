# Pioneer PDP RS-232 (Home Assistant)

_Nederlandse uitleg. English documentation: [README.md](README.md)._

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
| Multi-window (PiP) | `MSTS00` … `MSTS05`, `MSTS08` (wisselen), status: `MST` |

Serieel: **9600 8N1**, geen handshake, rechte (straight) kabel.

Alle commando's die het paneel kent — inclusief de service-commando's uit de
servicemanual — staan in [docs/rs232-commands.md](docs/rs232-commands.md), met
beschrijving en de `send_command`-syntax.

## Compatibiliteit

Het protocol wordt gedeeld door Pioneer-**plasma**schermen van ongeveer
2005–2009 (6e t/m 9e generatie), inclusief KURO en de professionele/Elite
schermen. Alleen een PDP-4280XD is getest; de rest is gebaseerd op Pioneer's
protocoldocumentatie en service manuals.

| Serie | Modellen | Werkt |
| --- | --- | --- |
| 8e gen (2007) | PDP-4280XA / 4280XD / 428XD, PDP-5080XD / 508XD, PDP-LX508D / LX508A, LX608 | getest op 4280XD |
| 6e gen (2005) | PDP-4360XD / 436XD, PDP-5060XD / 506XD, PDP-436 / 506 | zelfde commando's, RS-232C standaard uit |
| 7e gen (2006) | PDP-4270XD / 427XA / 427XD, PDP-5070XD / 507XD | zelfde commando's |
| 9e gen KURO (2008–09) | PDP-LX5090 / LX5090H / LX6090 / LX6090H, LX509A / LX609A / C509A, KRP-500A / 600A (via KRP-M01), KRP-500M / 600M, PRO-101FD / 141FD | zelfde commando's |
| Professioneel / Elite | PRO-810HD / 1010HD, PRO-111FD / 151FD, PDP-4345HD | zelfde protocol; geen volume / PiP als het scherm die niet heeft |
| **LCD KRL** | **KRL-32V / KRL-37V / KRL-46V** | **nee** — andere commandoset (`POWR0`, `INP1`, `AVMD0`, `VOLM*`) |
| Vóór ~2004 | 3e gen, PDP-502MX / 503CMX e.d. | niet gegarandeerd; deels `IN1`… i.p.v. `INPS01` |

Om op een ander model op te letten:

- **RS-232C-modus** — veel toestellen staan in SR+ of met `RS232C: OFF`
  (fabrieksdefault). Zet hem aan in het *Integrator menu* (**Menu + Power**
  binnen 3 s) of met de afstandsbediening in standby: **Volume Up** 3–10 s
  vasthouden, dan **Split**, dan **Set**. De 6e generatie verliest de
  IR-afstandsbediening zolang RS-232C aan staat; de 8e generatie (LX508) hoefde
  niets en hield IR. De 4280XD werkte out-of-the-box.
- **Baudrate** — op veel modellen kiesbaar in het integrator-menu; deze
  integratie staat vast op 9600 8N1.
- **ID** — `**`, gelijk bij consumer en Elite.
- **Functieverschillen** — aantal inputs (5 tot 8), AV-selectie (oudere modellen
  hebben geen Pure `S06` of Optimum `S10`), `SZM S06/S07` alleen op nieuwer, PiP/MST
  niet op elk model, volume alleen met speakers. Wat een model niet kent
  antwoordt `ERR` of doet niets.
- **Liveness-poll** — de integratie pollt `MST`; een model zonder PiP antwoordt
  naar verwachting `ERR`, en dat telt als antwoord.
- **Kabel** — straight (pass-through), geen null-modem.

## Installatie

Zoek in HACS onder *Integrations* naar **Pioneer PDP RS-232** en installeer.
Verschijnt hij daar nog niet, voeg dan `horve000/ha-pioneer-pdp-rs232` toe als
custom repository (categorie *Integration*) tot hij in de standaardlijst staat.
Handmatig: kopieer `custom_components/pioneer_pdp_rs232/` naar
`config/custom_components/`.

Daarna is een **volledige herstart van Home Assistant** nodig; integration-code
kent geen reload.

Ga naar **Instellingen → Apparaten & diensten → Integratie toevoegen →
Pioneer PDP RS-232** en kies de seriële poort (bijv. `RS-232 Port 2` van de
AUX-2).

## Entities

| Entity | Type | Wat |
| --- | --- | --- |
| `media_player.pdp_4280xd` | media_player (tv) | aan/uit, volume, mute, bron |
| `select.pdp_4280xd_picture_mode` | select | beeldmodus (Pioneer AV selection) |
| `select.pdp_4280xd_pip` | select | PiP / multi-window (uit, split-screen, PiP in een hoek) |
| `select.pdp_4280xd_screen_size` | select | beeldformaat (4:3 / Full / Zoom / Cinema / Wide) |
| `button.pdp_4280xd_pip_swap` | button | hoofd- en subbeeld wisselen |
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

De service is **alleen voor administrators**: via deze actie zijn ook de service-
en factory-commando's uit de servicemanual bereikbaar, dus een gewone gebruiker
mag ze niet kunnen sturen. Het commando moet 1–32 printbare ASCII-tekens zijn
zonder framing; STX, ETX en andere controltekens worden geweigerd zodat één
aanroep geen tweede frame kan meesturen.

## Ingangsmapping

De protocoltabel nummert `S01`-`S07` plus `S08` = PC; welke `INPS0x` bij welke
fysieke ingang van de 4280XD hoort, blijkt uit de praktijk (werkt op dit
toestel). De integratie toont `INPUT 1` … `INPUT 7` en `PC`.

## Aan/uit-sync

Het protocol heeft geen power-statusvraag. Wel geldt: de tv antwoordt alleen op
statusframes zolang hij wakker is — in standby komt er niets terug. Daarop pollt
de integratie `MST` (dat geeft `XXX` en tekent géén OSD; `INP` liet elke 15 s de
input-banner zien):

- elke **15 s** zolang hij aan staat → afzetten met de AB is binnen ~30 s zichtbaar;
- elke **120 s** zolang hij uit staat → aanzetten met de AB wordt ook opgemerkt.

Bij het opstarten wordt bewust niets gestuurd; de laatste stand komt uit HA's
opgeslagen state.

## PiP (multi-window)

`select.pdp_4280xd_pip` kiest de stand (`MSTS00`–`MSTS05`: één scherm,
split-screen of PiP in een van de vier hoeken) en
`button.pdp_4280xd_pip_swap` wisselt hoofd- en subbeeld (`MSTS08`).

Beperkingen zoals gemeten op een PDP-4280XD:

- **De sub-bron is niet via RS-232 te kiezen.** Pioneer's industriële
  sub-input-commando `SSIS01`–`SSIS07` wordt met `ERR` beantwoord, en de
  consumenten-commando lijst uit 2007 kent helemaal geen sub-ingang. Kies de
  sub-bron één keer op de tv zelf (SUB INPUT-toets of het multi-screen-menu);
  de tv onthoudt die keuze.
- `MST` (de statusvraag) wordt met `XXX` beantwoord, dus de select kent de stand
  alleen uit de echo van een commando dat Home Assistant zelf stuurde. Een
  wijziging via de AB, of PiP dat vervalt door een ingangskeuze, wordt niet
  opgehaald.

## Bronnen

- Pioneer RS-232C commandolijst 2007 plasma's (o.a. PRO-1150HD, juni 2007)
- Service manual PDP-4280XA/4280XD/428XD (alleen service/factory-commando's)

## Credits

De opzet van deze integratie is afgeleid van
[`cods4/ha-pioneer-rs232`](https://github.com/cods4/ha-pioneer-rs232)
(MIT, Copyright (c) 2026 cods4): de config flow, de service-registratie en de
structuur van de seriële driver volgen dat project. Het protocol zelf is
Pioneer's RS-232C-commandoset voor de plasma's uit 2007 en is daar niet uit
overgenomen.

Zie [LICENSE](LICENSE); die bevat zowel de originele MIT-notitie als die van
deze fork.
