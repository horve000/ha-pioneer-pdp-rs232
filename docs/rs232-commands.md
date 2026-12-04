# RS-232C command reference

Every command the panel understands, with a short description, taken from the
Pioneer service manual for the PDP-4280XA / PDP-4280XD / PDP-428XD
(section **9.2, List of RS-232C commands**, pages 142–148).

Most of these are service commands. The ones a normal user needs — power,
input, volume, picture, screen size, PiP, OSD — are the block marked **MTB** in
the manual's *Active U-com* columns. Those work on a stock TV, without entering
factory mode; the remainder is for panel alignment and diagnostics.

> [!WARNING]
> Only the commands the integration itself uses have been tested on a real
> PDP-428XD. Everything outside that set — including the everyday commands
> further down, and the whole service list — comes straight from the manual and
> is **untested**. Treat those as documentation of what the chassis *should*
> accept: some will return `ERR` or `XXX`, some do nothing, and a wrong value on
> a service command can leave the picture misadjusted. Test one command at a
> time and note the reply.

---

## How to use

All commands go through the `pioneer_pdp_rs232.send_command` action. Pass the
command **without** the framing — the integration adds `STX` and `ETX` itself.

```yaml
action: pioneer_pdp_rs232.send_command
target:
  entity_id: media_player.woonkamer_pdp_4280xd
data:
  command: "MSTS02"        # PiP, bottom right
```

Optional `timeout` (default `1.0`) is how long the action waits for a reply:

```yaml
action: pioneer_pdp_rs232.send_command
target:
  entity_id: media_player.woonkamer_pdp_4280xd
data:
  command: "QS1"
  timeout: 2.0
```

The action **returns** the reply frames, so you can read them in
*Developer tools → Actions* or store them in an automation:

```yaml
- action: pioneer_pdp_rs232.send_command
  target:
    entity_id: media_player.woonkamer_pdp_4280xd
  data:
    command: "VOL"
  response_variable: reply
- action: persistent_notification.create
  data:
    message: "{{ reply.replies }}"
```

`response_variable` holds:

```json
{ "command": "VOL", "replies": ["VOL030"] }
```

### Wire format

```
STX (0x02) + "**" + command + [parameter] + ETX (0x03)
```

9600 baud, 8 data bits, no parity, 1 stop bit, no handshake, straight cable.

### Replies

| Reply | Meaning |
| --- | --- |
| `<CMD><param>` | Echo / current value, e.g. `INPS01`, `VOL030`, `MSTS02` |
| `XXX` | Command is valid but the TV cannot execute it right now |
| `ERR` | Unknown or unsupported command on this model |
| *(nothing)* | Accepted silently (most pure actions, e.g. `PON`) |

A command **without** a parameter is a query and returns the current value;
a command **with** a parameter sets it. That is why the integration polls
`MST` for liveness: it answers `XXX` and draws nothing on screen, unlike `INP`
which flashes the input banner.

### Parameters

A parameter is always three characters: `S00`–`S99` for a selection, or
`000`–`999` for a numeric value. Some commands use `UP***` / `DW***` to step an
adjustment up or down.

---

## Everyday commands

These are the ones the integration itself uses, plus the user-level extras from
the manual. The integration's own commands are tested on a PDP-428XD; the extras
are not — see the warning at the top.

### Power

| Command | Does |
| --- | --- |
| `PON` | Power on (from standby) |
| `POF` | Standby |

### Input

| Command | Does |
| --- | --- |
| `INPS01` … `INPS08` | Select input 1–8 (`S08` = PC). The manual lists `S01`–`S06`; this unit accepts up to `S08` |
| `INP` | Query current input (**flashes the input banner** — avoid in polls) |

### Volume and audio

| Command | Does |
| --- | --- |
| `VOL***` | Absolute volume, `000`–`060` |
| `VOLUPx` / `VOLDWx` | Step up/down, `x` = 1–9. `VOLUP0`/`VOLDW0` = 10, `VOLUPF`/`VOLDWF` = max/min |
| `VOL` | Query volume |
| `AMTS01` / `AMTS00` | Audio mute on / off |
| `AMT` | Query mute state |

