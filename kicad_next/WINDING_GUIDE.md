# Magnetics guide for the 5.2 board: winding, measuring, tuning

One place to work from when building and checking the wound parts of the 5.2 board. For each part it gives the
target values, the winding steps, how to measure, and what to change when a reading misses. It collects, and
does not change, the design values of:

| Part | Design document (derivation, models) |
|---|---|
| TR1 aux flyback, EEL19 4+6 | `simulation/flyback/EEL19_DESIGN.md` – "TR1 winding specification – current build" (top), sections 4, 12.5, 14 |
| TR3 DAB transformer, EC42/15 | `simulation/dab/DAB_TRANSFORMER.md` – sections 5, 6, 8 |
| TR2 heater LLC, EF25 | `simulation/llc/TR2_OPENMAGNETICS.md` (model check of the existing 5.1 part); `simulation/heater_dab/HEATER_DAB.md` (rewind with 0.1 mm litz) |
| L1 / L2 PFC chokes | bought ready-wound (AliExpress sendust toroids); NEXT_REVISION.md 5.2, review 05 A7 |

If a number here disagrees with the design document, the design document is the source; fix this guide.
Written 2026-12-08; TR2 rewind (3.5) added 2026-12-28, TR3 border tape build (2.2 a) 2026-12-29. Board pin numbers are those of the 5.2 footprints.

---

## 0. Equipment and common rules

**Equipment.** LCR meter (10 kHz and 100 kHz, 0.3–1 V level, series-L mode), 4-wire milliohm meter (or the LCR
meter's DCR with Kelvin clips), signal generator + scope (turns ratio and dots), hipot tester (3 kV rms or
4.2 kV DC, current trip ≤ 5 mA), calipers, thermocouple or IR thermometer. Optional: partial-discharge tester
for first samples, DC-bias source or a pulse rig for the PFC chokes (section 4).

**Measuring.**
- Inductance at a low level (0.3–1 V) so the core is not driven; note frequency and level with every reading.
- "Shorted" means a short, thick link (or several strands twisted) straight across the pins, as close to the
  bobbin as possible. A long link adds its own inductance – a few hundred nH matters on TR1 (3 µH leakage).
- Measure the gap-dependent values with the core halves clamped as in the final build (clip, tape or clamp
  with the same pressure). A loose core reads low.
- Measure again after varnish / impregnation and after the final clamp; varnish shifts Lm or Lp slightly,
  and leakage should not move.
- Winding resistance changes about 0.4 %/K. The design values are at 60–80 °C; at 20 °C expect
  about 0.86 × (60 °C values) or 0.81 × (80 °C values).

**Isolation rules that apply to every transformer here.**
- Primary ↔ isolated (TR1, TR3): reinforced, 552 Vrms / 778 Vpk working voltage, 11.1 mm creepage, 4.0 mm
  clearance (kicad_next/README.md "Isolation domains").
- **The core counts as primary.** Bare isolated-side metal (pin wraps, stripped ends) needs 11.1 mm creepage
  and 4.0 mm clearance to the core, or 3 layers of polyester tape (or an insulating core cap) on the core in
  between.
- Triple-insulated wire (TEX-E, TIW litz) is the reinforced barrier. Keep its insulation unbroken from the
  winding to the pin; strip only the part that wraps the pin. Single tape layers are mechanical only.
- Hipot every first sample: **primary pins + core → isolated pins, 3 kV rms 1 min (or 4.2 kV DC)**. Partial
  discharge on first samples: extinction ≥ 1.2 kVpk (1.5 × 778 V).
- Hipot safety: discharge the part afterwards, short all windings of each side together for the test, keep
  the part on an insulating surface.

**Record sheet.** For every part keep: date, core and bobbin batch, spacer thickness, every reading below with
frequency / level / temperature, and what was changed. Put it in `kicad_next/review/` or the design document of
the part.

---

## 1. TR1 – aux flyback, EEL19 vertical 4+6

### 1.1 Targets

