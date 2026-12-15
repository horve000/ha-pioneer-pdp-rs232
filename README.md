# Pioneer PDP RS-232 (Home Assistant)

Custom integration to control a Pioneer plasma TV from the 2007 range
(PDP-4280XD / PDP-428XD) over its RS-232C port. Modelled on
[`cods4/ha-pioneer-rs232`](https://github.com/cods4/ha-pioneer-rs232) and built
on the same async serial layer (`serialx`), so a local serial port and an
ESPHome serial proxy both work — for example **RS-232 Port 2** on a
Home Assistant Connect AUX-2.

[<img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.">](https://my.home-assistant.io/redirect/hacs_repository/?owner=horve000&repository=ha-pioneer-pdp-rs232&category=integration)

_Dutch documentation: [README.nl.md](README.nl.md)_

## Protocol

Pioneer plasmas of this generation use their own frame:

```
STX (0x02) + "**" + command (3) [+ parameter (3)] + ETX (0x03)
```

`**` is the consumer-model ID. The TV answers with a similarly framed echo or
status value (for example `INPS01`), `XXX` when the command cannot be handled in
the current state, and `ERR` for an unknown command.

| Function | Command |
| --- | --- |
| Power on / standby | `PON` / `POF` |
| Volume status / absolute | `VOL` / `VOLxxx` (000-060) |
| Volume step | `VOLUPx` / `VOLDWx`, `VOLUP0`/`VOLDW0` (=10), `VOLUPF`/`VOLDWF` (max/min) |
| Audio mute | `AMTS01` (on) / `AMTS00` (off), status: `AMT` |
| Input | `INPS01` … `INPS08`, status: `INP` |
| Picture mode (AV selection) | `AVSS01` … `AVSS10`, status: `AVS` |
| Screen size | `SZMS01` … `SZMS05`, status: `SZM` |
| Multi-window (PiP) | `MSTS00` … `MSTS05`, `MSTS08` (swap), status: `MST` |

Serial: **9600 8N1**, no handshake, straight (pass-through) cable.

Every command the panel understands — including the service commands from the
service manual — is documented in [docs/rs232-commands.md](docs/rs232-commands.md),
with descriptions and the `send_command` syntax.

## Compatibility

The protocol is shared by Pioneer **plasma** displays of roughly 2005–2009
(6th to 9th generation), including KURO and the professional/Elite screens.
Only a PDP-4280XD has been tested; the rest is based on Pioneer's protocol
documentation and service manuals.

| Series | Models | Works |
| --- | --- | --- |
| 8th gen (2007) | PDP-4280XA / 4280XD / 428XD, PDP-5080XD / 508XD, PDP-LX508D / LX508A, LX608 | tested on 4280XD |
| 6th gen (2005) | PDP-4360XD / 436XD, PDP-5060XD / 506XD, PDP-436 / 506 | same command set, RS-232C off by default |
| 7th gen (2006) | PDP-4270XD / 427XA / 427XD, PDP-5070XD / 507XD | same command set |
| 9th gen KURO (2008–09) | PDP-LX5090 / LX5090H / LX6090 / LX6090H, LX509A / LX609A / C509A, KRP-500A / 600A (via KRP-M01), KRP-500M / 600M, PRO-101FD / 141FD | same command set |
| Professional / Elite | PRO-810HD / 1010HD, PRO-111FD / 151FD, PDP-4345HD | same protocol; no volume / PiP where the screen has none |
| **LCD KRL** | **KRL-32V / KRL-37V / KRL-46V** | **no** — different command set (`POWR0`, `INP1`, `AVMD0`, `VOLM*`) |
| Before ~2004 | 3rd gen, PDP-502MX / 503CMX and similar | not guaranteed; some use `IN1`… instead of `INPS01` |

Things to check on another model:

- **RS-232C mode** — many sets ship in SR+ mode or with `RS232C: OFF`
  (factory default). Enable it in the *Integrator menu* (**Menu + Power**
  within 3 s) or with the remote in standby: hold **Volume Up** 3–10 s, then
  **Split**, then **Set**. The 6th generation loses its IR remote while RS-232C
  is on; the 8th generation (LX508) needed no change and kept IR. The 4280XD
  worked out of the box.
- **Baud rate** — selectable in the integrator menu on many models; this
  integration is fixed at 9600 8N1.
- **ID** — `**`, the same on consumer and Elite models.
- **Feature differences** — number of inputs (5 to 8), AV selection entries
  (older sets have no Pure `S06` or Optimum `S10`), `SZM S06/S07` on newer
  models only, PiP/MST not on every set, volume only where there are speakers.
  Options a model does not know answer `ERR` or do nothing.
- **Liveness poll** — the integration polls `MST`; a model without PiP is
  expected to answer `ERR`, which still counts as a reply.
- **Cable** — straight (pass-through), not null-modem.

## Installation

In HACS, search for **Pioneer PDP RS-232** under *Integrations* and install it.
If it does not appear yet, add `horve000/ha-pioneer-pdp-rs232` as a custom
repository (category *Integration*) until it is in the default list. Manually:
copy `custom_components/pioneer_pdp_rs232/` into `config/custom_components/`.

A **full Home Assistant restart** is required afterwards; integration code has no
reload.

Then go to **Settings → Devices & services → Add integration → Pioneer PDP
RS-232** and pick the serial port (for example `RS-232 Port 2` of the AUX-2).

## Entities

| Entity | Type | Description |
| --- | --- | --- |
| `media_player.pdp_4280xd` | media_player (tv) | power, volume, mute, source |
| `select.pdp_4280xd_picture_mode` | select | picture mode (Pioneer AV selection) |
| `select.pdp_4280xd_pip` | select | PiP / multi-window (off, split screen, PiP in a corner) |
| `select.pdp_4280xd_screen_size` | select | screen size (4:3 / Full / Zoom / Cinema / Wide) |
| `button.pdp_4280xd_pip_swap` | button | swap the PiP main and sub picture |
| `sensor.pdp_4280xd_last_response` | sensor (diagnostic) | last received frame |

## Action

```yaml
action: pioneer_pdp_rs232.send_command
target:
  entity_id: media_player.pdp_4280xd
data:
  command: "VOL"      # without framing
  timeout: 1.0
response_variable: result
```

`result` looks like `{"command": "VOL", "replies": ["VOL030"]}`. Useful for
testing commands the integration does not expose.

The action is **admin only**: the service manual's service and factory commands
are reachable through it, so a normal user must not be able to send them. The
command must be 1–32 printable ASCII characters without framing; STX, ETX and
other control characters are rejected so one call cannot carry a second frame.

## Input mapping

The protocol numbers inputs `S01`-`S07` plus `S08` = PC. Which `INPS0x` belongs
to which physical input on the 4280XD follows from the device itself (verified on
this model); the integration exposes them as `INPUT 1` … `INPUT 7` and `PC`.

## Power sync

The protocol has no power-status query. What it does have: the TV only answers
status frames while it is awake — in standby nothing comes back. The integration
polls `MST` on that basis (it answers `XXX` and draws no OSD; `INP` flashed the
input banner every 15 s):

- every **15 s** while on → turning it off with the remote shows up within ~30 s;
- every **120 s** while off → turning it on with the remote is noticed as well.

Nothing is sent on startup; the last known state is restored from Home
Assistant's saved state.

## PiP (multi-window)

`select.pdp_4280xd_pip` picks the mode (`MSTS00`–`MSTS05`, i.e. single screen,
split screen or PiP in one of the four corners) and
`button.pdp_4280xd_pip_swap` swaps the main and sub picture (`MSTS08`).

Limitations measured on a PDP-4280XD:

- **The sub-picture source cannot be set over RS-232.** Pioneer's industrial
  sub-input command `SSIS01`–`SSIS07` is answered with `ERR`, and the 2007
  consumer command list has no sub-input command at all. Choose the sub source
  once on the TV itself (SUB INPUT key or the multi-screen menu); the TV
  remembers it.
- `MST` (the status query) is answered with `XXX`, so the select only knows the
  mode from the echo of a command sent from Home Assistant. A change made with
  the remote, or PiP being cancelled by an input change, is not picked up.

## Sources

- Pioneer RS-232C command list for the 2007 plasma range (e.g. PRO-1150HD, June 2007)
- PDP-4280XA/4280XD/428XD service manual (service/factory commands only)

## Credits

The structure of this integration is derived from
[`cods4/ha-pioneer-rs232`](https://github.com/cods4/ha-pioneer-rs232)
(MIT, Copyright (c) 2026 cods4): the config flow, the service registration and
the layout of the serial driver follow that project. The protocol itself is
Pioneer's RS-232C command set for the 2007 plasmas and was not taken from there.

See [LICENSE](LICENSE), which carries both the original MIT notice and the one
for this fork.