### Picture

| Command | Does |
| --- | --- |
| `AVSS01` | Standard |
| `AVSS02` | Dynamic |
| `AVSS03` | Movie |
| `AVSS04` | Game |
| `AVSS06` | Pure |
| `AVSS07` | User |
| `AVSS08` | ISF Day |
| `AVSS09` | ISF Night |
| `AVSS10` | Optimum |
| `AVS` | Query picture mode |
| `PUC S00`–`S03` | Pure cinema: off / standard / advance / smooth |
| `BRT***`, `CNT***` | User brightness / contrast (`000`–`999`, applied to the current AV mode) |
| `BHI***`, `BLW***` | User white balance, blue highlight / low light |
| `GHI***`, `GLW***` | User white balance, green highlight / low light |
| `RHI***`, `RLW***` | User white balance, red highlight / low light |

### Screen size (aspect)

| Command | Does |
| --- | --- |
| `SZMS00` | Dot by dot |
| `SZMS01` | 4:3 |
| `SZMS02` | Full |
| `SZMS03` | Zoom |
| `SZMS04` | Cinema |
| `SZMS05` | Wide |
| `SZMS06` | Full 14:9 |
| `SZMS07` | Cinema 14:9 |
| `SZM` | Query screen size |

The integration exposes `S01`–`S05`; the other three go through `send_command`.

### Multi-window / PiP

| Command | Does |
| --- | --- |
| `MSTS00` | Single screen |
| `MSTS01` | Side by side (main normal size) |
| `MSTS02` | PiP, right down |
| `MSTS03` | PiP, right up |
| `MSTS04` | PiP, left up |
| `MSTS05` | PiP, left down |
| `MSTS08` | Swap main and sub picture |
| `MST` | Query mode |

### OSD and menu

| Command | Does |
| --- | --- |
| `OSDS00` / `OSDS01` | On-screen display off / on |
| `RMC Sxx` | Remote-control key code. Not in the service list and **not verified** — the driver supports it, but the key numbering for this chassis is undocumented |

> **Limitation:** the PiP *sub-source* cannot be changed over RS-232. `SSI` and
> `SSIS01`–`SSIS05` all return `ERR` on a PDP-428XD.

---

## Status queries

Untested, but useful for troubleshooting; they should each return a reply frame.

| Command | Returns |
| --- | --- |
| `QS1` | Full unit data — panel size, generation, destination, firmware versions (89 bytes) |
| `QSE` | Unit data / software version common to all models |
| `QS2` | Unit status, such as temperature |
| `QS3` | Per-panel information output |
| `QSD` | Shutdown data |
| `QSI` | Data related to the incoming signal |
| `QSP` | Software sub-version of the panel microcomputer |
| `QMT` | MTB-side temperature and fan speed |
| `QNG` | MTB-side shutdown information |
| `QPM` | Pulse-meter data |
| `QPW` | Panel white-balance adjustment values |
| `QPD` | Power-down point log |
| `QAJ` | Various adjustment values |

`QS1` and `QSE` only answer a few seconds after the TV wakes; query them too
early and you get an empty reply.

---

## Full command list (service manual §9.2)

Everything else is panel alignment, diagnostics or factory control, and none of
it has been tested here. Sending these on a stock TV usually returns `XXX` or
does nothing, and a wrong value can leave the picture badly adjusted — some
entries are marked **service only** for that reason. They are listed for
completeness, not as a recommendation.

`***` = a three-digit value, `S**` = a two-digit selection, `UP*`/`DW*` = step an
adjustment up/down.

### A

| Command | Function |
| --- | --- |
| `ABL***` | Upper limit of power (service only) |
| `AMTS00` / `AMTS01` | Audio mute off / on |
| `AP0**`, `AP1**` | ADDRESS L1/L2 and L3/L4 setting (service only) |
| `APN***` | 1 V average pulse number (service only) |
| `APWS00`–`S03` | APL interlocked function off / on, and white-balance / gamma variants (service only) |

### B

