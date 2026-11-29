# P1: power stages (mains input, EMI filter, inrush, PFC, DC link, heater LLC, DAB, gate drivers)

Read `kicad_next/review/preorder/README.md` first: it holds the rules, the given decisions and the findings format.
Output: `kicad_next/review/preorder/findings/P1_power_stages.md`.

## Scope

**Sheets:**
- `05_pfc` (`tools/next/sheets/sheet05.py`)
- `11_startup` (bulk caps)
- `06_heaters`
- `07_dhb`
- `02_dhb_gate_drive`
- the PFC drivers DRV1 / DRV2 and their parts on `09_ac_measurement`

Old background checklists: `review/05`, `06`, `07`, `02`. Their numbers are stale; see the README.

**Operating point (from the design documents; verify it rather than trust it):**
- 230 V mains (range 115 … 264 V);
- bridgeless dual-boost PFC, about 540 W, 140 kHz, L1 / L2 about 200 µH;
- DC+ 400 V;
- DAB 400 V → 420 V, about 400 W;
- heater LLC 6.3 V, 65 … 95 W.

## A. Netlist: every power part on the right pins

Start with `rv sch sheet 5`, `rv sch sheet 6`, `rv sch sheet 7`, `rv sch sheet 2` and `rv sch sheet 11`. Use
`rv sch ref …` for single parts.

- **A1.** Q5 / Q6:
  - pins 1 G, 2 D, 3 S;
  - drain on PFC_DRAIN_1 / _2;
  - source on the shunt R93 / R21 through "PFC CURRENT 2+" / "3+".
- **A2.** SICD1 / SICD2:
  - footprint `TO-220-2_Vertical_KA`;
  - pin 1 (cathode, tab) on DC+;
  - pin 2 on the drain.
  - Check the footprint file itself (`lib/` or `kicad_next/` footprint library): pad 1 is at the tab side, as for a
    C3D02060A. Fetch the C3D02060A datasheet for its pin-out.
- **A3.** Q7 / Q19 (primary) and Q8 / Q21 (secondary), IPA60R280CFD7 (G-D-S):
  - drains and sources form the two half bridges as in 5.1;
  - compare with `rv sch cmp51 7`.
- **A4.** Q10 / Q11 (TO-252) and Q1 / Q2 (LFPAK56 SR): the gate, drain and source nets are right.
- **A5.** DB1, and the polarity of every polarised capacitor: C28, C29, C37, C56, C73, and those on sheets 6 / 7.
  Pad 1 is + on the board footprint.
- **A6.** Every difference against 5.1 shown by `rv sch cmp51 N` for N = 2, 5, 6, 7, 11 is explained by a row in
  `kicad_next/CHANGES_5_2.md`. List any unexplained difference as a finding.

## B. Ratings (datasheets fetched now)

For each part: the worst-case stress (show the inputs), the rating with its source, and the margin.

- **B1.** Q5 / Q6 (C2M0160120D, and the C3M0160120D substitute):
  - V_DS at DC+ max plus ringing;
  - I_D peak about 4.6 A;
  - V_GS 15 V / 0 V from the UCC27511A, against the recommended drive.
- **B2.** SICD1 / SICD2 (C3D02060A, and the DSC04C065 the owner may fit): V_RRM against DC+ max.
  - Find DC+ max from the firmware over-voltage limit if it is documented (J2_PINOUT.md); otherwise use 450 V.
  - Then the peak and average current.
- **B3.** Bulk capacitors C28 / C29 / C37 / C56 and C73:
  - voltage against DC+ max;
  - ripple current at 2 × 50 Hz plus the HF current, against the rating.
  - Hold-up is a note only.
- **B4.** IPA60R280CFD7: V_DS against 400 V / 420 V plus ringing, and the dv/dt rating against the simulated
  62–81 V/ns (DAB_SIMULATION.md 2.9).
