# Flying-capacitor totem-pole PFC on a plug-in board – design plan

Status 2026-12-28: schematic and board drawn, routed, reviewed twice and corrected; see "State". For the revision after 5.2 (5.2 was ordered 2026-12-15 and does not change).
Decided by the owner: 4-level flying-capacitor totem pole (two flying capacitors), fast leg on a **plug-in board**, layout
and cooling sized for **500 kHz**. Everything marked
*proposed* is open for change. Reference design: EPC91107KIT (5 kW; schematics EPC91107P / M / F Rev 1.5 / 2.0 / 1.5).

## State (2026-12-28)

**The 5.3 main board was reviewed by Opus and Fable (2026-12-28), fixes in on both boards**, list at the end of section 12. For the PFC board that means: new fab files (C17 moved), and the
**power sockets are 5.7 mm high**, not 5.0. The cooling plate has a new size (section 5). Reports: `../fc_pfc_review53_opus/build/review53/REPORT.md`, `../fc_pfc_review53_fable/build/review53/REPORT.md`.

**The board has the fixes of both reviews and passes every check** (`tools/pfc/build_board.sh`: DRC 0, no open connection, same parts and nets as the schematic).
Copies from before the fixes: `build/pfc/kicad_pfc_before_fixes`, `build/pfc/tools_before_fixes`. Reviews: `build/pfc_review/REPORT.md` (Opus) and
`../fc_pfc_review_fable/build/pfc_review/REPORT.md` (Fable, own worktree). What changed is at the end of section 5.

**Third review, only of the changed areas (Opus, 2026-12-28, `build/pfc_review2/REPORT.md`): no blocker. Its fixes are in:**
1. No logic track over, under or within 0.3 mm of high voltage on the next layer (0.1 mm of insulation). Before: PFC_GATE_EN and 15 V at DC+ copper, DRV_DIS at two joints of the
   measuring chains. KiCad's DRC does not look between layers, so `tools/pfc/layers.py` checks it in every build, and the router keeps the distance.
2. Hard stops on the bars and 4.0 mm from board to plate (section 5). C117 on the main board had to move: done in 5.3 (section 12).
3. The 85 °C capacitors are now X7R / X7S (125 °C); only C19 at the connector is X6S (105 °C).
4. Firmware: active balancing pauses below 1.2 A (sections 8 and 9).
5. Junction temperatures corrected for the covered part of the plate (section 5).