| Command | Function |
| --- | --- |
| `BCP` | Copy backup data in the EEPROM (service only) |
| `BHI***` | User white balance: blue highlight |
| `BLW***` | User white balance: blue low light |
| `BRT***` | User brightness |
| `BSMS00` / `S01` | After-image / burn-in safe mode off / on |

### C

| Command | Function |
| --- | --- |
| `CBU` | Clear backup data of the EEPROM (service only) |
| `CHM` | Clear hour-meter data (service only) |
| `CHNFWD` / `CHNREV` | Tuner preset channel one step forward / reverse |
| `CNT***` | User contrast |
| `CMT` | Clear maximum-temperature data (service only) |
| `CPC` | Clear power-on count (service only) |
| `CPD` | Clear power-down history (service only) |
| `CPM` | Clear pulse-meter data (service only) |
| `CSD` | Clear shutdown history (service only) |

### D

| Command | Function |
| --- | --- |
| `DIZS00`–`S03` | Dither / L-dither and noise, four combinations |
| `DRVS00` / `S01` | Panel drive power off / on |
| `DW***` | Subtract a value from the current adjustment |

### F

| Command | Function |
| --- | --- |
| `FAJ` | Flag: DIGITAL assy adjustment completed |
| `FAN` | Factory mode off |
| `FAY` | Factory mode on |
| `FST` | Reset MTB-side memory settings to shipment state (service only) |

### G

| Command | Function |
| --- | --- |
| `GHI***` | User white balance: green highlight |
| `GLW***` | User white balance: green low light |

### I

| Command | Function |
| --- | --- |
| `INA***` | Switch terrestrial analogue channel |
| `INC***` | Switch terrestrial digital channel |
| `INH` | Switch to HomeGallery |
| `INPS01`–`S08` | Input switch |

### M

| Command | Function |
| --- | --- |
| `MKCS00`–`S17` | Panel mask / test pattern indication (service only) |
| `MKSS00`–`S75` | Mask, ramp, window, checker and raster patterns (service only) |
| `MSTS00`–`S05`, `S08` | Multi-window modes and swap |

### N

| Command | Function |
| --- | --- |
| `NGPS00` / `S01` | Negative/positive inversion off / on (service only) |

### O

| Command | Function |
| --- | --- |
| `OSDS00` / `S01` | OSD setting off / on |

### P

| Command | Function |
| --- | --- |
| `PAV` | Interlock panel functions with AV selection (service only) |
| `PBH***`, `PBL***` | Panel white balance, blue highlight / low light (service only) |
| `PGH***`, `PGL***` | Panel white balance, green highlight / low light (service only) |
| `PRH***`, `PRL***` | Panel white balance, red highlight / low light (service only) |
| `PDMS00` / `S01` | Stop / allow PD signal to the power supply — the latter powers the set down |
| `PFLS00`–`S02` | Peripheral luminance correction off / fixed / APL-interlocked |
| `PESS00`–`S02` | Panel power consumption: off / energy saving 1 / energy saving 2 |
| `PFN` / `PFY` | Factory mode off / on |
| `PFS` | Shipment setup (service only) |
| `PGB`, `PGG`, `PGR` | Independent gamma for blue / green / red (service only) |
| `PMTS00` / `S01` | Cancel panel muting / mute the panel |
| `PKDS00` / `S01` | Peak luminance detection off / on |
| `PKLS**` | Panel brightness setting (service only) |
| `POF` / `PON` | Power off / on |
| `PPTS00` / `S01` | Panel protection off / on |
| `PUCS00`–`S03` | Pure cinema off / standard / advance / smooth |

### Q