- **B5.** X capacitors:
  - C86 / C117 TDK B32923C3105M026: X2 class, rated voltage, pitch against the footprint;
  - C38 is the owner's 680 nF X2. Rating and pitch are CANNOT VERIFY unless documented; state what has to be true
    (X2, ≥ 275 VAC, 22.5 mm pitch, fits between CM1 and CM4).
- **B6.** R4–R6, 110k 1206 (C17904):
  - check how they are connected (series / parallel) in the netlist;
  - voltage per resistor at 264 V × √2;
  - power at 264 V against the 1206 rating and its limiting element voltage.
- **B7.** Inrush:
  - R27 (pulse energy of charging the bulk caps through it at 264 V peak; compare with the part's pulse rating if
    available, otherwise "as 5.1");
  - RL1 contact rating against the input current at 115 V / 540 W;
  - Q9 (BSS138) drive of the RL1 coil.
- **B8.** Shunts R21 / R30 / R83 / R93 (5 mΩ, 2012): RMS current in each, power against the rating.
- **B9.** Heater LLC: the resonant caps 4 × 3.3 nF C0G 630 V (voltage at f_min and full load, if computable from
  the documents); Q1 / Q2 V_DS.

## C. EMI filter and X-capacitor discharge (stages 18d / 18e)

- **C1.** Run `python3 simulation/emi_filter/fit_check.py` and `python3 simulation/emi_filter/x_cap_study.py`.
  - Confirm the model agrees with the bench sweep in `simulation/hVHDL_ode/misc/` (±3 dB from 1 to 200 kHz).
  - Confirm that "1u / 680n / 1u" gives about −7.5 dB at 140 kHz against "5.1 as built".
  - Check the model topology against the netlist order: mains → R27 / RL1 → C86 → CM1 → C38 → CM4 → C117 → L1 / L2.
- **C2.** Compute the discharge time independently (not with `x_cap_study.py`):
  - capacitance: C total 1 + 0.68 + 1 µF; also with every cap at +20 %;
  - the R4–R6 string in parallel with the 6 MΩ VAC divider (check the divider's value in the netlist);
  - 60 V within 2 s from 264 V × √2 (IEC 62368-1 5.5.2.2).

  Also check that the numbers in CHANGES 6.12 / RESOLUTIONS 05 F5 (1.49 / 1.62 / 1.94 s, 70 mW) are right.
- **C3.** Filter output impedance peak (about 16 Ω) against the PFC input resistance, using the Middlebrook
  criterion. This is a note unless it is worse than 5.1.
- **C4.** The parts table, the netlist and the board agree on C86 / C117 / C38 / R4–R6:
  - `rv sch part C38`;
  - `python3 kicad_next/review/tools/parts_table.py board | grep -E "C86|C117|C38|R4|R5|R6"`;
  - C38 must have no LCSC number and must not be assembled.

## D. Gate drive

- **D1.** DRV1 / DRV2 (UCC27511A):
  - VDD source and voltage;
  - decoupling C79 / C80 at the VDD pins (stage 14f);
  - OUTH / OUTL resistors and pull-downs;
  - input threshold against the card's 3.3 V PWM.
- **D2.** DRV5 (primary DAB) and DRV6 (secondary):
  - bootstrap diode and capacitor sizes;
  - C141 at DRV6 VDDB pins 11 / 9 (stage 15a);
  - dead-time resistor gives 200 ns (datasheet formula);
  - the DAB_DIS / enable path.
  - Note that DRV5's A = high side and B = low side (given decision): check that the nets follow it.
- **D3.** Q10 / Q11 driver (DRV3) and the SR driver (DRV4): supply, bootstrap and gate resistors, unchanged from
  5.1 or explained in CHANGES.

## E. Things the reviews may have missed

Spend the rest of your effort on the power path as a whole:

- every power net has exactly the parts it should;
- no floating gate;
- no missing pull-down;
- no part with a value that disagrees between sheet note, parts table and board;
- every changed value since `ecf0024` (`git diff ecf0024 HEAD -- lib/jlc_parts_next.csv lib/part_map_next.csv`)
  follows from a stage section in `kicad_next/README.md`.