| Quantity | Target | How |
|---|---|---|
| **Lp** | **600 µH ± 5 % (570–630 µH)** | P1 + P2 in series (FL_DC → FL_C, crossover on pin 4), all other windings open, 10 kHz, 0.3–1 V |
| Leakage | ≈ 3 µH (model) | same as Lp, all other windings shorted |
| Turns | P 104 (P1 52 + P2 52), S15 16, SN5 16, S5 6, A5 6, A15 16, SHV 84 | turns-ratio test (1.4) |
| DC resistance at 60 °C (≈ 20 °C value) | P1 0.78 Ω (0.67), P2 1.30 Ω (1.12), S15 136 mΩ (118), SN5 271 mΩ (234), SHV 1.62 Ω (1.40), S5 33 mΩ (29), A5 14 mΩ (12), A15 96 mΩ (83) | 4-wire |
| Hipot | 3 kV rms 1 min (or 4.2 kV DC) | primary (pins 1–3, FL_DC, FL_C) **and the core** → isolated pins 5, 7–10 |
| PD (first samples) | extinction ≥ 1.2 kVpk | same pins |

### 1.2 Parts

- Core EEL19 PC40 (one set), bobbin EEL19 vertical 4+6 (primary row 4 pins at 3.5 mm, isolated row 6 pins at
  2.7 mm, rows 12.5 mm apart).
- Wire: AWG32 heavy enamel (0.24 mm) for P1, P2, A5, A15; **TEX-E 0.20** (triple insulated) for S15, SN5, SHV, S5,
  about 6.2 m per transformer.
- Polyester tape 25 µm, gap spacer film (0.1 mm polyester / Kapton or 0.2 mm), PTFE sleeving for the fly leads,
  0.4–0.5 mm tinned wire if the fly leads are spliced.

### 1.3 Winding (in this order)

Pins: primary row 1 = A15 finish (→ D5, 15V), 2 = GND (A5 and A15 start), 3 = A5 finish (→ D6, 5V),
4 = P1–P2 crossover post (no pad, clipped flush at the end). Isolated row 5 = SHV dot (→ D8, −100V BIAS),
6 = spare (no pad, clipped), 7 = S5 finish (→ D29, 5V_ISOL), 8 = SN5 dot (→ D14, −15V_SEC), 9 = ISO_GND,
10 = S15 finish (→ D4, 15V_ISO_SEC). Fly leads: FL_DC = P1 start (DC+), FL_C = P2 finish (PWM2 drain, FLY_C).

All windings in the **same rotational direction**; **the start of each winding is its dot**. Spread every
winding over the full width of the window; no margin tape.

| # | Winding | Turns | Wire | Layers | Start (dot) → finish |
|---|---|---|---|---|---|
| 1 | **P1** | 52 | 1 × AWG32 heavy | 1, full width | **FL_DC** at the base end → top flange; return lead down the primary-side flange to **pin 4** |
| – | tape | | 1 layer | | |
| 2 | **S15 + SN5**, trifilar (S15, SN5, S15 side by side) | 16 | S15 2 × TEX-E 0.20, SN5 1 × TEX-E 0.20 | 1, over 19.2 mm | **S15: pin 9 → pin 10**; **SN5: pin 8 → pin 9** (all three strands from the same end, same direction) |
| – | tape | | 1 layer | | |
| 3 | **SHV** | 84 | 1 × TEX-E 0.20 | 2 (42 + 42, each spread) | **pin 5 → pin 9** |
| – | tape | | 1 layer | | |
| 4 | **S5** | 6 | 4 × TEX-E 0.20 in parallel | 1, full width | **pin 9 → pin 7** |
| – | tape | | 1 layer | | |
| 5 | **A5** | 6 | 10 × AWG32 heavy in parallel | 1, spread | **pin 2 → pin 3** |
| – | tape | | 1 layer | | |
| 6 | **A15** | 16 | 4 × AWG32 heavy in parallel | 1, spread | **pin 2 → pin 1** |
| – | tape | | 1 layer | | |
| 7 | **P2** | 52 | 1 × AWG32 heavy | 1, full width | **pin 4** → top to bottom → **FL_C** at the base end (P1 + P2 in series aiding) |
| – | outer wrap | | 2 layers tape | | |

- **TEX-E ends** leave along the isolated-side flange only and run unbroken to their pin; strip / tin only the
  pin wrap (≤ 3 mm above the base). A short PTFE sleeve at the bobbin exit only protects against abrasion.
- **Enamel ends** (A5, A15, crossover) stay on the primary side. The crossover may lie over TEX-E turns.
- **Fly leads**: AWG32 doubled and twisted, or spliced to a 0.4–0.5 mm tinned lead, in PTFE sleeving, long
  enough to reach the FL_DC / FL_C holes south of the bobbin.