See [Status queries](#status-queries) above for `QAJ`, `QMT`, `QNG`, `QPD`,
`QPM`, `QPW`, `QS1`, `QS2`, `QS3`, `QSD`, `QSE`, `QSI`, `QSP`.

### R

| Command | Function |
| --- | --- |
| `RBL**`, `RGL**`, `RRL**` | Blue / green / red level for panel degradation correction (service only) |
| `RHI***` | User white balance: red highlight |
| `RLW***` | User white balance: red low light |
| `RLS**` | Room-light sensor operation at the panel side |
| `R1K***`, `R2K***` | RESET1ST / RESET2ND_KSB adjustment (service only) |

### S

| Command | Function |
| --- | --- |
| `SDMS00` / `S01` | Shutdown enabled / prohibited (service only) |
| `SFRS01`–`S08` | AM radio noise countermeasures, patterns 1–8 (service only) |
| `SKMS00`–`S08` | Streaking correction off / modes 1–8 (service only) |
| `SMCS01` / `S02` | Smooth clear drive off / on (service only) |
| `SML***` | Side mask level (service only) |
| `SMMS**` | Effective area during streaking correction (service only) |
| `SN0***`–`SN4***` | Panel serial number, five parts (service only) |
| `SQMS01` / `S02` | VIDEO / PC sequence setting (service only) |
| `SSMS01` / `S02` | SSCG off / on (service only) |
| `SZMS00`–`S07` | Screen size, see [Screen size](#screen-size-aspect) |

### T

| Command | Function |
| --- | --- |
| `THSS00` / `S01` | Theater port interlock off / on |

### U

| Command | Function |
| --- | --- |
| `UAJ` | Flag: DIGITAL assy adjustment *not* adjusted |
| `UP***` | Add a value to the current adjustment |

### V

| Command | Function |
| --- | --- |
| `VFQS01`–`S26` | Mask-mode frequency (48/50/60/72/75 Hz, PC-60, non-standard variants) (service only) |
| `VOL***`, `VOLUPx`, `VOLDWx` | Volume, see [Volume and audio](#volume-and-audio) |
| `VOF***`, `VRP***`, `VSU***` | Reference values for Vofs, Vrst-p and Vsus voltage (service only) |
| `VX1***`, `VX2***` | Vxpofs1 / Vxpofs2 reference (service only) |
| `VY1***`, `VY3***`, `VY4***` | Vyknofs1-2 / 3 / 4 reference (service only) |

### W

| Command | Function |
| --- | --- |
| `WBIS00` / `S01` | Panel white-balance standard output mode off / on (service only) |

### X

| Command | Function |
| --- | --- |
| `X1B***`, `X3B***`, `XSB***` | XSUS_1ST_B, XSUS_3RD_B and XSUS_B adjustment (service only) |

### Y

| Command | Function |
| --- | --- |
| `Y1K***`, `Y1Z***` | YSTL_1SF_KSB / _HZ adjustment (service only) |
| `Y2B***` | YSUS_2ND_B adjustment (service only) |
| `Y2K***`, `Y2Z***` | YSTL_2SF_KSB / _HZ adjustment (service only) |
| `YNK***`, `YNZ***` | YSTL_FMR_KSB / _HZ adjustment (service only) |
| `YTK***`, `YTZ***` | YSTL_KSB / _HZ adjustment (service only) |
| `YSB***` | Y-SUS-B adjustment (service only) |

### Z

| Command | Function |
| --- | --- |
| `ZME` | Initialise video EEPROM data (service only, destructive) |
| `ZPR` | Initialise setting data that has no adjustment command (service only, destructive) |

---

## Notes

- The manual's *Active U-com* columns (`MDU` / `MTB`) name the microcomputer
  that executes a command: `MDU` is the panel/display side, `MTB` the
  terminal/input side. The `MTB` rows are the input, AV and status functions,
  which is why they are the usable ones here.
- Section 9.2 opens with the warning that these commands are intended for
  Service Factory mode. The commands the integration uses do work in normal
  operation; the rest has not been tested and the `service only` rows almost
  certainly do not.
- `AVS` is not in the service list at all but is part of Pioneer's standard
  serial control set and does work on this chassis. `RMC` is not in the list
  either and has not been verified.
- Settings that carry a `Last Memory` mark in the manual survive a power cycle;
  the rest reset at standby.

Source: Pioneer service manual PDP-4280XA / PDP-4280XD / PDP-428XD,
section 9.2 "List of RS-232C commands" (pp. 142–148).
