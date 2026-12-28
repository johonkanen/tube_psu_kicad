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