**The plate floats, as on 5.1 and 5.2** (2026-12-28; the owner accepts it because the supply sits in the amplifier's enclosure and cannot be reached without taking it apart). Nylon screws
and insulating spacers at the brackets H4 / H9; no metal part may connect the plate to the chassis. See "Floating plate" in section 5.

**The 5 V of the main board stays below 5.4 V** (checked in the 5.2 schematic 2026-12-28), so the gate of Q12 (6 V absolute maximum) can run from it. PWM2 (ICE5AR0680AG) regulates 5 V directly
through R138 88.7k / R139 49.9k, 0.1 %: 4.88–5.12 V with the 1.76–1.84 V reference. Load steps add 0.03 V, start-up at most 2.4 % (simulated, `simulation/flyback/EEL19_DESIGN.md` 13.4):
5.25 V at worst. Not covered: a broken R138 or feedback, and ringing in the gate loop. Measure 5 V at start-up on the first 5.2 board, and the gate of Q12 on the first plug-in board.

**Files for JLCPCB written 2026-12-28**, not ordered: `kicad_pfc/fab/` from `tools/pfc/fab.py` (`--check` tells whether they fit the board). Start with `README.md` there. Before ordering:
- Rotations: no correction is known for EPC2019, ThinPAK and UCC33420. Compare with `ROTATION_CHECK.md` and the drawings (pin 1 in red) in JLC's preview.
- UCC33420RAQR, 5 per board, must be in the JLC parts library. Current sensor: ACS733KLATR-20AB-T, 1 per board, 4 at JLC on 2026-12-29. If it cannot be had when the board is ordered, fit the 5 V ACS37035KLACTR-020B5 (Digi-Key, more than 700 on 2026-12-29, owner) and upload the assembly files `_5V_sensor` (section 5).
- Order after 5.2 has been measured, so that findings from it can still go into this board.

**Screws: M3 x 10 cheese head, PEEK** (decided 2026-12-28), Essentra 20834456, DigiKey 145-20834456-ND, two per board.

## 1. What changes

| | 5.2 (sheet 05) | New |
|---|---|---|
| Topology | bridgeless dual boost | 4-level totem pole: 6 GaN FETs (fast leg) + 2 silicon FETs at 50 Hz (slow leg) |
| Removed from the main board | – | L1, L2, Q5, Q6, SICD1, SICD2, R93, R21, DRV1, DRV2 with their gate parts, and the two PFC shunt amplifiers |
| Kept on the main board | – | mains filter, R27 + RL1, DB1 (bus precharge), C28 / C29 / C37 / C56, VAC and DC-link measurement |
| Plug-in board | – | both legs, flying capacitors, inductor, current sensor, drivers and their supplies, flying-capacitor measurement, clamps |

The switch node, the flying capacitors and the inductor stay on the plug-in board, so only 50 Hz and DC power crosses
the connector. The main board keeps its rule of no DC+ / power GND on inner layers; the plug-in board needs inner power
copper to close the switching loops and is exempt.

### Is it better than the dual boost of 5.2?

**Not in efficiency, and this amplifier does not need it. It is built for the multilevel converter itself** (owner 2026-12-28).
Losses without the inductors (`simulation/pfc_fc/compare_dual_boost.py`; rough, nothing measured, the toroids of 5.2 are unknown):

| Power | 5.2 dual boost, 140 kHz, 200 µH | FC board, 300 kHz, 33 µH | of that fixed: resistors 0.45 W, driver supplies 0.4 W |
|---|---|---|---|
| 130 W (typical load of 5.1) | 1.7–2.6 W | 3.9 W | 0.8 W |
| 200 W | 2.4–3.4 W | 4.2 W | 0.8 W |
| 350 W | 3.9–5.5 W | 5.0 W | 0.8 W |
| 540 W | 6.2–8.5 W | 6.0 W | 0.8 W |

| Better with the FC board | Price |
|---|---|
| one 33 µH inductor instead of two toroids of about 200 µH | 244 parts, $87 at JLC plus consigned parts and assembly |
| ripple current 1.1 A at 900 kHz instead of 2.0–3.6 A at 140 kHz | firmware: balancing, dead-time correction, more protection; more ways to fail |
| switching steps of 133 V instead of 400 V; unbalanced capacitors put some of the ripple at 300 kHz | primary to 420V 820 Vpk instead of 778: TR3 cover, 13.0 mm |
| continuous current down to no load; the dual boost is discontinuous at light load | cooling plate 88 × 90 mm, 95 mm high |
| the SiC parts of 5.2 (C2M0160120D, C3D02060A) are obsolete, but have successors | |

- For efficiency alone, two 50 Hz MOSFETs in place of the return through DB1 would be simpler: about 1 W less at 350 W.
- 5.2 keeps the dual boost and stays the working supply. Measure its efficiency, mains current and interference: that is the reference for this board.
- Balancing resistors raised from 47k to 100k on 2026-12-29 (section 4), 0.7 W less. If the light-load loss matters later: a lower frequency at light load.

## 2. Operating point (350 W continuous, 540 W short peak)

| | Value | Basis |
|---|---|---|
| Power / mains / bus | **350 W continuous, 540 W short peak** (owner 2026-12-28) / 230 V (207–253 V) / 400 V | 5.2 review, findings 05 |
| Line current at 540 W | 2.35 A rms, 3.3 A peak (3.7 A at 207 V) | |
| Cell voltage | 133 V (150 V at a 450 V bus) | 400 V / 3 |
| FET switching frequency | **runs at 300 kHz** (900 kHz at the inductor; no fan, owner 2026-12-27); board stays sized for 500 kHz, first pulses at 140–200 kHz | section 3 |
| Inductor | **33 µH, Coilcraft AGP2923-333KL**; the 22 µH (-223KL) for 500 kHz has the same footprint | ripple 1.1 A pp with 33 µH at 300 kHz or 1.0 A pp with 22 µH at 500 kHz; section 5 |
| Flying capacitors | **3 × 220 nF each** (≥ 0.3 µF effective): CF1 3 × C3225X7T2W224K (1210, 450 V, 2.0 mm high, C342700), CF2 3 × C3216X7T2E224K (1206, 250 V, 1.6 mm, C342750) | owner 2026-12-27: up to 10 % ripple accepted. Ripple 11.5 V pp at 300 kHz, 6.9 V at 500 kHz (section 9). Was 2 µF in 2220 |

## 3. Smaller FETs and a higher frequency

Yes. At this current the loss is nearly all output charge (Qoss), not conduction, so the 5 kW FETs are the wrong size.
`simulation/pfc_fc/fet_frequency_study.py`, fast-leg loss in W at 540 W with 1.7 A ripple and 80 ns dead time:

| FET (200 V) | Rds(on) typ / max | Qoss | 140 kHz | 300 kHz | 500 kHz |
|---|---|---|---|---|---|
| EPC2304 (EPC91107) | 3.5 / 5 mΩ | 120 nC | 9.5 | 20.3 | 33.8 |
| EPC2215 (EPC9164) | 6 / 8 mΩ | 69 nC | 5.8 | 12.2 | 20.3 |
| EPC2207 | 15 / 22 mΩ | 23 nC | 2.5 | 4.8 | 7.8 |
| **EPC2019** | 22 / 42 mΩ | 20 nC | **2.4** | **4.5** | **7.0** |
| EPC2054 | 32 / 43 mΩ | 15 nC | 2.2 | 3.8 | 5.7 |
| EPC2012C | 70 / 100 mΩ | 10 nC | 2.9 | 4.0 | 5.4 |

- **EPC2019** (*proposed*): JLC C2836675, 457 pcs on 2026-12-27. EPC2054 is slightly better but was not found at JLC.
- **300 kHz** costs about 2 W more than 140 kHz and halves the inductor for the same ripple. **500 kHz** costs another
  2.6 W and takes the inductor from 33 to 20 µH.
- **Design case for layout and cooling: 500 kHz, 20 µH, 540 W, 207 V, 80 ns dead time = 7.6 W, 1.3 W per FET** (4.9 W at
  300 kHz with 33 µH). At 200 W and 230 V it is 5.3 W and 3.2 W.
- **Dead time starts at 80 ns, not 30 ns:** the delay of one Si8271 may be anywhere from 20 to 60 ns, so two drivers can differ by 40 ns. 80 ns costs
  0.4 W more than 30 ns at 300 kHz. Shorten it only after measuring the delays of the board. It needs dead-time correction in the firmware (section 9).
- At 500 kHz the driver's 30 ns minimum pulse is 1.5 % of the period, and its pulse distortion (8 ns maximum) is a
  tenth of the dead time. Limit the duty range and measure the dead time of each cell.
- **5 levels (a third flying capacitor) was studied and not taken** (owner 2026-12-27, `level_count_study.py`): 19 µH at
  300 kHz and 4.4 W, but two more FETs, drivers and supplies, about 11 × 38 mm more board, and two fast PWMs outside
  FPGA bank TR. The 4-level leg at 500 kHz reaches 20 µH without them.
- The model is a quasi-static estimate: warm Rds(on) = 1.6 × typical, no inductor, slow-leg, driver-supply or
  layout-ringing loss. Good for ranking, not for thermal sign-off.
- EMI: ripple at 900 kHz – 1.5 MHz is easier to filter than at 420 kHz, but unequal flying-capacitor voltages put a line
  at the FET frequency, inside the conducted band (starts at 150 kHz). Measure before relaxing the filter.

## 4. Power-up: the flying capacitors must stay small, or be clamped

DC+ charges through R27 and DB1 before the 5 V rail and the FPGA exist, while the flying capacitors are still empty.
The outer FETs (Q1H, Q1L) then block DC+ minus V(CF1). `simulation/pfc_fc/precharge_check.py`, all gates off,
EPC91107 divider values:

| Case | Peak on the outer FETs |
|---|---|
| divider only, 2 µF, 230 V | 194 V |
| divider only, 2 µF, 253 V | **214 V** (rating 200 V) |
| divider only, 4.4 µF, 253 V | **250 V** |
| 185 V clamp (worst-case SMBJ150A), 2 µF, 253 V | 185 V, about 9 mJ |

- **With 3 × 220 nF the clamps are no longer needed for start-up:** at 253 V the highest FET voltage is 163 V with 0.68 µF
  (nominal value, no DC bias loss) and 168 V with 0.33 µF. Keep the two SMB footprints on the prototype, unfitted.
- If they are fitted: SMBJ150A across Q1H and Q1L (C123818, breakdown 167–185 V). It does not conduct in operation.
- **Now: R27 = 100 Ω and balancing resistors of 100k** (owner 2026-12-29; `balance_resistor_study.py d`). The slower charging of the bus gives the flying capacitors time to follow.
  Highest FET voltage at power-up, 253 V, 0.73 µF, R316 and R326 in series; second value with 20 % less bus capacitance:

  | Balancing resistors | Loss | R27 47 Ω | **R27 100 Ω** | R27 120 Ω |
  |---|---|---|---|---|
  | 47k | 0.95 W | 160 / 172 V | 140 / 140 V | 139 / 139 V |
  | 82k | 0.54 W | 187 / 199 V | 147 / 159 V | 138 / 149 V |
  | **100k, 1206, 0.75 W** (C3960492) | **0.44 W** | **197 / 209 V** | **157 / 168 V** | 147 / 159 V |
  | 120k | 0.37 W | 206 / 217 V | 165 / 177 V | 156 / 167 V |

  - **The two values belong together: never fit 47 Ω (the part of 5.2) with 100k.** `check_schematic.py` compares both boards. R27 is an Ohmite TWW10J100E, 10 W, fitted by hand.
  - Inrush 3.6 A at most (was 7.6 A). The bus needs 0.30 s to 95 % and 0.44 s to 98 % (was 0.16 and 0.25 s).
  - **RL1 must be open whenever the bus is charged from low:** section 8, item 6.
  - 100 µA of leakage in one or two FETs adds 3 V. Light load with 8 ns driver errors and the trim paused: highest cell 145 V, as with 47k.
- *History, with R27 = 47 Ω:* one equal resistor, 47k, across each of the six FETs (owner 2026-12-27) replaces EPC's divider (32.4k / 36k / 133k / 105k /
  91k). With the gates off it settles CF1 and CF2 near 2/3 and 1/3 of DC+: cells of 123 / 114 / 113 V at 253 V, against
  95 / 102 / 154 V with EPC's values. `simulation/pfc_fc/balance_resistor_study.py`:

| Across each FET | Highest FET voltage at power-up, 0.66 / 0.73 µF | Loss, all six | One part, average / FET stays off |
|---|---|---|---|
| 33k | 140 / 145 V | 1.6 W | 0.27 / 0.54 W |
| 47k, 1206, 0.75 W (C2078731) | 156 / 161 V | 1.1 W | 0.19 / 0.38 W |
| 56k | 165 / 170 V | 1.0 W | 0.16 / 0.32 W |
| 100k | 193 / 198 V (rating 200 V) | 0.5 W | 0.09 / 0.18 W |

- **R316 and R326 are in series across CF2, without a joint with SW** (net BAL3, owner 2026-12-29); the other four stay one across each FET. With 47k and 47 Ω, highest FET voltage at power-up, 253 V: 155 V with 0.66 µF,
  161 V with 0.73 µF, as before; the two inner FETs see 141 V instead of 115 V. Switching without the trim, the cells move by 1–3 V. It saves 0.2 W.
  **The joint with C1P must stay:** without it the outer FETs reach 195 V with 0.66 µF and 200 V with 0.73 µF (rating 200 V).
- While switching, the resistors give a balancing current of (difference of two neighbouring cell voltages) / R, at any duty.
  With 47k that is slow (10 and 31 ms, with 100k twice as long) and weak against timing errors: 540 W with 8 ns driver errors and no trim deviates
  15 V with or without them. **They support the duty trim, they do not replace it.**
- More flying capacitance makes this worse: 1 µF gives 179 V. Stay at or below 0.7 µF nominal without clamps.
- The same happens after a mains dip that discharges the flying capacitors. Firmware must check VCF1 and VCF2 before
  every enable, not only the first.

## 5. Circuit blocks on the plug-in board

**Schematic V1 draft: 2026-12-27, `kicad_pfc/pfc_plugin.kicad_sch`**, 7 sheets, 244 parts, order numbers in `kicad_pfc/BOM.csv`.
Written by `tools/pfc/` (`gen_symbols.py`, `parts.py`, `gen_schematic.py`); `tools/pfc/check_schematic.py` compares every net with a
table written from this plan and the data sheets, runs ERC and recalculates the limits. What the schematic adds to the table below:

- 3.3 V is made on the board (TPS73033 from 5 V), so it can be tested alone. Connector pin 18 became GND.
- Trip latch in logic, without the FPGA: any fault turns all eight drivers off and PFC_OK low until PFC_GATE_EN goes low.
- Limits as calculated: ± 7.06 A, cells 163.8 V, bus 439 V (sixth comparator). Sensor fault at 10.8 A.
- Voltage scale 6.72 mV/V: 3 × 330k instead of 332k (only 5 pcs of the 0.1 % 1206 part at JLC).
- Pull-downs of the PWM, LF and enable inputs are on the plug-in board (4.7k and 10k).
- The enable / fault pins of the five UCC33420 share one 18k pull-up: a fault of one supply restarts all five and trips the latch.


| Block | Choice | Notes |
|---|---|---|
| Fast-leg drivers | 6 × Si8271GB-IS (C5200239, 58 pcs) | 3 V UVLO grade for 5 V GaN gates, separate on / off outputs, enable pin. The EPC91107 driver 1EDB7275F was not found at JLC |
| Gate resistors | 10 Ω on, 2.2 Ω off | EPC91107 start values |
| Floating supplies | 5 × UCC33420 (5 V, < 3 pF), Q1L from the local 5 V | **decided** (owner 2026-12-27): the owner orders them and consigns them to JLC, 5 per board plus spares. Not pin-compatible with the MPS MIE1W0505B (same 4 × 5 mm size, output pins mirrored, dV/dt immunity not stated) |
| Slow leg | 2 × IPL60R065P7 (C537016, 3000 pcs) | 600 V class, about 0.5 W. Needs the soft zero-crossing sequence: no hard commutation of the body diode |
| Slow-leg driver | UCC21520DWR, 15 V, 22 µF bootstrap | already used on 5.2. Both inputs active high, unlike EPC's IRS2183. The bootstrap must hold for 10 ms |
| Inductor | **AGP2923-333KL**, 33 µH ± 10 %, 2.3 mΩ, inductance −20 % at 9.2 A and −30 % at 10.3 A | *chosen 2026-12-27.* Ferrite with flat wire, through-hole, 27.4 × 17.0 mm, 23.8 mm high, 37 g, four extra mounting pins, 140 °C ambient. Not at JLC: buy from a distributor and consign or hand-solder. See below |
| Current limit | 2 comparators at **± 7 A** on the sensor output (6 A with an ACS37035) | the sensor's own fault output cannot be set below 10 A; it stays as the second limit. Section 9 |
| Current sensor | ACS733-20AB in series with the inductor; the 5 V ACS37035-020B5 fits as well | 66 mV/A, 1 MHz (below the 1.5 MHz ripple at 500 kHz: it reads the average, not the ripple), overcurrent output. See "Two current sensors" below |
| VCF1 / VCF2 | 2 op-amp difference amplifiers, **50 kHz**, 3.3 V supply, rail-to-rail (TLV9062) | **6.72 mV/V both** (495 V range): 3 × 330k and 6.65k, 0.1 %, 120 pF C0G across both 6.65k (200 kHz), then 1k / 3.3 nF (48 kHz) to the ADC. See section 9 |
| Cell overvoltage | 3 comparators at 165 V: VCF2, VCF1 − VCF2, DC+ − VCF1, **200 kHz pole, ≤ 0.5 µs to gates off** | small capacitors charge quickly, so the comparators need their own faster path: op amps with about 200 kHz, then 50 kHz filters only towards the ADC. The third needs a DC+ divider with the same scale and filter on this board |
| Protection | overcurrent, flying-capacitor overvoltage and supply faults combined into PFC_OK | PFC_OK low also blocks the drivers on the plug-in board itself, without the FPGA |
| Fuse | external slow-blow mains fuse, as on 5.1 and 5.2 | the board itself has none |

**Two current sensors** (2026-12-29, owner: ACS733 first, the board must also take the 5 V part). Allegro marks the ACS733 "not for new design" since 2025-03-28 and names the ACS37035 as successor:
same pins and package. Of that one only the 5 V version -020B5 was in stock; it gives 100 mV/A around 2.5 V. For it the board has:
- R7 / R8: supply `VSENS` of the sensor, of its fault divider R4 / R5 and of the limit divider R601–R603 from 3.3 V **or** 5 V. Never both. All three follow the same supply, so the limits do not move with it.
- R9 / R10: divider 0.662 at the output, so ADC and comparators see 66.2 mV/A and 1.655 V. At most 3.39 V at the ADC line; R6 limits the current into the card.
- Fitted with the ACS733: R7 and R9 as 0 Ω, R8 and R10 empty. The values for the 5 V part are `SENSOR_5V` in `tools/pfc/parts.py` (also in `PFC_FC_VALUES.md`); `check_schematic.py` checks them.
- **Current limit 6 A instead of 7 A with any ACS37035.** It answers in 0.45 µs typical and 1 µs at most (ACS733: 0.2 µs typical), and the divider adds about 0.15 µs (0.13 µs with R6 and C16, the rest from the 40 mm track; estimate). In a mains dip the core saturates during this
  time. Simulated, 7 A and 0.7 µs: 12.7 A (25 °C) / 19.3 A (hot). With the slower sensor at about 1.1 µs: 17.4 / 32.1 A at 7 A, but 13.7 / 22.4 A at 6 A. At 1.35 µs and 6 A: 16.6 / 30.5 A, cell 162 V;
  at 7 A it would be 188 V (`switching_study.py 12`). The largest normal peak is 5.4 A (load step at 207 V), so 6 A does not trip in operation.
- The -020B3 (3.3 V) needs only R602 8.06k. Not the ACS37002: other pins.
- Firmware: measure the zero before every start. With the 5 V part it moves with 5 V: 2.4 % is 0.6 A, a load step of 0.03 V 0.15 A.

**Why this inductor.** The switch node puts steps of about 133 V across it.
- The usual moulded metal-powder parts are not made for that: Coilcraft states 60 V for the XAL1510, Vishay 100 V for the
  IHTH-1125KZ and 50 V for the IHLP-2020. The moulded and iron-powder 33 µH parts at JLC state no voltage at all.
- The Bourns PQ2617BHA-330K and Coilcraft SER2918H-333KL are the same kind of ferrite part but lie flat on 28 × 28 mm and
  saturate earlier (−20 % at 8.7 A). They do not fit beside the fast leg.
- Loss: copper below 0.05 W. Core about 0.5–1 W, *estimated* from a swing of ± 23 mT at 900 kHz, not from maker data.
- The AGP2923 data sheet gives **no operating voltage** either. Ferrite and enamelled wire make it plausible (about 7 V per
  turn if it has some 18 turns, my estimate), but ask Coilcraft and measure its temperature in step 5.

**5 V budget:** the five supplies take 35 mA typical (75 mA maximum) unloaded, plus the driver load and the sensor:
allow **about 150 mA**. The flyback table assumes 0.2 A on 5 V today. Measure the real 5 V load on a 5.2 board first.

