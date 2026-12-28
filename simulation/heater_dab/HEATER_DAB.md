# Heater supply as a dual active bridge (TR2, EF25)

Half bridge on 400 V, TR2 with one 2 T secondary half (64 : 2), full bridge on the 6.3 V side. hVHDL_ode switching
model (`generic_rk5`), output regulated by the phase shift. Simulation only, nothing measured except the 60 µH (owner).

    python3 simulation/heater_dab/run_heater_dab.py [study ...]   # one simulation at a time, 163 MB
    python3 simulation/heater_dab/check_ngspice.py                # needs out/load.csv
    python3 simulation/heater_dab/plot_heater_dab.py              # needs all studies

![results](heater_dab.png)

## Frequency for 15 A (60 µH shorted, 320 µH open, 400 V, 6.4 V)

| phase between the bridge voltages | frequency |
|---|---|
| 13.5° | 200 kHz |
| 20° | about 295 kHz |
| 25° | about 355 kHz |
| 30° | about 415 kHz |

- At 300 kHz: 19–22° over 380–420 V and 6.3–6.5 V. 50 / 70 µH instead of 60 µH: 16.7° / 25.0°.
- The gate command must lead by more, because the primary node needs about 170 ns to reach mid-bus with
  IPD60R280P7S: 39° commanded for 20.6° at 300 kHz (31° with a 600 mΩ FET).
- With 320 / 60 µH the inductance that sets the power is 66.6 µH (T model, 60 µH / k).

## Light load decides the design

Simulated loss, W, best of 200 / 250 ns dead time (hard-switching share in brackets):

| primary FET, Lm, frequency | 0 A | 5 A | 15 A |
|---|---|---|---|
| IPD60R280P7S, 320 µH, 150 kHz | 2.6 (0.7) | 2.7 (0.2) | 5.9 (0.1) |
| IPD60R280P7S, 320 µH, 200 kHz | 7.4 (6.1) | 3.2 (1.3) | 5.3 (0.1) |
| IPD60R280P7S, 320 µH, 300 kHz | **17.6 (16.7)** | 9.7 (8.2) | 5.3 (0.3) |
| IPD60R600P7S, 320 µH, 200 kHz | 1.9 (0.6) | 2.1 (0.1) | 5.4 (0) |
| IPD60R600P7S, 320 µH, 300 kHz | 5.3 (4.4) | 2.2 (0.6) | 5.3 (0) |
| IPD60R600P7S, 160 µH, 300 kHz | 2.4 (0) | 3.1 (0) | 7.5 (0) |

A longer dead time is not always better: once the current has reversed, the node swings back (light load, > 250 ns).

## Magnetizing inductance for soft switching at 0 A

L is the open-circuit primary inductance as measured with an LCR meter. Limit: at most 20 V left at turn-on. It
scales as 1/f. Studies `lm280`, `lm600`, `lmcorner`, `lmload`; 64 T, 200 kHz:

| primary FET, dead time | 400 V, 6.4 V | 380 V, 6.5 V (worst corner) |
|---|---|---|
| IPD60R280P7S, 250 ns | 200 uH | 160 uH |
| IPD60R600P7S, 200 ns | 270 uH | 190 uH |

- A low bus is worst because the secondary bridge then carries most of the magnetizing current. At 420 V / 6.3 V every
  value tried switches softly.
- Fewer primary turns move that current to the primary. **60 T with the gap that gives 270 uH at 64 T** (237 uH;
  leakage scaled to 52.7 uH) is soft in all corners at 0, 2 and 15 A (14 V left at 380 V / 6.5 V, 0 A) with 0.9 W at
  0 A and 4.7 W at 15 A. 64 T / 190 uH: 3.0 and 7.6 W. 62 T / 253 uH is not soft at 380 V / 6.5 V.
- Spacer from `../llc/out/lm_cal.json` (64 T, model): 320 uH 0.84 mm, 270 uH about 1.1 mm, 204 uH 2.0 mm.

### Check with the Infineon FET models (ngspice, 2026-12-28)

`fet_models.py`, `spice_vendor.py`: level-1 models at 100 C, gate networks, 200 kHz, phase solved for the load.
`models/` is not committed: IFX_P7_600V.lib and OptiMOS5_40V_Spice.lib from the Infineon "600V CoolMOS P7" and
"OptiMOS 40V" SPICE packages. Vds left at turn-on, worse / better switch:

| 0 A case | limit from the table above | about 10 % lower L |
|---|---|---|
| 60 T, IPD60R600P7S, 380 V / 6.5 V | 237 uH: 20 / 16 V, 2.0 W | **215 uH: 12 / 10 V, 3.1 W** |
| 64 T, IPD60R600P7S, 380 V / 6.5 V | 190 uH: 43 / 19 V, 5.4 W | **170 uH: 12 / 10 V, 7.1 W** |
| 64 T, IPD60R600P7S, 400 V / 6.4 V | 270 uH: 75 / 20 V, 1.8 W | 240 uH: 15 / 12 V, 3.0 W |
| 64 T, IPD60R280P7S, 250 ns, 380 V / 6.5 V | 160 uH: 98 / 21 V, 7.2 W | **140 uH: 13 / 12 V, 9.5 W** |

**Use the right-hand column**; the hVHDL_ode limits have no margin. 320 uH (64 T, 400 V, 0.7 A): 293 / 196 V, hard.
60 T / 237 uH at 400 V: 0 V and 1.6 W at 0 A, 0 V and 6.0 W at 15 A (hVHDL_ode: 0.9 and 4.7 W).

- Models against the assumptions: Co(tr) 149 / 281 pF, Co(er) 14.5 / 27 pF (equal to the datasheets), RDS(on) at 100 C
  0.86 / 0.38 ohm, BSC010N04LS 1.3 mohm (2 assumed).
- The P7 body-diode source evaluates to about zero current in ngspice; `fet_models.py` replaces it with a native diode of
  the same equation. It has no reverse recovery.
- Loss = bus input - output; gate-driver power and core loss not included. Solver settings move it by about 0.5 W.
- 14 periods from start; the uneven switches in the 190 / 270 uH runs were still drifting.

## Losses against the present LLC

`spice_llc.py` (ngspice) and study `final` (hVHDL_ode). Same winding resistances (0.5 ohm, 5 mohm) and 100 C
on-resistances. DAB: 60 T, 215 uH, 200 kHz, IPD60R600P7S, 4 x 1.3 mohm. LLC: 64 T, 320 / 60 uH, 13.2 nF, IPD60R280P7S,
centre tap with 2 x BUK9Y15-60E (19.5 mohm hot, assumed) or 2 x 1.3 mohm. Simulated loss, W:

| | 2 A | 5 A | 10 A | 15 A | 380 V / 6.5 V, 15 A |
|---|---|---|---|---|---|
| LLC as built | 0.7 | 1.4 | 3.8 | 8.0 | 8.8 |
| LLC with 1.3 mohm rectifier FETs | 0.5 | 0.8 | 1.6 | **2.7** | 2.9 |
| proposed DAB | 1.2 | 1.6 | 2.6 | **4.4** | 5.6 |

- The LLC rectifiers are ideal (on exactly while they conduct); the DAB includes its secondary dead time. The DAB with
  the Infineon models (237 uH) gave 6.0 W at 15 A, so the real gap is likely larger than shown.
- 6.7 of the LLC's 8.0 W are in the rectifier path. The DAB has two secondary FETs in series and more rms current
  (19 A against 16.7 A).
- 0 A: LLC below about 0.8 W up to 280 kHz; DAB 1.1 W (hVHDL_ode), 1.6 W (Infineon models, 237 uH).
- Not included: core, gate drive, frequency-dependent winding loss. The LLC frequencies here (180-210 kHz) are higher
  than in `../llc/TR2_OPENMAGNETICS.md` (other leakage model); do not use them for the control range.

## Transformer losses (OpenMagnetics)

`om_losses.py`, results `out/om_losses.json`. EF25, N97, copper at 100 C, 8 x AWG 30 primary, litz 35 x 0.2 secondary,
400 V / 6.4 V, 1.3 mohm secondary FETs. "Flat" (whole primary, then secondary) is the build whose modelled leakage
(55 uH) fits the measured 60 uH; "sandwich" is the build described for the present TR2. Total in W, spacer gap - centre
leg gap:

| | f | 0 A | 5 A | 10 A | 15 A | 15 A, all copper as 0.1 mm litz |
|---|---|---|---|---|---|---|
| LLC flat, 64 T, 320 uH | 208 - 218 kHz | - | 2.6 - 3.7 | 3.5 - 4.6 | 4.9 - 5.9 | 1.6 - 1.8 |
| LLC sandwich, 64 T, 320 uH | 201 - 211 kHz | - | 3.9 - 4.4 | 4.6 - 5.2 | 5.7 - 6.3 | 1.8 - 1.9 |
| DAB flat, 60 T, 215 uH, one litz | 200 kHz | 2.5 - 4.3 | 2.9 - 4.7 | 4.3 - 6.1 | 6.6 - 8.3 | 2.2 - 2.4 |
| DAB flat, two litz in parallel | 200 kHz | 2.8 - 4.4 | 3.1 - 4.7 | 4.2 - 5.8 | 6.2 - 7.8 | 2.0 - 2.2 |

- Nearly all of it is proximity loss in the 0.25 mm primary strands (gap fringing field and leakage field). DC copper
  loss is 0.4 - 0.9 W at 15 A, core loss about 0.1 W (78 mT peak at most).
- Cross-check: proximity loss from an own 2-D finite-difference field agrees with MKF within about 7 %. The table uses
  that field with a separate section for the end turns, which lowers the total by up to 20 % against MKF (window field on the whole turn).
- LLC frequency: the table uses the plain ratio 32 and symmetric leakage (as `spice_llc.py`). With the coupling of the
  model the LLC runs at 257 - 317 kHz and loses 6.4 - 7.1 W at 15 A. LLC at 0 A has no operating point in this model.
- Bench check of the absolute level: LCR meter on the primary at 200 kHz, series resistance. Model (100 C copper), flat
  64 T: 7 ohm (spacer) or 11 ohm (centre gap) with the secondary open, 6.5 ohm with one half shorted; sandwich 11.5 /
  13.5 and 6 ohm.
- The litz column assumes the same copper area; the flat stack is already 4.1 mm in a 4.2 mm window, so it needs less
  copper or a check of the fit.
- Not confirmed: core material, gap type, turns, real build. Not modelled: 3-D field at the corners.

### TR2 rewound with 0.1 mm litz for the 5.2 board (4 x 3.3 nF = 13.2 nF)

`om_litz.py` (steps fit, secondary, margin, loss, range), `om_trim.py`; `out/om_litz.json`, `out/om_litz_range.txt`,
`out/om_litz_secondary.txt`. Winding instructions: `kicad_next/WINDING_GUIDE.md` section 3. Whole primary first,
insulation, secondary on top. 19.5 mohm rectifier FETs as on the board, 6.4 V.

- 20 x 0.1 (OD 0.70 mm, assumed serving) is the thickest primary litz that fits: 3 layers of 22. 30 x 0.1 needs 4 layers.
- **66 T (3 full layers), 0.6 mm insulation, secondary 2 + 2 T of 140 x 0.1 pressed flat to 1.25 mm, Lopen 320 uH**
  (about 1 mm spacer). Stack 3.95 mm of 4.2. Leakage with one half shorted, model: 50 uH at 0.4 mm, 60 at 0.8 mm. The model read 13 % low
  for the old flat winding (55 against 62 uH measured), so expect about 60 uH at 0.6 mm: resonance 179 kHz.
- The secondary height matters as much as the insulation. Model leakage / stack:

  | Secondary | 0.1 mm | 0.2 mm | 0.4 mm | 0.6 mm |
  |---|---|---|---|---|
  | 66 T, 140 x 0.1 pressed to 1.25 mm | 44 uH / 3.45 | 46 / 3.55 | 50 / 3.75 | 55 / 3.95 |
  | 66 T, 140 x 0.1 round, 1.76 mm | 51 uH / 3.96 | 53 / 4.06 | 58 / 4.26 (too high) | 64 / 4.46 (too high) |
  | 66 T, 100 x 0.1 triple insulated, 1.70 mm (assumed) | 52 uH / 3.90 | 54 / 4.00 | 59 / 4.20 | 65 / 4.40 (too high) |

  (Corrected 2026-12-28: the first version of the two round rows used a bundle that was too narrow and read 4 - 6 uH
  high.) A round litz therefore needs 0.2 - 0.3 mm. The losses and frequencies below are for the pressed litz at
  0.8 mm (model leakage 57 uH with 64 T, 60 uH with 66 T).
- The 20 x 0.1 primary fills the window width (22 x 0.70 = 15.4 of 15.8 mm): no room for creepage margins. Reinforced
  insulation needs a triple-insulated secondary or the margin tape build:
- **Margin tape build** (steps margin, margin_loss, margin_range; `out/om_litz_margin*`): 66 T of 10 x 0.1 (OD 0.50) in 4
  layers of 18 between 3.3 mm margins, 0.4 mm insulation, secondary 2 + 2 T of 100 x 0.1 (OD 1.50, 6.0 mm wide, centred).
  Primary margin 3.3 + secondary side 4.9 = 8.2 mm. Stack 3.92 mm, model leakage 57 - 58 uH.
  Transformer loss 400 V: 1.0 - 1.2 W at 10 A, 1.8 - 2.0 W at 15 A. Frequency, plain / model ratio, 5 A and 15 A: 380 V
  172 / 197 and 158 / 178, 400 V 191 / 229 and 172 / 200, 420 V 217 / 280 and 191 / 226 kHz.
  With a 140 x 0.1 secondary (7.1 mm wide) 8.2 mm needs 3.8 mm margins and 64 T: model leakage 50 uH at 0.3 mm.
- 20 x 0.1 primary, transformer loss 400 V: 1.0 W at 10 A, 1.5 - 1.6 W at 15 A (as-described sandwich 4.6 - 5.2 and 5.7 - 6.3 W).
- Frequency 66 T, plain ratio / model ratio: 400 V 5 A 188 / 260, 400 V 15 A 171 / 215, 380 V 15 A 157 / 191 kHz.
  The present winding under the same assumptions: 202 / 399, 181 / 258, 165 / 229. At 420 V and light load both can
  leave the 150 - 270 kHz range with the model ratio.
- Trim: a primary turn **moved** from inside to on top of the secondary (in series) lowers the leakage by about 2 uH; turns
  **added** on top leave it nearly unchanged (it follows the inner turns squared) and raise Lopen and the ratio. A layer on top
  makes the stack 4.7 mm at 0.6 mm insulation (pressed secondary): does not fit. Beside the secondary (4 mm free each side): 3 uH in total.
  Insulation thickness: about 25 uH/mm, 1.3 uH per 0.055 mm tape layer.

## Start-up into empty capacitors and cold filaments

`spice_startup.py` (first 1 ms at a fixed frequency, 3000 uF, filaments at 1/7 of the hot resistance = 0.061 ohm,
driver powered), `warmup.py`, study `cold`. Near 0 V output only the 60 uH leakage limits the current in both circuits.

| start frequency | LLC: primary / secondary peak | DAB: primary / secondary peak |
|---|---|---|
| 180 (LLC) / 200 kHz (DAB) | 14 / 410 A | 5.2 / 134 A |
| 270 kHz (present start) | 5.5 / 157 A | - |
| 400 kHz | 2.8 / 81 A | 2.5 / 65 A |
| 700 kHz | 1.4 / 40 A | 1.4 / 36 A |

- LLC held at 20 A: about 640 kHz at 0.6 V, 630 at 1.2 V, 500 at 3 V, 200 at 6.4 V, always soft, about 5 W with
  1.3 mohm rectifiers (14 W with 19.5 mohm).
- DAB held at 20 A by phase at 1.2 V: 36 W at 200 kHz (59 A rms circulating in the secondary), 10.5 W at 400 kHz.
- The rectifier driver runs from the 6.3 V output and needs up to 4.65 V. Below that the body diodes carry the
  current: about 15 W at 20 A in the centre tap, 30 W in a full bridge (estimate, 0.75 V each).
- Warm-up (assumed filament, 11 s on a stiff supply), time to 4.5 V / to 90 % resistance: 60 A 0.4 / 11 s,
  40 A 2.4 / 13 s, 30 A 6 / 16 s, 20 A 20 / 29 s.
- Body-diode start-up runs mostly did not converge and are left out. The 270 kHz peak is above the 100 A start-up peak
  of the design document; filament resistance and wiring are not known.

### Highest frequency of the present half bridge

`hb_fmax.py`: Infineon IPD60R280P7S model at 100 C, board gate network, output near 0 V. Loss per FET without gate power:

| frequency, dead time | peak current | Vds at turn-on | loss per FET |
|---|---|---|---|
| 640 kHz, 250 ns | 1.36 A | 0 V | 0.2 W |
| 850 kHz, 250 ns | 0.97 A | 8 V | 0.2 W |
| 900 kHz, 250 / 200 ns | 0.91 A | 15 / 259 V | 0.4 / 1.5 W |
| 1000 kHz, 250 ns | 0.84 A | 380 V | 5.4 W |
| 1200 kHz, 200 ns | 0.71 A | 391 V | 24 W |

The limit is the current left to move 2 x 112 nC, not switching or gate loss (0.3 W per FET at 850 kHz). Hot filaments
at no load: use at most about 280 kHz (runs at 300-340 kHz gave 16 to 319 V, 500 kHz 145 V). Winding loss at these
frequencies is not modelled.

### Starting before the PFC (320 V bus)

- Peaks (primary / secondary): 270 kHz 4.3 / 122 A, 400 kHz 2.3 / 64 A, 500 kHz 1.7 / 49 A, 700 kHz 1.1 / 32 A.
- 20 A is held at about 500 kHz at 1.2 V, 350 kHz at 3 V, 210 kHz at 4.5 V. 17 A at 5 V needs 178 kHz, 15 A at 6.4 V
  132 kHz (`out/llc_320V.txt`; this model's frequencies read high, see the loss section).
- Soft switching ends slightly earlier, because the FET charge hardly falls with the bus voltage: 700 kHz / 250 ns 5 V,
  800 kHz / 300 ns 8 V, 900 kHz / 300 ns 299 V left at turn-on.

### Soft start: on-time ramp at 400 kHz, frequency ramp, then the bus

`softstart.py`, `softstart_edges.py`, `softstart_ramp.py`: 320 V, 3000 uF, cold filaments, rectifiers = body diodes,
high side silent for the first 10 periods (assumed bootstrap charging).

- Full width at once: 3.7 A primary / 100 A secondary peak. On-time 100 ns -> 1 us in 2 ms: 1.6 / 45 A, no overshoot
  above the steady 24 A output. 0.5 ms: 1.8 / 50 A.
- On-times of about 150 - 500 ns switch hard (about 300 V at turn-on, up to 8 W per FET averaged over 0.3 ms,
  millijoules). No turn-on into a conducting body diode when starting at 100 ns; 3 small ones (0.17 A) from 300 ns.
- Frequency ramp 400 -> 180 kHz must take seconds (assumed filament): 2 ms 62 A and still rising, 2 s 48 A, 5 s 35 A,
  10 s 28 A peak output. Body diodes together 36 / 26 / 21 W at the worst moment; 4.5 V after 3.8 / 5.4 / 9.7 s.
- At 180 kHz and 320 V with hot filaments: 4.9 V, 13 A on body diodes; the rectifier driver starts at up to 4.65 V.
- Not modelled: D11 (S1M, slow recovery) as bootstrap diode at 400 kHz, the PFC start.

## Other results

- **Secondary FETs:** 2 mΩ hot each gives 3 W at 15 A. The present BUK9Y15-60E (19.5 mΩ hot, assumed) in a full bridge
  gives 23–35 W: not usable.
- **Split capacitors:** the LLC's 13.2 nF resonates near 180 kHz. At 200 kHz it takes over the power transfer (2.7° at
  15 A). Used here: 300 nF; 150 nF gives the same result within 0.5°.
- **Load step** 0 → 15 → 0 A, 3000 µF / 10 mΩ, 2 kHz loop, 300 kHz: 6.0 … 6.8 V, stable, peak primary current 0.84 A.

## Model and checks

- Coss(v) = 14 pF + c0·exp(−v/v0), fitted to Co(tr) 280 pF and Co(er) 27 pF; IPD60R600P7S (149 / 14 pF) = 0.53 ×.
- Assumed: hot RDS(on) 0.4 / 0.95 Ω, winding 0.5 Ω + 5 mΩ at all frequencies, 30 pF node capacitance, secondary dead
  time 50 ns. Not modelled: core and gate loss, frequency-dependent winding loss, secondary Coss, recovery.
- Ideal bridges against P = V1·V2·φ(1 − φ/π)/(ωL): within about 0.2°, 200–500 kHz.
- ngspice, same circuit, same commanded phase: output current +1.4 % (150 kHz), +2.9 % (200 kHz), +4.9 % (300 kHz).
  The last is about 1° of phase. Not explained; smaller steps and longer settling do not change it.
- Rows with excess dead time at light load do not settle fully (balance error up to 1 W); not used in the tables.