- **Pin 9** carries 8 strands (S15 start 2, SN5 finish 1, SHV finish 1, S5 start 4): tin it well.
- Pins 4 and 6: terminate the crossover on pin 4, then clip 4 and 6 flush with the base (the board has no pads).

### 1.4 Turns ratio and dots

Drive P1 + P2 (FL_DC → FL_C) with a 10 V / 50 kHz sine and read each winding open-circuit:

| Winding | Expected (10 V on 104 T) | Phase against FL_DC (dot) |
|---|---|---|
| S15 (9 → 10), SN5 (8 → 9), A15 (2 → 1) | 1.54 V | dot end in phase: pin 9 for S15, pin 8 for SN5, pin 2 for A15 |
| S5 (9 → 7), A5 (2 → 3) | 0.58 V | pin 9 for S5, pin 2 for A5 |
| SHV (5 → 9) | 8.08 V | pin 5 |

- A reading 6 % off on a 16-turn winding is one turn; on a 6-turn winding one turn is 17 %.
- **A winding in antiphase** has been wound the wrong way or has its ends swapped. Fix it on the bobbin; there is
  no PCB option (every winding of a flyback must keep its dot).
- SN5 + S15 form a centre-tapped 8 – 9 – 10: pin 10 and pin 8 read the same magnitude in antiphase against pin 9.

### 1.5 Setting Lp (gap)

Gap = spacer film under **all three legs** (three gaps of ≈ 0.4 mm instead of one ≈ 0.85 mm centre gap: less
fringing loss in P1). Start value ≈ 0.40 mm (models 0.37–0.46 mm). AL target 55.5 nH.

1. Optional, before winding the real part: wind a **30-turn test coil** on a spare bobbin, target **50 µH**,
   to find the spacer.
2. Start with 0.40 mm (4 × 0.1 mm or 2 × 0.2 mm), halves clamped.
3. L goes roughly as 1 / spacer. Change the spacer by **Δ ≈ spacer × (L_measured / L_target − 1)**: thicker if
   L is high, thinner if low. On the test coil: 0.4 mm × (L / 50 µH − 1).
4. On the finished part: **570–630 µH**. Then fix the core (clip / tape), varnish if used, and measure again.
5. Grinding the centre leg instead is permanent; if you grind, remove 0.1 mm at a time and re-measure.

| Reading | Likely cause | Action |
|---|---|---|
| Lp high | spacer thin, or core not at the spacer | add spacer (step 3) |
| Lp low | spacer thick, core halves not clamped, cracked core, shorted turn | clamp properly; remove spacer; if still low, check for a shorted turn (leakage reading also low, part warms at no load) |
| Lp drifts while handling | loose core | clamp / tape harder, then re-measure |
| Leakage ≫ 3 µH (e.g. > 5 µH) | windings not spread over the full width, thick tape, wrong order, long shorting links | check the link, then the build; higher leakage = higher drain spike (check on the board, 1.6) |
| Leakage very low and Lp low | shorted turn | rewind the affected winding |
| A DCR high | broken strand in a parallel group (A5, A15, S5) | re-solder / rewind that winding |

### 1.6 On the board

Simulated values (EEL19_DESIGN.md 14.6–14.8, ICE5AR0680AG):
- **PWM2 drain peak (VDS)**: 571 V at 20 W / 400 V, 622 V at 20 W / 450 V; limit 800 V. A higher reading points
  to higher leakage or a clamp problem (D7 / R72 / R45 / C12).
- **D8 reverse voltage**: 447 V at 450 V (1000 V part).
- **Rails** at idle, light and full load; the **15V rail must stay below 18.7 V** (AUX_MEAS limit) with the
  isolated outputs loaded and the primary gate drivers idle.
- **TR1 temperature rise**: ≈ 34 K at 15 W, ≈ 44 K at 20 W (400 V); ≤ 98 °C surface at 50 °C ambient.
- Bench start-up from a 60 V lab supply is possible (EEL19_DESIGN.md 15).

### 1.7 Isolation of the built part

- **Core**: the bottom yoke sits 3–4 mm from the isolated row. **Wrap the bottom yoke and the outer legs with
  3 layers of polyester tape** (or fit an insulating core cap) before the clip goes on. Measure the yoke-to-
  isolated-pin distance with calipers on the first sample (review 01 F10); the hipot (core → isolated pins)
  is the final check.