**Layout:** 6 layers, 1 oz (*proposed*; EPC's 8 × 2 oz carries nine times the current). Keep EPC91107P's placement:
each cell's two FETs face each other across its capacitors, with the drivers outside.

**Layout for 500 kHz:** per cell, capacitors directly between the two FETs, return on the next inner layer with thin
dielectric, no vias in the gate loop, small switch-node copper. Leave places for a snubber on each cell.

**Cooling: on the primary heatsink plate** (owner 2026-12-27), in place of Q5, Q6 and the SiC diodes. Q7 and Q19 of the
DAB stay on it. A bare board without a sink would run about 120 K above ambient at 500 kHz.
`simulation/pfc_fc/plate_thermal.py`, plate rise / GaN junction at **70 °C ambient** (the 5.1 design value):

**The plate for the real space (2026-12-28): 88 × 90 × 2 mm aluminium, no fins** (`simulation/pfc_fc/plate_2d.py`, with heat spreading in the sheet). The table below assumed 120 mm and
12 mm fins; neither fits: the isolated UART and the board edge leave 88 mm, and the capacitors begin 7.4 mm from the plate (14 mm is the distance to their middle). 350 W, 300 kHz, 70 °C:

| Plate | behind the FETs | junction | with 30 % |
|---|---|---|---|
| 88 × 45 mm | 150 °C | 163 °C | 184 °C |
| 88 × 75 mm | 118 °C | 132 °C | 146 °C |
| **88 × 90 mm** | **112 °C** | **125 °C** | **138 °C** |
| 88 × 90 mm, 8 fins 40 × 20 mm above the capacitors | 102 °C | 116 °C | 127 °C |

**The plate must be black anodised:** bare aluminium hardly radiates and gives 142 °C (159 °C with 30 %).

**Drawing: `kicad_5_3/cooling_plate/`** (2026-12-28; PDF 1:1 with brackets, bars, small parts and order of assembly, DXF of the plate), from `tools/pfc/plate_drawing.py`; dimensions in `tools/pfc/plate.py`, compared with both
boards by `check_fit.py`. There is enough room above the board (owner 2026-12-28); the plate needs 99 mm of clear height. Continuous 540 W would give 144 °C (161 °C with 30 %), so it stays a short peak. The older table, for comparison of frequencies and powers:

| Plate | K/W | 300 kHz, 200 W | 300 kHz, 350 W | 300 kHz, 540 W | 500 kHz, 350 W | 500 kHz, 540 W |
|---|---|---|---|---|---|---|
| heat into the plate | | 3.6 W | 5.0 W | 7.5 W | 7.4 W | 10.2 W |
| flat 120 x 30 mm (5.2 assumption) | 15.0 | 54 K / 136 °C | 75 K / 159 °C | 112 K / 199 °C | 111 K / 203 °C | 153 K / 249 °C |
| flat 120 x 45 mm | 10.6 | 38 K / 120 °C | 53 K / 137 °C | 80 K / 166 °C | 78 K / 170 °C | 108 K / 204 °C |
| **120 x 45 mm + 8 fins 12 mm** | 6.9 | 25 K / 106 °C | **34 K / 118 °C** | 51 K / 138 °C | 51 K / 143 °C | 70 K / 166 °C |
| same, about 1.5 m/s air | 3.1 | 11 K / 93 °C | 16 K / 99 °C | 24 K / 110 °C | 23 K / 115 °C | 32 K / 128 °C |

- The board stands in front of part of the plate; 75 % of the cooling of that part is counted as lost.
- With that plate 350 W continuous at 300 kHz would be 118 °C.
- A short 540 W peak from the warm plate gives 123 °C (139 °C with 30 %). The time constant of the finned plate is about 5 minutes; after many minutes at 540 W it is 138–141 °C.
- 70 °C is the air inside, not the plate: with fins the plate itself reaches about 105 °C at 350 W and 121 °C at continuous 540 W.
- **Thermal pad: 5 W/mK or better, 0.25 mm at most, at least 1 kV, usable at 150 °C.** The bar presses on the back of the die (2.6 mm²), so the pad decides: junction above
  plate at 540 W and 300 kHz 9 K with 0.20 mm / 8 W/mK, 17 K with 0.25 mm / 5 W/mK (table), 36 K with ordinary silicone (junction 157 °C, too hot).
- **500 kHz has no margin without a fan:** 143–145 °C at 350 W, 168 °C with the 30 % uncertainty (limit 150 °C). Stay at 300 kHz.
- Two 3 mm bars on the west face press on the FETs (below).
- 500 kHz also wants some airflow, one reason to run at 300 kHz (no fan). The 5.1 continuous load is about 130 W, with 540 W as a peak, and
  the plate takes minutes to warm up.
- The numbers are estimates (± 30 %); heat through the board into the plate is not counted. Measure the plate temperature in step 5.
- The FET side presses on the plate through an insulating pad that covers the FETs and the copper around them. The FETs sit
  at six potentials up to 400 V, so the pad needs a rated isolation voltage.
- **Floating plate** (2026-12-28). The pads are functional insulation, so aluminium bars and the pad above (at least 1 kV) are enough. In exchange the plate counts as live:
  - nylon screws and insulating spacers at H4 / H9, PEEK screws through this board;
  - at least 4.2 mm from the plate, its fins and screws to the chassis and every other earthed part, 11.1 mm creepage to the secondary, 13.0 mm to 420V;
  - if a pad fails the plate sits at up to 450 V and nothing trips. Put a "live heatsink" warning on it, and treat it as live on the bench with the enclosure open;
  - after assembly measure the resistance from the plate to the chassis and to the 400 V side: both open.
- *If the plate is ever earthed:* side A then needs basic insulation to plate and bars (it has 0.4 mm). Bars of aluminium nitride instead of aluminium (3 mm of solid insulation, about 1 K more),
  bonded to the plate, and an insulating film on the rest of the plate face. No plastic film over the dies: 50 µm of polyimide on 2.6 mm² is 159 K/W, junction above 200 °C.

**Position and outline** (from the 5.2 board file, KiCad coordinates in mm; *proposed*):

| | Value |
|---|---|
| Board | stands upright along the **west face** of the plate (plate x 6.7–8.7), FETs facing it, drivers on the other side |
| Length | 50 mm, y −37 to +13, **54.2 mm above 10 mm height** to carry the inductor |
| Plate | x 6.7–8.7, y −69.2 to 18.5, 5 to 95 mm above the main board |
| Bracket H4 (5.84, −40.13) | L 25 × 25 × 3, leg on the east face, foot west under the plate, x 3.1–11.7, y −43.1 to −37.6 (5.5 mm wide): the PFC board begins at y −37 |
| Bracket **H9 (13.0, 12.0)**, new on 5.3 | same profile, leg on the east face, foot **east**, x 8.7–15.6, y 8–16 |
| Fixing of both feet | M3 thread in the foot, **nylon standoff with stud from below**, 1 mm insulating spacer under the foot. No screw head on top: at H4 no screwdriver passes the plate, at H9 the head would touch the leg. No cut-out in the plate |
| H7 (3.37, 14.48) | **stays empty**: a screw head would stand 1.2 mm in the PFC board. If the chassis has a standoff there, remove it |
| Order of assembly | screw the PFC board to the plate first, then lower both: the PEEK screws are hard to reach behind CM4 and C117 |
| Height | up to 45 mm above the main board (bulk capacitors 45 mm) |
| Position in x | **4.0 mm from the plate** (bar 3.0 + die 0.8 + pad 0.2), board 1.6 mm: side A (plate side) at x 2.7, side B (west) at x 1.1 |
| Inductor | on the board's west side at its south end, x −22.6 to 1.1, y −0.1 to 16.9, 17–45 mm above the main board, inside the freed L1 area (x −32 to 1.7, y −4 to 17.7) |
| Spare area | the freed L2 area (x −32 to 1.7, y −52 to −30) |

**Placement trial 2, 2026-12-27, all 224 parts with real footprints: everything fits in 50 × 45 mm plus the tab.**
`tools/pfc/build_board.sh` places, routes, fills and checks `kicad_pfc/pfc_plugin.kicad_pcb` from the schematic, picture `kicad_pfc/placement.png`. Its checks pass
and KiCad's DRC finds no clearance or courtyard error and full agreement with the schematic.
Courtyards use 45 % of side A and 78 % of side B (inductor included). It replaces the first trial (`simulation/pfc_fc/placement_trial.py`),
which had two errors: the inductor terminals were mirrored, and some 60 small parts were only estimated.

- Voltage spacing used, pad to pad between parts: signals to nodes above 200 V 2.5 mm, power nodes 1.0 mm, neighbouring cell nodes 0.5 mm.
  Inside the EPC2019 land pattern it is 0.27 mm of copper under solder mask between drain and source; that is fixed by the die.
- The current sensor is turned round: its inductor pins now face the inductor terminal, its signal pins the free tab. AC1 moved to u 42.95.
- The inductor stands 0.5 mm over the upper board edge (top at 45.5 mm).
- Resistors and capacitors of the signal section are 0402, except the 0.1 % resistors (0603).
- The four measuring chains end far from the op amps (up to 40 mm of trace at 6.65k): route them between ground planes.
- **Two straight aluminium bars, 3.0 mm high and 3.0 mm wide, on the plate** (u 15.8–36.0, v 20.55–23.55 and 28.45–31.45), one over each row of three FETs. The FETs are at most
  0.82 mm high and the 1210 capacitors 2.0 mm, so a flat plate cannot touch the FETs. The bars leave room for all parts up to 2.7 mm.
- **Hard stops carry the screw force, not the dies.** Four insulating pieces (FR4 or PEEK) on the bars at u 19.5–25.0 and 27.5–32.0, where side A has no parts (checked by
  `place_check.py`). Height: measured die height on a soldered board plus the compressed pad, about 1.0 mm; order shims to match. Without them two M3 screws put some
  35–60 N on each die (estimate of the third review). **EPC allows 50 PSI, 0.9 N on this die** (How2AppNote012, which also uses spacers). So the pad must be soft: it has to
  reach its final thickness (0.25 mm at most) at less than 50 PSI, for example a 0.5 mm soft pad compressed to 0.20–0.25 mm, similar to that note.
- The bars are screwed to the plate from the east side with two countersunk **M2** screws each (M2.5 leaves too little wall in a 3 mm bar) and thermal grease; the two PEEK M3 screws through the board go into
  press-in nuts in the plate between the bars, tightened to 0.1 Nm.
- Side A: FETs, two of the three capacitors of each position, the six fast drivers, slow-leg FETs, current sensor, op amps and
  comparators. Side B: the third capacitors, the five UCC33420, UCC21520, sensing resistors, inductor and connector.
- Commutation loops 20–27 mm long, 8 mm high. The bars set the 8 mm: a milled comb instead of a straight bar would shorten it.
- Two unfitted clamp footprints fit as well.
- The inductor pins come through to side A, 1.7 mm of the 4 mm gap to the plate: trim them and carry the insulating pad over them.
- Op amps and comparators must be VSSOP-8: they sit in a 5 mm strip below the signal pins.
- The inductor's 37 g hang off an upright board. The two screws must carry it, not the connector.
- **C117 and DB1 must move on the main board.** The board leaves only 0.4 mm to C117 (20.5 mm high), and DB1 sits where
  the signal connector lands. Both fit into the freed L2 area.
- Critical routing: the three high-side PWMs and their 5 V must get from the connector to the top edge past the fast leg.
  Route them on an inner layer between ground planes at the quiet bus-capacitor end, not along the switch node.
- Not covered: the main-board sockets and 3D models of the new footprints.

**Switching cells routed, 2026-12-27** (`tools/pfc/route_power.py`; checks: DRC with the voltage spacing as design rules, 0 errors, every
net of the cells closed). **Slow leg and mains path routed the same day.** **PWM, driver enables and 5 V** as well (`tools/pfc/route_signals.py`). **Measurement, protection, 3.3 V, 15 V and GND** too (`tools/pfc/route_logic.py`): **no open connection, DRC clean** (`kicad_pfc/routed.png`).

| Layer | Use |
|---|---|
| B.Cu (side A) | cell copper, FETs, gate circuits |
| In4, 0.1 mm under B.Cu | GND under the three loops; under each gate circuit an island at the potential of its source |
| In3 | high-side PWMs at u 14.4–15.25, enables round the right side (u 37.55 / 37.85) and beside them the two flying-capacitor voltages (u 36.95 / 37.25), between 5 V and GND, AC2 at u 0.6–8.4 below v 25, gate of Q41 at u 5.6–8, low-voltage signals elsewhere |
| In2 | AC2 as on In3; DC+ from the bus capacitors to C4 and J2, right edge at u 14.0; 5 V in a U from J5 up the right side to the upper edge; 3.3 V under the measurement, beside the sensor and in the logic; GND shield between the switch node and the logic |
| In1 | slow-leg inputs from J5; GND along the upper edge, at the bus capacitors, connectors and the logic side of the slow-leg driver, and under comparator U62; none under the switching nodes |
| F.Cu (side B) | third capacitors, balancing resistors, isolated supplies, SW to the inductor |

- **Loop inductance of the copper, calculated from the filled board** (`simulation/pfc_fc/loop_inductance.py`; two capacitors of side A, FET package
  and capacitor inductance beyond short strips not counted): 1.3 / 1.2 / 1.45 nH for cells 1 / 2 / 3. With 0.21 mm prepreg 1.8–2.2 nH, without the GND plane 5.3–7.0 nH.
  **Order the stack-up with about 0.1 mm between the outer and the next layer**, not a 0.2 mm one (JLC06161H-3313, entered in the board file), and leave In4 whole under the cells.
- The plane costs 7–10 pF per node, at most 0.4 W together.
- Gate loops: driver, resistors and gate on B.Cu, return through the source island 0.1 mm below; first via 0.6 mm from the source pad.
- Spacing on inner layers: 0.5 mm, neighbouring cell nodes 0.3 mm. At the FET pads 0.25 mm; snubber joints 0.4 mm.
- Vias in pads at the FET supply capacitors and power parts: order them filled and capped (marked so in the board file). 250 vias are 0.4/0.2 mm, 96 are 0.5/0.3 mm.
- **AC2** goes from Q41/Q42 to J1 on In2 and In3 together, 16 vias in the drain pad of Q42: on the outer layers the source of Q42 and the
  logic side of the driver are in the way.
- **Mains path** J4 – U1 – L1 on side A only, kept to the pin side of the sensor (nothing under its middle).
- Narrowest copper (`tools/pfc/necks.py`, part of the build): mains 1.9 mm, GND from Q42 1.6 mm on side A (In4 in parallel), DC+ 2.1 mm on In2, SW to the inductor 1.8 mm, AC2 1.7 mm on each of two layers, 5 V 1.1 mm; at most 16 K (AC2)
  above the board at 2.6 A rms mains and 1.4 A bus (IPC-2221).
- Slow-leg driver: C46 moved to pins 9 and 11, the resistors of Q42 to its gate. The low-side gate circuits (Q12, Q42) count as GND for the spacing.
- **PWM:** the high-side ones go from J5 round the quiet end on In3, one via each, then along the upper edge on side A over GND; no crossings.
  For this **PWM2H and PWM2L changed places on J5 (now pins 5 and 4)**: high side in the lower row, low side in the upper row. They
  run beside the DC+ copper of In2, no longer under it; the 47 Ω / 47 pF at each driver is there for such noise. Look at these inputs first when the board is measured.
- Filter of Q12's PWM moved next to its driver on side B; 5 V capacitors of the high-side supplies turned to the 5 V pin.
- **Low-voltage nets** are routed by `tools/pfc/maze.cpp` (A* with negotiated congestion). It gets the spacing table of the design rules, may not enter the
  switching cells and keeps the amplifier inputs on In3 between the planes. 12 fixed starts, the best is taken; the result repeats exactly and is kept in `build/pfc` until
  something changes (13 s, otherwise about 100 s).
- **Switching noise in the measurement** (`tools/pfc/coupling.py`, part of the build, limit 15 mV; an estimate from the copper, not a field solution): the largest step is
  6.8 mV on VCF1, about 1 V of the 267 V capacitor voltage. The inputs of comparator U62 get at most 0.2 mV (61 mV before the fixes), the supply enable 18 mV (logic, limit 500 mV). An earlier routing without spacing errors had 176 mV.
- Moved for this: SW copper to the inductor 3.8 -> 1.8 mm wide (via positions for the logic under it), logic 0.7 mm to the right, R623 and R625 to the
  right edge, R613 to the end of its row, R601 / C601 / C602 from the logic to their comparator U61.
- The 100 nF of U51, U52, U61, U62 and U63 stand 1.2–1.5 mm from the supply pin (were 10–20 mm), that of current sensor U1 2.2 mm.
- Moved for the routing: balancing resistors of the high side 0.95 mm up; snubbers and the low-side supply capacitors turned round.
- **Fixes after the two reviews, 2026-12-28**
  - Two screw holes, 3.2 mm, at u 17.65 and 33.4, v 26.0, between the bars. **Screws: M3, PEEK (plastic), cheese head, 5.5 mm head at most.** A metal screw is not
    allowed: live copper starts 0.25 mm from the hole and lies under the head.
  - Spacing: C1P to C1N (267 V) 1.0 mm by rule, 1.8 mm on the board (was 0.55); joints inside the measuring chains by their real voltage; 1.0 mm outside and
    0.5 mm inside round the unconnected mounting pins of the inductor.
  - No GND under the mains pads of the current sensor (was 9 mm² at 0.1 mm); no PWM under the DC+ copper (was 13 mm²).
  - The overvoltage comparators stay: the ADC with its filter is too slow to save a FET. U62 moved away from the mains copper, over a GND plane, 22 pF at its four inputs.
  - 12 test pads (GND, 3.3 V, the measured voltages and current, trip level, enables, faults) on side B.
  - Resistors across the FETs 1206 0.75 W; capacitors of the measuring filters 1 %; R47 100k (10k drained the bootstrap); R622 from 5 V; snubber places 0603 (unfitted).
  - **Not done:** input filters for the five UCC33420 (no room).

## 6. J2 pin assignment

The mating pin on the Ti60 card is J1 with odd and even swapped. Ball and bank are from the card's `pin_assignment.csv`;
the ball-like names in `kicad_next/J2_PINOUT.md` are the 5.1 PDF names, not Ti60 balls.

| J2 | Card J1 | Ball / bank | New net | Dir. (FPGA) | Function | Board part |
|---|---|---|---|---|---|---|
| 27 | 28 | B12 / TR | PFC_PWM1H | out | Q1H, outer cell | 4.7k to GND |
| 30 | 29 | C12 / TR | PFC_PWM1L | out | Q1L | 4.7k to GND |
| 32 | 31 | D12 / TR | PFC_PWM2H | out | Q2H, middle cell | 4.7k to GND |
| 29 | 30 | A13 / TR | PFC_PWM2L | out | Q2L | 4.7k to GND |
| 31 | 32 | A14 / TR | PFC_PWM3H | out | Q3H, inner cell | 4.7k to GND |
| 34 | 33 | B14 / TR | PFC_PWM3L | out | Q3L | 4.7k to GND |
| 22 | 21 | A11 / translator | PFC_LF_H | out | slow leg, high side | R71 10k, kept |
| 33 | 34 | B11 / translator | PFC_LF_L (was PFC_PWM2) | out | slow leg, low side | R69 10k, kept |
| 19 | 20 | B10 / translator | PFC_GATE_EN (was PFC_PWM1) | out | enables all 8 drivers | 10k to GND |
| 23 | 24 | A4 / TL | PFC_OK | **in** | high = no fault and board present | R164 4.7k to GND |
| 20 | 19 | B3 / TL | BOARD_ID | **in** | low = 5.3; open on 5.2 (weak pull-up in the FPGA) | R168 1k to GND |
| 21, 25, 28 | 22, 26, 27 | A3, C5, C4 / TL | – | – | **3 spare** | – |

| J2 | Card ADC | New net | Was | Scale |
|---|---|---|---|---|
| 40 | ADA5 | PFC_IL_MEAS | GND | 66 mV/A, zero at 1.65 V |
| 42 | ADA4 | PFC_VCF1_MEAS | PFC_I1_MEAS | 6.72 mV/V, zero at GND, 50 kHz |
| 44 | ADA3 | PFC_VCF2_MEAS | PFC_I2_MEAS | 6.72 mV/V, zero at GND, 50 kHz |
| 47, 41 | ADB1, ADB4 | VAC_MEAS, DC_LINK_MEAS | unchanged | unchanged |
| 37, 39, 46, 48, 50 | ADB6, ADB5, ADA2, ADA1, ADA0 | GND | unchanged | **5 spare** |

Why this way:
- **All six fast PWMs are on one FPGA bank (TR), direct.** Same buffer type for each, no translator skew between them. This
  uses all six outputs Efinix recommends for the bank.
- **Direct pins are pulled up during configuration** (25 kΩ worst case). 10k to GND would leave 0.94 V, above the Si8271's
  0.8 V logic-low limit; **4.7k gives 0.52 V**. As a second barrier PFC_GATE_EN sits behind a translator that stays
  off until the design enables it.
- **PFC_OK fails safe:** a missing board or a dead supply reads as a fault (4.7k for the same reason).
- Line current and flying capacitors are on ADC A, VAC and DC link on ADC B, so a current sample and a voltage sample
  are taken at the same time. ADC A also serves DHB_I. At 1.5 µs per sample (NEXT_REVISION 4c) a 2 µs period has
  room for only one, so at 500 kHz the current is sampled every second period (250 kHz) and DHB_I and VCF1 / VCF2 use the
  other slots. VCF1 and VCF2 need one sample each per 32 µs (62.5 kS/s together), a quarter of those slots.
- The card needs no hardware change, but J1-24 changes from output to input in the FPGA project. **The new
  image must never run on a 5.2 board, nor the 5.2 image on the new one.**

**BOARD_ID:** every image, for 5.2 as well as 5.3, reads it before it drives J2-19, 22, 27, 29–34. A 5.2 image on 5.3 would switch the slow leg at PWM frequency and overload Q42. It only protects if both images test it.

**Pins reordered 2026-12-28** when the main board was routed: the order at J2 now follows the order at the plug-in connector, which takes 15 vias instead of 60.
Swapped only inside equal groups: the six PWMs in bank TR, LF_H and GATE_EN behind translators, PFC_OK in bank TL, the three measurements on ADC A.

## 7. Plug-in connector (chosen 2026-12-27)

Right-angle headers on side B of the plug-in board, pointing down into sockets on the main board.

| Group | Plug-in board | Main board | Rating | JLC stock 2026-12-27 |
|---|---|---|---|---|
| Power, one pair **per net**: AC2, DC+, GND, AC1 | 4 × PZ254R-11-02P-A40, 1×2, 2.54 mm (C42419921) | 4 × HX PM2.54-1x2P ZC H5.7, **5.7 mm high** (C46061761) | 2 × 3 A per net, against 2.6 A rms | 8,048 / 6,567 |
| Signals, 24 pins | X1321WR-2x12J-C40D18, 1.27 mm (C2881832) | X1321FV-2x12-C43D24, **THT**, 4.3 mm high (C2881755) | 1 A per pin | 733 / 51 (2026-12-28) |

- **Order along the edge** (u in mm): AC2 2.7, DC+ 10.95, GND 19.2, signals 30.5, AC1 42.95. The power nets are 4.0 mm apart from
  pad to pad, AC1 and the signals 2.9 mm. Between the signals and GND 1 mm is enough.
- **Pin rows of J5:** odd numbers are in the row next to the plastic, as on the XKB drawing (KiCad's own footprint has the rows the other
  way round), pin 1 at the GND end. Number the main-board socket from this, not from a library default.
- The 2.54 mm connectors are rated 250 V between neighbouring pins. That does not matter here: both pins of a pair are the same net.
- **Signal socket THT instead of SMD** (2026-12-28): it holds the upright board better, is the same series as J2 and lets lines pass between its pins. The SMD one (C2881860, 881 pieces) needs another footprint.
- **Power socket 5.7 mm** (2026-12-28): the tail of PZ254R-11-02P-A40 lies 3.18 mm behind its plastic (drawing), not 4.08 as first drawn. With the holes at v 9.08 a 5.0 mm socket would leave 0.9 mm of air; with 5.7 mm it is 0.2 mm and 3.8 of 4.0 mm of pin go in. `tools/rev53/check_fit.py` checks this. Try it with real parts before ordering.
- **Heights:** the plastic of each header rests on its own socket, so the holes are 9.1 mm (power) and 6.5 / 7.8 mm (signals)
  above the main board. Check with real parts before ordering boards. The common headers with 6 mm pins are too long for the 5 mm sockets.
- 2×2 power headers were tried and dropped: their second row lands under the low-side drivers.
- **Never plug or unplug with the bus charged.** Nothing in the connector makes ground first.

Signal pins (*proposed*):

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | PFC_PWM1H | 2 | PFC_PWM1L |
| 3 | GND | 4 | PFC_PWM2L |
| 5 | PFC_PWM2H | 6 | GND |
| 7 | PFC_PWM3H | 8 | PFC_PWM3L |
| 9 | GND | 10 | PFC_LF_H |
| 11 | PFC_LF_L | 12 | PFC_GATE_EN |
| 13 | PFC_OK | 14 | GND |
| 15 | 5 V | 16 | 5 V |
| 17 | 15 V | 18 | GND (was 3.3 V) |
| 19 | PFC_IL_MEAS | 20 | GND |
| 21 | PFC_VCF1_MEAS | 22 | GND |
| 23 | PFC_VCF2_MEAS | 24 | GND |

## 8. Control

1. Three PWM carriers 120° apart, one duty command. Dead time starts at 80 ns, **with dead-time correction in the duty** (section 9), and is tuned on the bench.
2. Current loop on PFC_IL_MEAS with duty feed-forward from VAC / DC link; slow bus-voltage loop.
3. Flying-capacitor balancing is **required**, not optional (section 9): duty trim per cell from VCF1 / VCF2, about 1 kHz
   bandwidth, trim ≤ 5 %, divided by the line current and with its sign; **paused below 1.2 A of current reference** (section 9).
4. Mains polarity comes from VAC_MEAS through a PLL (owner 2026-12-27: no polarity comparator, unlike EPC91107). The slow
   leg stays off in a window around zero, so noise or offset on VAC_MEAS cannot switch it into the wrong half-cycle.
5. Soft zero crossing: ramp the fast leg up before the slow leg switches over (EPC91107 guide, firmware appendix). **Never skip the ramp** (section 9, "Earth path").
   The ramp may begin at most **32 µs too early**; up to 100 µs too late does no harm. Aim about 30 µs late. 48 µs too early reaches the 7 A trip.
   After every start and trip, switch the slow leg on for the first time **at the mains crest** (30 V step instead of up to 190 V).
6. Start order: DC+ settled → VCF1 / VCF2 in window → relay closed → PFC_OK high → gate enable → bus ramp to 400 V.
   DC+ takes about 0.45 s with R27 = 100 Ω. **Open RL1 when the bus falls below 260 V** and go through the start order again: with the relay closed a returning mains charges the bus at once, and
   the outer FETs together then block 358 V minus VCF1; above 260 V VCF1 is still high enough (0.66 × the bus) to keep that at 186 V or less.
   At every restart preload the duty from VAC / DC link: one period with an old duty gives more than 10 A.
7. Trip limits: overcurrent **± 7 A** (6 A with an ACS37035; own comparators, 10 A sensor fault as second limit), bus 440 V, any cell above 165 V (comparator).
8. Mains dip: stop the gates, **drop the load**, restart only with the bus above the mains peak and the cells in window.

## 9. Switching simulation and the flying-capacitor measurement

`simulation/pfc_fc/switching_study.py` (model `fc_pfc.c`): switched model with dead time, timing errors, sampled control
and one period of delay. 500 kHz / 20 µH and 300 kHz / 33 µH, 2 µF, 540 W. "Deviation" is the largest error of VCF1 or
VCF2 from 2/3 and 1/3 of the bus. Timing error: ± 8 ns per driver, the Si8271 maximum, in the worst combination.

**Balancing is needed.** Highest cell voltage without the trim: 170 V at 300 kHz, 185 V at 500 kHz (deviation 25 and 38 V).
With perfect timing the capacitors do balance themselves, within 10 V.

**Dead time 80 ns needs correction in the firmware** (2026-12-28, `cap_size_study.py f`, 300 kHz, 207 V; the results above and below are for 30 ns and ± 8 ns). Without it the
current jumps to 6–9 A at the mains zero crossing, against a 7 A trip, and THD at 540 W is 12 %. Adding dead time / period to the duty with the sign of the current reference,
rising linearly up to 1 A, brings it back to 4.1 A and 5 %. At 200 W THD stays near 20 %, so the correction needs tuning on the bench.

**Active balancing stays on, but pauses below 1.2 A of current reference** (`cap_size_study.py g`; it was 0.3 A). The balancing shifts the duty by the sign of the current. Near
the zero crossing the ripple reverses the current within a period, and then the balancing itself pushes the capacitors apart. Highest cell voltage over all 64 combinations of early and late
drivers, 0.33 µF, 207 V:

| Driver delays | Load | paused below 0.3 A | **paused below 1.2 A** |
|---|---|---|---|
| 20 ns apart | 540 W | 151 V | **152 V** |
| 20 ns apart | 200 W | 167 V | **146 V** |
| 40 ns apart (data-sheet extreme) | 540 W | 159 V | **164 V** |
| 40 ns apart | 200 W | 179 V | **155 V** |

The trip is at 165 V, the FETs are rated 200 V. Measure the delays of the six drivers on the first board and take the fixed part out in the PWM; that gives back the margin.

**Measurement bandwidth for balancing: at least 3 kHz.** Deviation at 500 kHz, load step 200 → 540 W:

| Balance loop | 300 Hz pole | 1 kHz | 3 kHz | 10 kHz | 30 kHz |
|---|---|---|---|---|---|
| 300 Hz | 12 V | 11 V | 11 V | 11 V | 11 V |
| **1 kHz** | 45 V, unstable | 8 V | **6 V** | 6 V | 6 V |
| 3 kHz | 40 V, unstable | 15 V | 8 V | 7 V | 7 V |

More than 3–10 kHz gains nothing. One sample per capacitor every 64 µs is as good as every 4 µs (3.9 against 3.6 V).

**Protection sets the bandwidth: 50 kHz.** With a dead driver and no trip a FET sees over 320 V. The trip level is 165 V:

| Pole | simulated dead driver | bound, 3 A at 45° | bound, 10 A at 45° |
|---|---|---|---|
| 3 kHz | 173 V | 247 V | 438 V |
| 10 kHz | 168 V | 191 V | 252 V |
| 20 kHz | – | 179 V | 212 V |
| **50 kHz** | 166 V | **172 V** | **188 V** |

The bounds are calculated (slope 2·i·(1 − d) / C, filter delay plus 1.5 µs) for a current loop that holds the current. At
10 A one ADC sample per 16 µs is too slow, hence the comparators. A FET that fails **short** discharges a capacitor
within the switching edge; no measurement protects against that.

**Op-amp input range:** the upper capacitor terminals reach the full bus. At 450 V, 10 mV/V puts 4.5 V and 15 mV/V 6.7 V on
the op-amp input, too much for a 3.3 V supply; 6.67 mV/V gives 3.0 V. One ADC step is 30 mV. 0.1 % resistors leave up to
0.4 % of the common-mode swing (about 1 V), included in the simulation. EPC's VCFLY2 filter (about 80 Hz) is too slow here.
The 1 MΩ inputs do not raise the start-up voltages of section 4.

**Smallest flying capacitance** (`cap_size_study.py`, 540 W at 207 V, both capacitors equal, effective value; the results above
are for 2 µF):

| Effective | Ripple 300 kHz | Ripple 500 kHz | Dead driver, 165 V trip (calculated, 200 kHz / 0.5 µs) | same, 50 kHz / 1.5 µs |
|---|---|---|---|---|
| 2 µF | 1.9 V pp | 1.1 V pp | 167 V | 171 V |
| 0.47 µF | 8.1 V | 4.9 V | 172 V | 191 V |
| **0.33 µF** | **11.5 V** | **6.9 V** | **175 V** | 202 V |
| 0.22 µF | 17.2 V | 10.3 V | 180 V | 220 V |
| 0.15 µF | 25.1 V | 15.1 V | 187 V | 246 V |

- 10 % is taken of the 133 V cell voltage, 13.3 V pp. That needs **0.28 µF at 300 kHz and 0.17 µF at 500 kHz**.
- The highest ripple is where the duty is 2/3 or 1/3: i / (3 f C) with the current at that point (3.4 A). hVHDL_ode's 4-level
  modulator and rk5 solver (`run_ode_check.sh`) gives 5.9 V at the crest for 0.33 µF and 500 kHz; the formula there gives 6.0 V.
- 3 × 220 nF, with 0.33 or 0.66 µF effective in any mix: cells ≤ 156 V with 8 ns timing errors, 207–253 V, load step and mains dip.
  Balance loop 1 kHz, one sample per 16–32 µs. With 0.22 µF and a sample every 64 µs the loop is unstable.
- A dead driver together with 10 A would still reach about 204 V. That is two faults at once; the 10 A trip acts as well.
- **To check:** the DC-bias loss. 50 % is assumed; TDK's curves could not be downloaded. With more than 55 % loss the ripple
  at 300 kHz passes 10 %.

**Earth path at the zero crossing** (2026-12-28, `zero_crossing_earth.py`: whole mains filter, Y capacitors, C64 / C66, DB1; question of the Fable review). GND of the PFC jumps 400 V against the mains at every
zero crossing, which 5.2 did not do, and drives C82 and the stray capacitance through CM4 and CM1:

| | Earth current, peak / rms | Common-mode current of the chokes |
|---|---|---|
| 5.2, dual boost | 0.7 / 0.43 mA | |
| **soft ramp (0.33 ms), 50–540 W, 207–253 V, plug either way** | **10–13 / 0.9–1.2 mA** | **10–13 mA** |
| soft, 2 nF of stray capacitance | 13 / 1.3 mA | 13 mA |
| soft, 5 nF stray, or C82 10 nF | 28–33 / 3.1–3.7 mA | 27–33 mA |
| no ramp | 219 / 12 mA, or overcurrent trip from 350 W | 216 mA |

- **No change on either board.** The chokes saturate at roughly 50–90 mA (estimated from their size, no maker data); the usual limit for earth current of an earthed appliance is 3.5 mA.
- Interference of the crossing itself from 150 kHz up: about 20 dBµV at the mains with the ramp, 62 dBµV without. The switching noise of the fast leg is not in this model.
- **Do not enlarge C82**: with 10 nF or 5 nF of stray capacitance the ripple of the ramp meets the resonance with the chokes. Measure the capacitance from primary GND to earth (all supplies off): below 2 nF.
- The ramp leaves a 28 kHz ringing of some mA on the earth wire, 100 times a second. Look for it as hum in the amplifier.
- Not in the model: saturation, capacitance of the switch node to earth.

**Also found**
- Zero crossing: no hard switching of the slow leg with the fast-leg ramp. THD 1.8 % at 300 kHz and 4.3 % at 500 kHz
  (11 and 15 % at 200 W), control not tuned.
- Mains dip of 20 ms at the crest with the full load on: the bus falls to about 300 V, below the mains peak. The returning mains drives
  20–22 A through the inductor, a cell reaches 175–179 V and the 500 kHz case trips again. With the load cut to 100 W: bus ≥ 378 V, cells
  ≤ 143 V, 10–12 A, clean restart.
- Load release 540 → 200 W: the simple bus loop lets the bus reach 451 V (cells 154 V), above the 440 V trip. Needs a fast
  overvoltage branch in the bus loop.
- At 500 kHz with the current sampled every second period, a 12 kHz current loop oscillates against the mains filter (30 µH and
  more with 1 µF); 6 kHz is stable. The real choke leakage is not known.

**Saturation of the chosen inductor** (section 11 of `switching_study.py`: 300 kHz, 33 µH following the data sheet curve, 0.33 µF, 0.7 µs from
threshold to gates off). "Hot" assumes saturation at 20 % lower current:

| Case | 7 A trip | 10 A trip |
|---|---|---|
| 540 W at 207 V | 4.2 A peak, no trip | |
| step 200 → 540 W at 207 V | 5.4 A peak, no trip | |
| mains dip, constant inductance | 11.2 A | 13.1 A |
| mains dip, 25 °C | 12.7 A | 18.0 A |
| mains dip, hot | **19.3 A** | **31.1 A** |

The current rises on during the 0.7 µs and the core saturates, so the trip level counts more than the saturation current. EPC2019 allows
45 A pulsed at 25 °C. Hence the 7 A comparators; no cell exceeds 150 V with them. Longer delays: section 12 of the script and "Two current sensors" in section 5.

Limits: ideal switching (no ringing), a bus loop and mains filter of my own choice, constant capacitance.

## 10. Steps

| # | Step | Done when |
|---|---|---|
| 1 | Switching simulation of both legs at 300 and 500 kHz: balancing, zero crossing, mains dip, start-up with clamps | **done 2026-12-27** (section 9): below 200 V with trim, comparators, clamps and load drop. Zero crossing repeated with the real mains filter and the earth path 2026-12-28; dips and load steps not yet |
| 2 | Measure the 5 V load on a built 5.2 board | ≥ 150 mA is free, or the 5 V supply is enlarged |
| 3 | Fix the parts: DC-bias curve, sensor, consigned parts, finned plate; inductor, connector and placement trial **done** (sections 5 and 7) | BOM with stock dates |
| 4 | Plug-in schematic (**V1 draft 2026-12-27**, ERC clean); footprints, placement and **all routing done 2026-12-27**, two reviews and their fixes 2026-12-28; fab files and 3D models open | ERC / DRC clean, loop review against EPC91107P |
| 5 | Prototype alone from an isolated DC supply: 60 V, then 400 V; then low-voltage AC | waveforms and temperatures match section 3 at 300 kHz / 33 µH, then at 500 kHz / 22 µH |
| 6 | Main-board revision: remove the old PFC, add sockets, J2 changes (**schematic and board drawn 2026-12-28**, `kicad_5_3/`, section 12) | `tools/rev53/check.sh` passes; order only after step 5 |
| 7 | Full power on mains through an isolation transformer; conducted EMI | 540 W at 207–253 V |

The plug-in board is built and tested (step 5) before the main board is ordered.

## 11. Decisions

Decided by the owner on 2026-12-27: 4 levels, 500 kHz sizing, **540 W without extra headroom**, consigned UCC33420, cooling on the
**primary heatsink plate**, no mains polarity comparator, **no fan** (so 300 kHz with 33 µH).
Decided on 2026-12-28: the board is built for the multilevel converter itself, not for efficiency (section 1).

Open:
1. Is 70 °C still the right ambient? Estimated junction without a fan at 300 kHz with the 88 × 90 mm plate: 125 °C at 350 W continuous (limit 150 °C).
2. Coilcraft's answer on the operating voltage of the AGP2923.

## 12. Main board 5.3 (`kicad_5_3/`, started 2026-12-28)

Made from the 5.2 files by script; `kicad_next/` and `tools/next/` are not touched. "5.3" is a working name.

```
python3 tools/rev53/gen_schematic.py     # 5.2 sheets, with 04, 05, 09 and 10 replaced by tools/rev53/sheets
tools/rev53/build_board.sh               # board from the 5.2 board, about 1 minute
tools/rev53/check.sh                     # all checks, about 35 s
```

| | |
|---|---|
| Out | 35 parts: L1 L2 Q5 Q6 SICD1 SICD2 R93 R21, both gate drivers with their parts, both shunt amplifiers |
| In | J11 AC2, J12 DC+, J13 GND, J14 AC1, J15 signals, R164 (4.7k at PFC_OK), R165–R167 (1M at the three ADC lines), R168 (BOARD_ID), hole H9 |
| Sockets | x −0.15 (power), x 0.035 / −1.235 (J15 odd / even); y = −37 + u. J15 has the pin numbers of the PFC board, mirrored against the socket drawing |
| Moved | C117 4.6 mm west; C64 and DB1 to the old L2 area; C66 under the PFC inductor (17 mm free); R47, R50, R69, R71, C79 |
| Names | **AC1 and AC2 have changed places** against 5.2 (same copper): the PFC board wants AC2 north and AC1 south. VAC_MEAS is now positive while AC1, the line of the inductor, is positive |
| Signals | PWMs and enables in one lane on In2 between GND and 3.3 V, IL / VCF1 / VCF2 5 mm south of them, straight to the ADC pins |
| GND | planes In1 and In4 now reach under J15; J13 on both outer layers. No DC+ on inner layers |

Checked in simulation: **C64 and C66 (47 nF from the mains lines to GND) can stay.** At 50 W and 350 W nothing changes between 1 nF and 94 nF, as long as the slow leg switches softly at the zero crossing (section 8).

**VAC_MEAS divider: 0.1 % resistors** (owner 2026-12-28). With the totem pole both mains lines rise to 400 V above GND in one half cycle. The 1 % resistors of 5.2 (R47 R48 R79 R50 R51 R52 1M, R49 R80 12k) would turn this into an
error of typically 4 V, at worst 16 V, that changes with the half cycle; the slow leg stays off within ±17 V of zero. Now RT0805BRD071ML (C706228) and RT0603BRD0712KL (C326735), same footprints: 0.4 V typically, 1.6 V at worst, 3.6 V with 50 K of drift all in the wrong direction (resistors only, without the offset of U8).

**420 V against primary GND: 13.0 mm instead of 11.1 mm.** With the totem pole primary GND lies 400 V below the earthed neutral for a whole half cycle, so 420V sees 820 Vpk (860 V at the 440 V trip) and
√((420² + 820²) / 2) = 651 Vrms; 5.2 has 778 Vpk and 552 Vrms. The board keeps 13.0 mm now (`check_isolation.py`, rules in `tube_psu_5_3.kicad_dru`). ISO_GND (283 Vrms), and with it ISO2, the heater and the UART stay within
their figures. **TR3: `kicad_5_3/WINDING_TR3.md`** (2026-12-28,
voltages from `simulation/pfc_fc/working_voltage.py`). Its pins see at most 502 Vrms (10.0 mm), so the 11.1 mm of the 5.2 guide stay enough; only the 420V pads of C16, C89 and C90 beside it need 13.0 mm to the core.
New: three layers of tape over the secondary half of the core, no metal clamp, wire rated 1000 Vrms / 1414 Vpk, partial-discharge test at 1.3 kVpk. Turns, inductance and gap do not change. TR1 needs no change (494 Vrms, 795 Vpk at worst).

**Fixes after the reviews of 2026-12-28 (Opus and Fable)**

| Finding | Fix |
|---|---|
| Bracket at H7 stands where the PFC board stands | new hole H9, H7 stays empty |
| Plate of the plan does not fit | 88 × 90 × 2 mm (section 5) |
| Power headers 0.9 mm over their sockets | sockets 5.7 mm high |
| 420 V working voltage | planes, 3.3 V and GND vias of C98 moved, 13.0 mm |
| GND test pad of the PFC board 0.9 mm above bare DC+ | DC+ and AC1 copper cut back, at least 1.5 mm now |
| AC2 copper 1.25 mm wide at one place | 3 mm |
| C17 of the PFC board between two sockets | moved beside J5 |
| C79 X5R (85 °C) beside the plate | X7R, 0805 (C354262) |
| DB1 with two GND vias; J13 / J15 GND hard to solder | four vias; thermal spokes |
| ADC inputs float without the PFC board | R165–R167, 1M (0.1 % of error with the 1k in front) |
| 19 vias of 0.2 / 0.25 mm | all 0.3 mm |
| 5.2 image on 5.3 | BOARD_ID on J2-20 |

`check_fit.py` (heights, brackets, plate, bare copper between the boards) and `check_isolation.py` are new; neither problem was visible to the checks before.
