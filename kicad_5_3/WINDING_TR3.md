# TR3 for the 5.3 board (DAB transformer, EC42/15)

Everything in `kicad_next/WINDING_GUIDE.md` section 2 stays: 20 : 21 turns, litz, pins, Lsc 41 µH, gap about 0.83 mm, tests. This page only changes the insulation.
A transformer built to this page also fits 5.2, so one version is enough. TR1 is wound as in the guide, without changes.

## What changes and why

With the totem-pole PFC primary GND lies 400 V below earth for a whole half cycle (`simulation/pfc_fc/working_voltage.py`, 400 V bus, isolated side earthed):

| Bare metal against the primary and the core | 5.2 | 5.3 | creepage 5.3 (reinforced) |
|---|---|---|---|
| pin 13, switch node | 410 Vrms / 778 Vpk | 502 / 820 | 10.0 mm |
| pin 11, 210 V | 352 / 568 | 456 / 610 | 9.1 mm |
| pin 16, beside ISO_GND | 318 / 400 | 283 / 400 | 5.7 mm |
| **420V pads of C16, C89, C90 beside TR3** | 551 / 778 | **651 / 820** | **13.0 mm** |

- For the pins the 11.1 mm of the guide are still enough. No pin of TR3 carries 420V.
- **The 420V pads were not considered in the guide.** They stand 2.4–3.1 mm from the core seen from above (C90 1 mm from the bobbin base). Through air there are about 6 mm (core underside about 9 mm above the
  board in the 3D model), enough for the 4.0 mm. The path over the bobbin to the core is probably shorter than 13 mm. This is the same on 5.2, where 11.1 mm apply.
- Peak at the 440 V trip of the PFC: 860 V. Partial-discharge test: 1.5 × 860 = **1.3 kVpk** instead of 1.2 kVpk.
- Clearance stays 4.0 mm and the hipot test 3 kV rms: both follow from the 2500 V mains transient.

## 1. Secondary wire

The jacket of the wire is the reinforced insulation inside the transformer. Order text:

> Litz 135 × 0.071 mm, reinforced insulation to IEC 62368-1 Annex J (IEC 61558-1 Annex K as well if possible), outer diameter 1.6 mm at most, 155 °C or better, rated for at least 1000 Vrms / 1414 Vpk,
> square wave 140 kHz. Please state the partial-discharge extinction voltage (needed: 1.3 kVpk) and the highest frequency.

- Elektrisola EFOLIT is listed with 1000 Vrms / 1414 Vpk and up to 500 kHz: enough for 527 Vrms / 860 Vpk. No partial-discharge figure is published, so ask.
- About 2 m per transformer (1.5 m on the bobbin plus the ends).

## 2. Cover the secondary half of the core (new, always)

The core counts as primary. Instead of measuring whether the path is long enough, insulate the core half on the side of pins 9–16, **before** the bobbin goes on:

1. Clean the half, round sharp edges lightly (**not the ground faces**).
2. Polyester tape 25 µm, **three layers**, each one closed, seams at different places, no wrinkles, on:
   - the end plate, all sides, also the one towards the winding;
   - both outer legs, all sides, up to 1 mm before the ground face;
   - the round centre leg, the first 10 mm from the end plate.
3. No tape on the ground faces: it would change the gap.
4. Slide the bobbin on without force. There are only about 0.25 mm per side between flange and outer legs, and three layers take about 0.17 mm. If the tape moves or tears, start again.

Bare core then begins about 19 mm from the pin row, and 13 mm along the surface are kept from every pin and pad.
Tape on the centre leg: this needs a bobbin tube with 15.6 mm inside; measure it first. If it does not fit, leave the leg bare and measure the path from the pins and from the bobbin base over the flange into the tube: 13.0 mm.

## 3. Assembly

- **No metal clamp or spring over both core halves.** It would carry the primary potential over the cover. Hold the core with polyester tape or a plastic strap.
- Strip the jacket only over the wrap at pins 11 and 13, wraps at most 3 mm above the base. The jacket must reach the wrap undamaged.
- Pins 1 and 16 stay without wire. Cut pins 2, 3, 5, 7–10, 12, 14, 15 flush.
- Nothing metallic (screw, bracket, thermocouple) on the core: treat it as live primary. 4.2 mm to the chassis and its lid.

## 4. Tests

| Test | Every part | First samples |
|---|---|---|
| Primary pins + core → pins 11, 13, 16: 3 kV rms 1 min or 4.2 kV DC | x | x |
| Partial discharge, same connection, 50 Hz: extinction at **1.3 kVpk** or more | | x |
| Lsc, Lm, turns, resistance as in the guide, after the cover is on | x | x |
| Pin wraps (11, 13, 16) to the core through air: 4.0 mm or more | | x |

For the hipot test put a foil on the uncovered half of the core to connect it, and short each winding.

## Not verified

- Dimensions of the bobbin (tube inside, base, height of the core over the board) come from the drawing or are assumed. Check with the calipers before taping.
- Table values of IEC 62368-1 / 60664-1 are quoted second-hand (see the README of 5.2), also for tape above 30 kHz. A test house has to confirm them if the supply is ever certified.