- **Base**: ≥ 11.1 mm along the base surface between the rows (the board slot covers the PCB side).
- **TEX-E certificate**: confirm the permitted working voltage covers 552 Vrms / 778 Vpk.
- Vacuum impregnation is optional (PD, humidity, noise); it does not reduce creepage. Impregnate after setting
  Lp; measure again afterwards.

---

## 2. TR3 – DAB transformer, EC42/15 two-chamber (option B, 20 : 21)

### 2.1 Targets

| Quantity | Target | How |
|---|---|---|
| **Lsc** (series inductance of the DAB) | **41 µH**, accepted 37–53 µH | primary, secondary shorted, 100 kHz, low level |
| Lsc from the secondary | ≈ 45 µH (= Lsc × (21/20)²) | secondary, primary shorted |
| Lm before gapping | ≈ 1.55 mH ± 30 % | primary, secondary open, 100 kHz |
| **Lm gapped** | start ≈ **120 µH** (spacer ≈ 0.83 mm), final value set on the board (2.4) | primary, secondary open, 10–100 kHz |
| Turns | primary 20, secondary 21 | |
| DC resistance at 80 °C | primary ≈ 53 mΩ, secondary ≈ 58 mΩ | 4-wire |
| Hipot | 3 kV rms 1 min (or 4.2 kV DC) | primary pins + core → secondary pins |
| PD (first samples) | extinction ≥ 1.2 kVpk | |

### 2.2 Winding

- Core EC42/15 PC40, two-chamber bobbin (chamber 1 10.4 mm wide, pins 1–8; chamber 2 12.4 mm, pins 9–16;
  5 mm divider: two walls with an open groove between them, photo of the owner's bobbin 2026-12-29).
- **Primary, chamber 1**: 20 T litz 135 × 0.071 (served), 7 turns per layer, 3 layers.
- **Secondary, chamber 2** (served litz instead: see 2.2 a): 21 T **reinforced (TIW-jacket) litz** 135 × 0.071, OD ≤ 1.6 mm, ≥ 155 °C, IEC 62368-1
  Annex J (e.g. Elektrisola EFOLIT, NEWind, Rubadue TCA3), 7 turns per layer, 3 layers. Above 1.75 mm OD 7 turns
  no longer fit: use 120 × 0.071 strands or a thinner jacket.
- Both windings in the **same direction, starting at the tube** (the start = dot). Keep each layer tight
  against the **divider wall**.
- One layer of tape between primary layers (served litz). **3 layers of polyester tape over each winding.**
- Keep the secondary's outer layer ≥ 0.5 mm below the flange rim; never lead secondary wire across chamber 1 or
  the primary pins. Strip the TIW jacket only over the pin wrap.

| Winding | Start (inner layer, **dot**) | Finish (outer layer) |
|---|---|---|
| primary, chamber 1 | **pin 4** → DHB_CAP (split-cap midpoint C47 / C54) | **pin 6** → primary bridge midpoint (Q19 source / Q7 drain) |
| secondary, chamber 2 | **pin 11** → TRANS_SEC (split-cap midpoint C16 / C55) | **pin 13** → secondary bridge midpoint (Q21 source / Q8 drain) |

One pin per winding end, on the middle pins of each row, away from the core ends (stage 20a, owner 2026-12-12;
was two pins per end, 4 + 5 / 7 + 8 / 9 + 10 / 11 + 12). **Keep pins 1 and 16**: they have pads and are soldered
for mechanical support only – no wire on them. **Cut pins 2, 3, 5, 7, 8, 9, 10, 12, 14, 15** (no pads on the
board). The bobbin pins are 1.0 mm in diameter; the holes are 1.3 mm. Pin numbering seen from above with the primary row on the left: pin 1 at the top of the primary row,
8 at the bottom; 9 at the bottom of the secondary row, 16 at the top ("bottom" = the TO-220 row side).

**Core end plate on the secondary side**: the secondary pin wraps (11, 13) are a few mm from the core (primary),
and so is the bare mechanical pin 16, which stands in the secondary copper area of the board (0.2 mm from the
ISO_GND planes) and counts as secondary. Measure the path from the core to each of the three; it needs ≥ 11.1 mm creepage and ≥ 4.0 mm clearance, otherwise wrap that end plate in **3 layers of
polyester tape** or fit an insulating core cap.

### 2.2 a Secondary in served litz with border tape

For a secondary without a triple-insulated jacket. Border tape = dedicated thick transformer margin tape. Turns, pins,
dots, primary, gap and targets stay as above.

- **Border tape 3 mm wide in chamber 2, against the outer (pin side) flange**, built up to the height of the winding
  (≈ 4 mm). None at the divider: the groove already makes that path long enough, and tape there would raise the leakage.
- **Secondary**: 21 T served litz 135 × 0.071 (OD ≤ 1.29 mm), 7 + 7 + 7, tight against the divider. This needs **≥ 9.1 mm
  free width** between divider and tape: measure before winding. With less, 6 turns per layer in 4 layers still fit.
- **Cover tape**: ≥ 3 layers of polyester tape over each winding, over the full chamber width and over the border tape.
- **Sleeve the secondary leads** where they cross the border tape on the way to pins 11 and 13.
- **Insulate the core (required)**: 3 layers of polyester tape on every core part that faces the secondary or its pins
  (outer legs, end plate), or an insulating core cap. Then hipot as in 2.1.

| Build (model, `simulation/dab/border_tape.py`) | Build height incl. tape (of 6.1 mm) | Lsc | Phase at 400 W |
|---|---|---|---|
| **3 mm tape at the outer flange, 20 : 21** | 4.0 mm | **40 µH** | 23° |
| 3.5 mm tape at the outer flange (4 layers of 6) | 5.3 mm | 37 µH | 21° |
| 3 mm tape at the divider, 20 : 21 | 4.0 mm | 49 µH | 30° |
| TIW secondary (OD 1.55) with 3 mm tape | 6.4 mm, **does not fit** | – | – |

| Path (reinforced: 11.1 mm creepage, 4.0 mm clearance) | Length | |
|---|---|---|
| primary ↔ secondary over the divider, down into the groove and up again | ≈ 16 mm (groove depth ≈ 3.5 mm at its ribs, read from a photo: **measure**) | passes |
| secondary ↔ core over the outer flange | ≈ 3 + 2 + 1 = 6 mm | too short: core insulation |
| secondary ↔ outer leg of the core, through air | ≈ 2.3 mm | too short: core insulation |

### 2.3 Measure and tune before gapping

1. Lm (ungapped): ≈ 1.55 mH, wide tolerance (PC40 µi, lapped faces). Only a sanity check.
2. **Lsc**, primary with the secondary shorted: **41 µH (37–53 µH)**; from the secondary ≈ 45 µH.

| Lsc reading | Action |
|---|---|
| in 37–53 µH | keep |
| outside, by more than ≈ 8 % per turn pair | turns: N′ = N · √(L_target / L_measured), then Ns = round(1.04…1.05 · N′); one turn pair ≈ 8 % |
| a little low | move both windings to the flanges (+18–21 %), spread the turns over the chamber width (+7 %), or a tape spacer of a few mm at the divider side of each chamber (2.2 a: only this one, 3 mm at the secondary gives ≈ +9 µH if the turns still fit) |
| a little high | the reverse: windings tight against the divider, layers compact |

### 2.4 Gap and on-board tuning

1. Tape spacer under **all three legs**, start ≈ **0.83 mm (Lm ≈ 120 µH)**. Each 0.05 mm layer changes Lm by
   ≈ 3.5 µH (thicker → lower Lm).
2. Re-check Lsc after gapping: within ≈ 1 % of before.
3. **On the board** (scope on both switch nodes, no load and full load): with **200 ns total dead time**
   (CFD7 FETs; do not go above 200 ns), the switch node must complete its swing to the other rail before
   turn-on at no load / light load.
   - Swing not complete → **lower Lm** (thicker spacer), in 0.05 mm steps.
   - Complete with margin → Lm may go up (thinner spacer) for a little less circulating current.
4. **Power direction**: if power flows the wrong way at a positive phase command, swap one winding's ends, or
   change the phase sign in the FPGA.
5. Impregnation (optional) after the gap is set; measure Lm and Lsc again.

---

## 3. TR2 – heater LLC transformer, EF25 (existing 5.1 part, or rewound with 0.1 mm litz)

TR2 is the bench-verified 5.1 transformer (verified to 15 A secondary current). Reuse it (3.1–3.4), or
rewind it with 0.1 mm litz (3.5): same core, pins and resonant capacitors, and a much lower loss in the model. The
build data of the existing part come from the owner (2026-11-23) and the 2021 design document; parts are **not confirmed**
(see 3.4).

### 3.1 Existing part: build (as known)

- Core E25/13/7 (N97 assumed), bobbin with a 4.2 × 15.8 mm window (Norwe 10220-024 assumed).
- **Primary 66 T** (the design document says 64 T), 8 strands AWG30 in two parallel portions: 6 strands wound
  first, then the secondary, then 2 strands; both portions in parallel.
- **Secondary 2 + 2 T centre-tapped**, litz 35 × 0.2 mm, sandwiched between the primary portions.
- Gap ≈ 1 mm (the model fits a spacer under all legs best).
- Board: pins 3 and 8 not fitted; primary start 1 + 2 (HEATER_HI_SOURCE), finish 4 + 5 (HEATER_CAP_MEAS). The two
  secondary halves and the centre tap are heavy wires to the wire pads, as on 5.1: half 1 from pins 9 + 10 / WP4
  (Q14_DRAIN) to the centre tap WP3 (6V3), half 2 from the centre tap WP2 (6V3) to pins 6 + 7 / WP1 (Q13_DRAIN).
  Check the dots against the 5.1 transformer (CHANGES_5_2.md, TR2 table).

### 3.2 Existing part: targets and bench check (LCR meter on the primary, 100–200 kHz)

| Condition | Expected |
|---|---|
| secondary open | Lm ≈ 320 µH |
| all three secondary terminals tied together | ≈ 42 µH |
| one secondary half shorted | ≈ 55–60 µH (the leakage the circuit sees in operation) |
| resonance with the 5.2 capacitors (4 × 3.3 nF C0G = 13.2 nF) | 214 kHz with 42 µH, ≈ 181 kHz with 58.7 µH |

At 400 V the 6.3 V output needs about 157–168 kHz (Lm 320 µH, 13.2 nF); the control range is 150–270 kHz. At
380 V and 15 A it is not reachable above 150 kHz (model).

| Reading | Action |
|---|---|
| Lm far from 320 µH | adjust the spacer (thicker → lower Lm) |
| leakage far from 42 / 58 µH | build differs from the one above (portion split, sandwich order, turns); the resonance moves with √L – check the frequency range at 380–420 V before using it |

### 3.3 On the board

- Measure the **winding temperature at 10 A and 15 A** (the model predicts 4–6 W at 10–15 A, which is not
  plausible for a part verified at 15 A – the measurement settles it).
- Look at the switch-node waveform: 150 ns dead time may be short (estimate ≈ 270 ns, speculative).
- The fixed 2.65 µs rectifier on-time is too long above ≈ 189 kHz: it must follow the switching frequency.

### 3.4 Open (owner)

- Real primary turns (64 or 66), gap type and size, core material.
- How the 42 µH was measured (one half or the whole secondary shorted).
- **Isolation**: TR2 (existing part) bridges primary and the heater domain (reinforced, 410 Vrms, 8.2 mm creepage). The model's
  radial build (4.31 mm in a 4.2 mm window) leaves no room for reinforced insulation as wound – the 5.1 build is
  accepted because the heater circuit is earthed (README "TR2 insulation"). For a rewind see 3.5.
- The owner reports 3 mm margin tape in the 5.1 part (2026-12-28). The recorded 8 strands of AWG30 do not fit the window
  with margins, so the recorded strand count or wire must be wrong: check on the part.

### 3.5 Rewind with 0.1 mm litz (primary first, secondary on top)

Added 2026-12-28 from `simulation/heater_dab/HEATER_DAB.md` ("TR2 rewound with 0.1 mm litz"). **Model values, no
sample wound yet.** The four 3.3 nF capacitors of the 5.2 board stay (13.2 nF).

**Targets** (LCR meter on the primary, 100–200 kHz, core clamped)

| Quantity | Target | How |
|---|---|---|
| **Leakage, one half shorted** | **60 µH, accepted 55–65 µH** | short WP4 → WP3 (or WP2 → WP1), other half open; repeat with the other half |
| Lopen | ≈ 320 µH | secondary open; spacer under all legs, start ≈ 1.0 mm (build A), ≈ 1.3 mm (build C) |
| Resonance with 13.2 nF | 179 kHz at 60 µH (187 at 55, 172 at 65) | calculated |
| Series resistance at 200 kHz | ≈ 1.3 Ω secondary open, ≈ 2.6 Ω one half shorted | model, 100 °C copper, build A; build C ≈ 1.2 / 3.8 Ω; a cold part differs somewhat |
| Primary DC resistance | at 20 °C, without leads: ≈ 0.30 Ω (20 × 0.1), ≈ 0.59 Ω (10 × 0.1) | 4-wire |
| Turns ratio | 10 V on the primary: 0.30 V per half (66 T) | 50–100 kHz sine, secondary open; reads a little lower because of the leakage |

**Builds.** C is the recommended one: enamelled litz, the full 8.2 mm creepage, and room left in the window.

| | A: full width, **not reinforced** | B: triple-insulated secondary | **C: margin tape** |
|---|---|---|---|
| Margin tape at the primary | none | none | **3.3 mm on both sides** (9.2 mm winding width) |
| Primary | 66 T, 20 × 0.1 mm litz, OD ≤ 0.70, 3 layers of 22 | as A | 66 T, **10 × 0.1 mm** litz, OD ≤ 0.50, 4 layers (18 + 18 + 18 + 12) |
| Secondary | 2 + 2 T, 140 × 0.1 mm litz, OD 1.76 | 2 + 2 T, 100 × 0.1 mm TIW litz, OD ≤ 1.7 | 2 + 2 T, 100 × 0.1 mm litz, OD ≤ 1.5, **centred, ≤ 6.0 mm wide**, margin tape 4.9 mm on both sides |
| Insulation between them | round litz: **0.2–0.3 mm**; pressed flat to 1.25 mm: ≈ 0.6 mm | 0.2–0.3 mm tape (the jacket is the barrier) | **0.3–0.4 mm tape**, never less than 3 layers |
| Stack (window 4.2 mm) | 4.06–4.16 mm round, 3.95 mm pressed | 4.0–4.1 mm | 3.82–3.92 mm, + 0.17 mm outer wrap |
| Model leakage; expect ≈ 10 % more | 53–56 µH round, 55 µH pressed | 54–56 µH | 55–58 µH |
| Loss at 400 V, 10 A / 15 A (model) | ≈ 1.0 / 1.6 W (pressed litz) | not calculated | ≈ 1.2 / 2.0 W |

The diameters are over the serving. A thicker primary litz loses turns per layer and does not fit: 30 × 0.1 mm in A, or
20 × 0.1 mm in C.

**Winding**

1. **Primary**: build C: margin tape on both flanges first, built up with the layers. Start (dot) on **pins 1 + 2**,
   layers as in the table, finish on **pins 4 + 5**. Tape between the layers is optional and adds to the stack.
2. **Insulation**: full window width, thickness from the table.
3. **Secondary**: one layer, both halves side by side (bifilar), centred, same direction as the primary.
   Half 1: start (dot) at **WP4** (Q14_DRAIN) → **WP3** (6V3). Half 2: start (dot) at **WP2** (6V3) → **WP1** (Q13_DRAIN).
4. Outer tape (build C: 3 layers, required; A and B: if there is room), core with the spacer, clamp, measure.
5. **Tin every strand**: solder pot or hot iron until the whole bundle is wetted. Unsoldered strands show as a high DC
   resistance.

**Dots**: with pins 1 + 2 positive against 4 + 5, WP4 is positive against WP3 and WP2 is positive against WP1. This
follows from the schematic, not from the 5.1 part (CHANGES_5_2.md, TR2 table). Check it before power-on.

**Tuning the leakage**

| Action | Effect (model) |
|---|---|
| insulation thickness between primary and secondary | ≈ 2–3 µH per 0.1 mm; first choice, watch the stack |
| primary turn **moved** from the inner layers to the outside, in series | ≈ −2 µH per turn; total turns, Lopen and ratio stay |
| primary turn **added** outside | leakage almost unchanged; Lopen and the ratio go up, the output voltage down |
| secondary spread wider over the window | lowers the leakage (not calculated); not in build C, it takes the creepage |

A complete layer on top of the secondary does not fit the window. Turns beside the secondary fit (≈ 4 mm free on each
side with the pressed litz) but give only ≈ 3 µH in total. To trim that way, wind a few turns fewer inside and finish
them outside. In build C no primary turns go outside or beside the secondary: they would need a second barrier. Set the
leakage first, then Lopen with the spacer.

| Reading | Action |
|---|---|
| leakage 55–65 µH | keep |
| leakage < 55 µH | more insulation, if the stack allows |
| leakage > 65 µH | less insulation (never below what the isolation needs), or move turns outside (not in build C) |
| Lopen off 320 µH | thicker spacer → lower, thinner → higher |
| series resistance far above the table | unsoldered strands, or not the 0.1 mm litz |

**Frequency on the board** (model, 66 T, 6.4 V). The two values are for two assumptions about the coupling; the
bench decides:

| | A (pressed litz), 5 A | A, 15 A | C, 5 A | C, 15 A |
|---|---|---|---|---|
| 380 V | 170–217 kHz | 157–191 kHz | 172–197 kHz | 158–178 kHz |
| 400 V | 188–260 kHz | 171–215 kHz | 191–229 kHz | 172–200 kHz |
| 420 V | 213–335 kHz | 189–243 kHz | 217–280 kHz | 191–226 kHz |

The control range is 150–270 kHz, so 420 V with a light load may leave it. Check that and the rectifier on-time (3.3)
before full load.

**Isolation.** Reinforced between primary and heater: 8.2 mm creepage (board design value).

- **Build C**: the creepage is the primary margin plus the free side of the secondary, 3.3 + 4.9 = 8.2 mm with no
  allowance: measure both on the first sample. The secondary must not spread; fill its sides with margin tape.
- All tape layers of the barrier cover the full window width, over the margin tape as well; at least 3 layers.
- **Sleeve every lead that crosses a margin.** Primary leads leave on the pin 1–5 side, secondary leads on the WP side.
- Outer wrap: 3 layers of tape over the secondary, towards the core. The core counts as primary (section 0), and the
  path from the secondary over the bobbin flange to the core is probably shorter than 8.2 mm: measure it, or wrap the
  core parts facing the secondary in 3 layers of tape as well.
- **3 + 3 mm margins** give 6 mm. That is enough only if tape and bobbin are of material group II or better (CTI ≥ 400,
  ≈ 5.7 mm for 410 Vrms; check against the standard). The 8.2 mm assumes the worst group.
- **Build B**: jacket unbroken from the winding to the wire pads, rated for the working voltage, stripped ends ≥ 8.2 mm
  from primary metal and the core.
- **Build A** has no margins, so less creepage than a part with 3 mm margin tape. It relies on the earthed heater circuit
  (README "TR2 insulation").
- Hipot every build before use, primary pins + core → secondary; 3 kV rms 1 min for B and C.

---

## 4. L1 / L2 – PFC chokes (bought ready-wound)

Bought from AliExpress: sendust (iron-silicon-aluminium) toroids, OD 31.5 × H 16.7 mm, 0.8 mm wire, listing
"3 mH, 6 A". Nothing to wind; **measure on arrival** and enter the value in the schematic (`lib/part_map_next.csv`,
value now `TBD (measured)`).

| Check | How | Note |
|---|---|---|
| L at 0 A | LCR meter, 10 kHz and 100 kHz, low level | the 3 mH listing is the zero-bias value |
| **L at the PFC peak current** | DC-bias supply through the LCR meter's bias input, or a pulse test: switch a charged capacitor across the choke with a FET and read L = V / (di/dt) from the current ramp up to the peak | sendust loses much of its inductance under bias; the 5.1 design used 200 µH, which gives about **4.6 A** peak (review 05 A7) – measure at least up to 5 A, and up to 6 A if possible |
| DC resistance | 4-wire | |
| L1 vs L2 | same readings | the two chokes should match within ≈ 10 % |
| Leads | calipers: lead diameter and spacing | footprint holes: RM8 winding holes of the 5.1 board (upright mounting) |

The measured L at peak current decides DCM / CCM, the peak current and the FPGA PWM timing (review 05 A7):
report the curve L(I) before any PFC simulation.

---

## 5. Order of work for a first build

1. TR1: test coil → spacer, wind, turns ratio + dots, Lp, leakage, DCR, tape the core, hipot.
2. TR3: wind, Lsc (tune turns / layout if needed), gap 0.83 mm, Lm, hipot.
3. TR2: bench check of the existing part (3.2), or rewind: wind, leakage, Lopen, ratio + dots, hipot (3.5).
4. L1 / L2: L(0 A), L(I), DCR.
5. On the board: TR1 rails and drain peak first (the aux supply powers everything), then the PFC, then the DAB
   dead-time / Lm tuning, then the heater LLC.
