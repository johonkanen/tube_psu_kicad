# Pre-order findings: P4 layout / mechanical  (reviewer: Claude Opus 5.5, 2026-11-29, commit 8c86a96)

## Verdict
**GO after document fixes**: (1) record an owner fit check of the 1 µF X capacitors C86 / C117 against C84, CM1, C64, C66 and DB1 before the PCBA order (F1), and correct the stage-18d claim "inside the 11.5 mm outline, so it fits"; (2) refresh the stale stage-16a loop figure (F5).

I found no blocker in the copper. Every claim of stages 13a … 17b re-measures as written, to within 0.02 mm. The mounting holes and the outline match 5.1 (`make_board.py --check` OK). The DRC residue is courtyard-only, apart from the X-capacitor outlines that 5.1 also had. The heatsink-line back faces agree with the 17b table to within 0.015 mm. The commutation loops are equal to or better than 5.1, except the heater bridge (path 1.6×, area 1.1×, soft-switched; unchanged since review 11). The one item worth acting on before ordering is mechanical: at TDK's maximum body width of 11.0 mm, C86 / C117 overlap the datasheet-maximum bodies of C84 (1.25 mm), CM1 (0.78 mm) and C64 / C66 (0.52 mm), and C117 sits on DB1's leads. JLC fits all of these through-hole parts.

Method: `rv guard` (no tube_psu KiCad job, no lock file; only the ac_psu DRC and MCP servers), cache `/tmp/tube_psu_review_1000` (fresh, built by the orchestrator), `rv bq` / `rv bq51`, `drc_summary.py`, one `tools/p2k/bin/kipy tools/next/make_board.py --check` (foreground, read-only). Scratch scripts are outside the repository, in the session scratchpad: `c3_couple.py` (sensitive nets near switch nodes), `fab.py` / `d1.py` (Fab outlines from the board file, DRC pairs against 5.1). HEAD 8c86a96 is 62c4bba plus the checklists only (`git show --stat 8c86a96`: 7 files under `kicad_next/review/preorder/`).

## Checklist results
| Item | Verdict | Evidence |
|---|---|---|
| A1 | PASS | `rv bq net DHB_HI_SOURCE_SEC`: vias 1 × 1.0/0.5 (62.8, −49.2) + 3 × 0.8/0.4 at (62.8, −48.1), (62.0, −49.6), (61.2, −49.6) = **4 on the Q8.2 path**, plus the 2 × 0.6/0.3 driver / C46 branch. B.Cu w 0.75 mm piece is 1.65 mm long. `neck … B.Cu 68.875 -41.949 62.8 -49.2` = 0.75 mm. Q21.3 F.Cu exit 1.2 mm (`neck … F.Cu 54.675 -41.949 69.5 -61.8` = 1.19) |
| A2 | PASS | R30 pad 1 (−11.2, −80.4), 0.35 × 2.0 mm, B.Cu. Kelvin path (track list from `b52.json`): B.Cu 0.2 mm (−11.1, −79.6) → (−11.1, −72.5) → (−9.3, −70.7) → via 0.5/0.3 (−9.3, −69.9) → In2 0.2 mm → (0.2, −56.1). The Q10 trunk (0.8 mm) ends at (−12.0, −79.8) in the B.Cu pour west of the pad. The Q10 via (−12.8, −68.6) has no In2 track. The tap sits on the pad tip (x −11.1 is inside −11.375 … −11.025) |
| A3 | PASS | `rv bq dist RES_IN IN2`: F.Cu **3.197 mm** at (−61.411, −11.457) / (−58.992, −9.367); In1 8.609, In4 11.843, B.Cu 12.972. 5.1 F.Cu 8.610 (worse than 5.1: P3 territory, functional L–N) |
| A4 | PASS | DC+ `neck F.Cu C73.1 (9.863,−14) → C56.1 (20.2,−17.2)` = **2.48** (5.1 3.14). `xsec DC+ F.Cu x 13.0` = **5.27** (5.1 5.49). SICD2.K → DB1.2 5.49. DB1.2 → C73.1 2.00. SICD1.K → C56.1 5.10. PFC_DRAIN_1 `neck Q5.2 → SICD1.A` = **3.13** (`xsec x 9` 4.60; 5.1 4.55 F + 4.55 In1). Loops: `rv bq loop Q5.2 SICD1.A SICD1.K C73.1 C73.2 R93.2 R93.1 Q5.3` = **46.4 mm / 74.5 mm²** (5.1 46.3 / 73.0). Leg 2 `… Q6.2 SICD2.A SICD2.K C73.1 C73.2 R21.2 R21.1 Q6.3` = **46.3 / 96.4** (5.1 44.3 / 92.2). The README 16a figure 46.7 / 99.0 predates the 17a SICD2 shift (F5) |
| A5 | PASS | `b52.json` vias of Q14_DRAIN: 16 × 0.5/0.3 in a 4 × 4 grid x −51.0 / −49.8 / −48.6 / −47.4, y −69.9 … −66.3: the same 16 positions as `b51.json` |
| A6 | PASS | `rv bq near DHB_HI_GATE_SEC --within 4 --layer B.Cu`: Net-(DRV6-DT) **3.951**, DAB_DIS_SEC **3.176**, 5V_ISOL 3.376, DHB_LOW_GATE_SEC 1.319, ISO_GND / 15V_ISO_SEC 1.562, ISO_SEC_DHB_HI 2.466 (no claim in the README for this one; ≥ 1.2 mm HV rule) |
| A7 | PASS | `rv bq padgap`: DRV1.1–C79.1 **0.613**, DRV2.1–C80.1 **0.376**, DRV1.4–C79.2 2.888, DRV2.4–C80.2 4.254 mm (README 0.61 / 0.38 / 2.89 / 4.25) |
| A8 | PASS | `rv bq dist AC1 AC2 --layer B.Cu` **1.284**. Net-(R47-Pad2)–Net-(R50-Pad2) **1.250**, Net-(R48-Pad2)–Net-(R51-Pad2) **1.250** |
| A9 | PASS | C141 B.Cu (54.6, −53.832): `padgap C141.1 DRV6.11` / `C141.2 DRV6.9` = 0.275 mm each (README 0.26). `rv bq fp R68,R159…R163`: R68 / R159 / R160 / R161 at x 72.7 / 75.3 / 77.9 / 80.5, y 4.3, rot −90, pad 1 ISO_GND north. R162 (83.95, 4.35) rot 0. R163 (88.56, 4.35) rot 180. All as the 15b table |
| A10 | PASS | C102 pads (75.75, 13.85) / (75.75, 8.85), can centre (75.75, 11.35). H8 (84.232, 14.477): centre distance √(8.482² + 3.127²) = 9.04 mm − 5.0 can radius = 4.04 mm, **1.04 mm clear of a 6 mm head** |
| A11 | PASS | `rv bq fp`: SICD2 pins x **3.40**. Q19 / Q7 pins x **11.60**. DRV5 at (1.45, −49.9). Gate loops `DRV5.15 R26.1 R26.2 Q19.1 Q19.3 DRV5.14` = **21.0 mm / 20.5 mm²**, `DRV5.10 R90.1 R90.2 Q7.1 Q7.3 DRV5.9` = **25.3 / 19.0** (README 17b identical). Commutation loop through the real copper corners (C67 pads 17.075 / 20.025, In2 track from the dump x 21.45 / 16.25, strip centre 14.625) = **52.9 mm / 58.4 mm²** (README 52.9 / 58.4; 5.1 copper 47.3 – 49.6 / 69 – 78 per findings 11, 5.1 board unchanged). DC+ into Q19.2 `neck` = 0.92 mm, as before |
| B1 | PASS (notes) | Table "Current paths" under "Compared with 5.1". Every narrowest piece carries its current by the README rule (I = 3.25·w^0.725 outer). Smallest margins: IN2 F.Cu 2.50 mm **1.29×** at 4.9 A rms (115 V / 540 W), PFC_DRAIN_2 B.Cu 2.40 mm 1.75×, Q8.2 0.75 mm 1.6×, R21.2 → C73.2 GND 1.55 mm 1.6× (= 5.1). 5.2 is single-layer where 5.1 had 2 – 3 layers on IN2, L2_PRI2 and the PFC drains → F2 |
| B2 | PASS (note) | Vias from `b52.json`. Q8 drain 4 (≈ 4.2 A for 1.63 A rms per switch). Q1 / Q2 tabs 16 + 16 × 0.5/0.3. DHB_CAP 2 × 0.8/0.4, TRANS_SEC 2 × 0.8/0.4, DC+ island ↔ trunk 4 + 4 × 0.8/0.4. DC+ → C47 branch: 3 × 0.8/0.4 at C47.1. **At C70 the F.Cu → B.Cu DC+ transition is now 1 × 0.8/0.4 (17.6, −49.5) + 1 × 0.6/0.3 in the C70 pad (17.93, −48.5) = 1.7 A** for ≈ 1.2 A rms (1.4×). Findings 11 counted 3 vias (2.7 A). Stage 17b removed (18.7, −50.0) → F3 |
| C1 | PASS (note) | `rv bq loop` 5.2 / 5.1 (pad centres): PFC leg 1 46.4 / 74.5 vs 46.3 / 73.0. Leg 2 46.3 / 96.4 vs 44.3 / 92.2. DAB primary (copper) 52.9 / 58.4 vs 47.3 – 49.6 / 69 – 78. DAB primary split-cap loop `Q19.2 Q19.3 Q7.2 Q7.3 C54.2 C54.1 C47.2 C47.1` 65.9 mm vs 68.4 mm. DAB secondary `Q21.2 Q21.3 Q8.2 Q8.3 C55.2 C55.1 C16.2 C16.1` **74.0 / 37.4 vs 112.4 / 157.1**. Heater `Q11.2 Q11.3 Q10.2 Q10.3 C20.2 C20.1` **59.5 / 23.0 vs 36.7 / 20.6**: path 1.62×, area 1.12×, LLC ZVS < 1 A → F4 (note, as review 11 F7) |
| C2 | PASS (notes) | 5.2 pad-centre gate loops (path / area): Q5 `DRV1.2 R14.1 R14.2 Q5.1 Q5.3 R93.1 R93.2 DRV1.4` 47.8 / 95.2. Q6 47.8 / 5.9. Q19 21.0 / 20.5. Q7 25.3 / 19.0. Q21 `DRV6.15 R57.1 R57.2 Q21.1 Q21.3 DRV6.14` 42.1 / 55.5 (5.1 39.9 / 7.6, same pads re-measured). Q8 `DRV6.10 R87.1 R87.2 Q8.1 Q8.3 DRV6.9` 45.5 / 84.5 (5.1 22.1 / 27.8). Q11 `DRV3.15 R24.1 R24.2 Q11.1 Q11.3 DRV3.14` 53.1 / 7.9. Q10 `DRV3.10 R37.1 R37.2 Q10.1 Q10.3 R30.1 R30.2 DRV3.9` 64.4 / 81.3. These equal the findings-11 5.2 values except the improved Q19 / Q7, so the findings-11 5.1 baselines (Q5 49.1, Q6 42.5, Q19 55.8, Q7 33.7, Q11 35.2, Q10 28.9 mm) still apply. Longer than 5.1: Q8 2.06×, Q10 2.2× (both plane-referenced, findings 11 C1). Q21 area 7× by pad polygon, path 1.06× → F4 |
| C3 | PASS | `c3_couple.py` on `b52.json`: 67 sensitive nets (every *MEAS*, CUK_*, HT_CLK / HT_SDATA, UART / TX / RX, +1V65_BIAS, and every non-supply net on U1 / U4 / U6 / U8 / U10 / AD1 / AD2 / ISO1 / ISO2 / U11 / U9 / REF1) against 19 switching nets (switch nodes, high-side gates, floating VDDA nets). Rule: same layer within 1.0 mm, or another layer within 0.5 mm in plan **without** In1 / In3 / In4 plane copper between. Result: the only run ≥ 2 mm is ISO_SEC_DHB_HI beside DHB_HI_SOURCE_SEC on In2, **2.1 mm**. With looser limits (2 mm, ≥ 0.3 mm) the longest is 8.0 mm. Nothing ≥ 10 mm |
| D1 | PASS (see E5) | `drc.json` 138 = 136 courtyards_overlap + 2 pth_inside_courtyard. `d1.py`: **88 pairs geometrically identical to 5.1** (same relative position, rotation, side and footprint). **50 new pairs**: Fab-outline gap ≥ 0.033 mm for all except H7 / L1 (0.52 mm² plan overlap). At x = 0.37 (6 mm head edge) the L1 ring, centre x −15.08, r 15.75, is 15.75 − √(15.75² − 15.45²) = 12.7 mm above the board, so no contact. Smallest new body gaps: R42 / C37 0.033 (0603 beside a can), R53 / D30 0.075 (B.Cu, known), C45 / D14 0.172, C92 / R26 0.245. Every new pair is courtyard-only. The 5.1-identical pairs with real outline overlap are all the X capacitors: C86 with C84 14.05 mm², CM1 13.35, R4 / R5 / R6 1.92 each, IN1 0.40; C117 with C64 10.05, C66 10.06, DB1 8.55 → F1 |
| D2 | PASS | `drc_summary.py`: drc.json newer than the board (2026-11-28T21:49:24, KiCad 10.0.7); unconnected_items 0, schematic_parity 0. The violation types are only courtyards_overlap / pth_inside_courtyard, so clearance, shorting_items, track / via dangling and copper_edge_clearance are 0. Ignored checks (from drc.json): creepage, missing_courtyard, track_not_centered_on_via, silk ×3, text ×3, footprint filters / type / lib mismatch |
| E1 | PASS (note) | Datasheets fetched today. Wolfspeed C2M0160120D Rev. 5 04-2021 p 9 (JLC C5610031 datasheet link): TO-247-3 A1 2.29 – 2.54, A 4.83 – 5.21. Wolfspeed C3D02060A Rev. 10 Oct 2024 p 6 (https://assets.wolfspeed.com/uploads/2020/12/C3D02060A.pdf): V 2.38 – 2.79; pin 1 K, 2 A, 3 K. Infineon IPA60R280CFD7 Rev. 2.2 2020-01-30 p 12, Z8B00003319 (JLC C536369 datasheet link): A2 2.42 – 2.86, A 4.50 – 4.90. Nominal back faces from the footprint pin columns: Q5 3.752 + 2.415 = **6.167**, SICD2 3.40 + 2.585 = **5.985**, Q6 11.389 − 2.415 = **8.974**, SICD1 11.80 − 2.585 = **9.215**, Q19 / Q7 11.60 − 2.64 = **8.96**. 17b table: 6.15 / 5.99 / 8.99 / 9.22 / 8.96, so Δ ≤ 0.015 (Rev. 5 A1 instead of Rev. 07). With 0.25 mm pads on Q5 / Q6 / SICD1 / SICD2: plate 8.724 − 6.417 = 2.31 mm (touching Q5 / Q6) to 8.96 − 6.417 = 2.54 mm (touching Q5 / SICD1 / Q19 / Q7); README 2.34 – 2.56. Tolerance ±0.13 – 0.22 per part, so a flat plate can touch every part within lead flex. Caliper check open (owner). DB1 is SMD under the plate path, not on it (README notch) |
| E2 | PASS | Rule area "barrier pour keep-out: Q21 / Q8 to ISO2 under the heatsink plate", all six layers, x 52.5 … 71.0, y −39.2 … −33.0, copperpour not_allowed, tracks / vias / pads allowed (board file line 130037). Copper in x 51.9 … 74.2, y −39.2 … −33 (script): only SECONDARY_LV nets (5V_ISOL tracks / via, ISO_GND, 15V_ISO_SEC In3, V2 / C5 pads), no primary copper. Parts touching the area: Q21 / Q8 bodies (tabs south, y −38.50), the ISO2 courtyard (slot) to −36.65, V2 (B side), C5 edge. ISO2 pad 1 (+3V3, primary) edge y −31.345 is 4.45 mm from the back of a 3 mm plate at y −35.8. The board assumes a secondary-side plate south of the tabs, ≤ 3 mm thick, without board contact; its potential is an open owner item |
| E3 | PASS | `make_board.py --check`: "board skeleton OK (6 layers, stackup 1.6 mm, 5.1 outline 4 segments + 1 internal slot shapes, holes 7)". Script on both dumps: outline −71.95 … 91.15 × −91.35 … 18.75 identical. H1 – H4, H6 – H8 same x / y, 3.0 mm NPTH; H5 removed (given). IN1, IN2, GND, HT_6V3, HT_GND, P400V, P5V_OUT, P15V_OUT, SEC_GND, N80V_OUT, N15V_OUT (= 5.1 N5V_OUT at (85.9, −4.6)), J2 and WP1 – WP3 at the 5.1 positions. Moved: **PE** (−68.7, −3.8) → (−46.6, 0.5), confirmed by the owner (README line 1236: the earth wire has a connector on both ends). **J4** 1×6 at (11.4, −89.0), top edge (stage 11, given). **WP4** y −66.4 → −67.4 (TR2 flying lead, 1 mm) |
| E4 | PASS | J2 pad 1 (33.135, −22.156), pad 2 (34.405, −22.156) on both boards (drill 0.70 vs 0.50, given). F-side parts in x 24 … 44, y −28 … 14: C28 / C29 / C37 / C56 same place and body (12.5 mm, same LCSC C51890374 in the 5.1 netlist, `rv sch51 ref`). C1 (51.037, −17.991) same footprint / place / part C190724 as 5.1. Only changes: R114 – R116 0805 → 1206 (low SMD), C4 removed. Nothing taller than on 5.1 |
| E5 | **FAIL (should fix)** | Plan overlap script on all F-side Fab outlines: the only body overlaps are the X-capacitor pairs (D1). With the real parts (datasheets fetched today: TDK B32921C … B32928C June 2023 p 7, B32923C3105 **max 11.0 × 20.5 × 26.5**, p 5 B32921C3473 max 5.0 × 11.0 × 13.0, leads centred, drawing 1 p 2; TDK CS45 C96522 sheet, CS45-E2GA222M **Dmax (8.0), Tmax 5.0**, kink height ≤ 4.0; KEMET LF0012_SCF 11/12/2019 p 2, SCF20-05-550 **OD 25.0 max, T 15.5 max**, pin pitch 14 × 12; MCC TBS22A – M Rev. 3-3-12012020 p 1, body 7.2 – 7.4 × 6.5 – 6.7, **height 1.3 – 1.5**), centred on their pins: C86 overlaps C84 by **1.25 mm**, CM1 by **0.78 mm** (0.53 to its 15 mm outline), R4 – R6 by 0.35 mm. C117 overlaps C64 / C66 by **0.52 mm** each and DB1's leads by 0.95 mm (body 0.36 mm). C38 between CM1 and CM4: 5.89 mm free at T max (owner's 5.1 part, given). L1 / L2, TR1 – TR3, RL1, R27, bulk caps: no plan overlap → F1 |
| E6 | PASS | `fab/tube_psu_5_2-assembly_top.pdf` (2026-11-28 21:50, after the board 21:48), rendered at 600 dpi: SICD1 / SICD2 show pad names **K** (square) / **A** (round) and the tab line on the plate side. Q5 / Q6 / Q7 / Q19 show pad numbers 1 – 3 and the tab line. C28 / C29 / C37 / C56 (and the other cans) have "+" and a square pad 1. TR1 (1, 2, 3, 5, 7 – 10, 11 FL_DC, 12 FL_C, clip positions), TR2 (1 – 10) and TR3 (4, 5, 7 – 12, "1 clip" … "16 clip") carry pin numbers. DB1 has pad numbers 1 – 4 (polarity in HAND_ASSEMBLY.md line 17) |
| F | PASS (notes) | (a) Fill pieces < 1 mm² (script): none floating. Five tiny DC+ / HEATER_HI_SOURCE fragments (0.0001 – 0.002 mm², < 0.1 mm wide) at (13.0, −49.07), (13.74, −48.33), (13.70, −45.4) and (−17.66, −69.7) touch same-net copper (distance 0) → F6. (b) Pad connection modes from the board file: 70 zones solid, 17 thru_hole_only (inner planes, spokes 0.6 – 0.8). Outer pours with relief: S3A_HHS_F (TR2.1 / 2, 1.0 mm, LLC ≤ 0.5 A), S3A_DHB_CAP_F (TR3.4 / 5, **4 spokes**, 4.98 mm contact each), S3A_TRANS_SEC_F (TR3.9 / 10, **2 spokes**, 2.29 mm each; 4 × 3.7 A for 2.3 A rms). TR2.10 (Q14_DRAIN) 4.22 mm of zone contact per outer layer plus pin 9 solid and WP4. DRC has 0 starved_thermal (min_resolved_spokes 2, `.kicad_pro` line 151). (c) Edge / slot: min_copper_edge_clearance 0.3 (`.kicad_pro` line 145), copper_edge_clearance is "error" and DRC has none, so all copper is ≥ 0.3 mm from the edge and the slots. Closest part: R163 pad edge 90.585 vs edge 91.1 = 0.515 mm (known, JLC rails). (d) Test access: no TP footprints on 5.2 or 5.1. Rails and gates reachable on THT pins / terminals (gates on Q5 / Q6 / Q7 / Q19 / Q21 / Q8 pin 1; DC+ / 420V / 6V3 / −100V / 15V_ISO_SEC / 5V_ISOL / −15V_SEC at terminals or THT caps); 15V and +3V3 only on SMD pads → F7 |

## Findings (ranked, most severe first)

### F1 C86 / C117 (TDK 1 µF, max 11.0 mm wide) collide with neighbouring JLC-fitted bodies at datasheet maximum dimensions
- Severity: **should fix**: an owner check before the PCBA order. If it fails, the remedy is on the assembly side; no copper change is needed.
- What is wrong: stage 18d argues that the new X capacitors fit because their 11.0 mm maximum width lies inside the 11.5 mm KiCad outline. That outline already overlaps the outlines of the neighbours, the same as on 5.1 (pairs C84 / C86 14.05 mm², CM1 / C86 13.35, C64 / C117 10.05, C66 / C117 10.06, DB1 / C117 8.55). With the real parts, centred on their pins, at datasheet maxima:
  - C86 (pins x −57.651) body x −63.15 … −52.15 vs C84 disc (pins x −50.9, T 5.0) x −53.4 … −48.4: **1.25 mm**, over y −1.35 … 5.77 (disc D 8.0);
  - C86 vs CM1 (pins x −51.185 / −39.185, T 15.5) x −52.94 … : **0.78 mm** over 17 mm of y, toroid up to 25 mm high against the 20.5 mm film box;
  - C117 (pins x −5.324) x −10.82 … 0.18 vs C64 / C66 (pins x −12.8, w 5.0, h 11.0) x … −10.30: **0.52 mm** each;
  - C117 over DB1's west leads (x −0.775) and 0.36 mm into its 1.5 mm-high body: the film box rests on DB1 and tilts by about 1.5 mm.
  - C86 / C117, C64, C66, C84 and CM1 are all JLC-assembled through-hole parts (fab README lines 162 – 166). The 5.1 board was built with a different X capacitor (BOM C2888216 Dongtong MKP62, whose width cannot be verified) or with whatever was fitted.
- Evidence: `d1.py` / the E5 script (Fab outlines from `kicad_next/tube_psu_5_2.kicad_pcb`); `rv bq fp C86,C117,C84,C64,C66,CM1,DB1`; the datasheets in row E5; parts table `rv sch part C86` ("max body 11.0 x 20.5 x 26.5 mm … inside the 11.5 mm outline").
- Smallest fix:
  - Measure the width of C86 / C117 as fitted on the 5.1 board. If it is ≥ 11 mm and they seat there, record that and close the item.
  - Otherwise untick C84, C64 and C66 (and, if needed, C86 / C117) from JLC's through-hole assembly and hand-fit them with the disc leads bent away, or accept C117 standing about 1.5 mm proud over DB1.
  - Correct the stage-18d sentence and the CSV note.
- Confidence: high on the geometry and the datasheet maxima. Low on the real typical widths, which are not published; calipers on one part each settle it.

### F2 Mains and PFC drain paths are single-layer where 5.1 used 2 – 3 layers
- Severity: **note** (within the project's current rule; the inner copper went to the In1 / In4 planes by design)
- What is wrong: at 115 V / 540 W (4.9 A rms input; 3.5 A rms per PFC inductor half cycle), the narrowest pieces are:
  - IN2: F.Cu **2.50 mm**. 5.1 had 2.34 mm on F.Cu, In1 and In2. The rule gives 6.3 A, 1.29×, ΔT ≈ 20·(4.9 / 6.3)^2.27 ≈ 11 K.
  - L2_PRI2: F.Cu 3.72. 5.1 had 3.72 × 3 layers.
  - PFC_DRAIN_1 L2.2 → Q5.2: F.Cu **2.59**. 5.1 had 3.96 F + 3.96 In1. Rule 6.5 A, 1.86×.
  - PFC_DRAIN_2 L1.1 → Q6.2: B.Cu **2.40**. 5.1 had 3.44 F + 3.44 In1. 1.75×.
  - HT_GND at 15 A: F.Cu 3.64 terminal → Q1. 5.1 had 4.31 F plus inner pours. The tightest section is the Q1 source pin row, 3.69 mm on both boards.
- Evidence: `rv bq neck IN2 F.Cu -64.2 7.6 -51.185 -9.194` = 2.50 (In1 / In4 not joined), `rv bq51 neck IN2 In1.Cu …` = 2.34. `neck PFC_DRAIN_1 F.Cu -0.075 -37.755 3.752 -24.115` = 2.59, `bq51 neck "Net-(L2-2)" In1.Cu …` = 3.96. `xsec HT_GND F.Cu y -72.5 -52 -45` 3.694 / 3.696.
- Smallest fix: none for ordering. On the first board, run a thermal-camera check of the IN2 arm, the L2 → Q5 drain lobe and the HT_GND strip at full load / 115 V.
- Confidence: high (geometry); medium (current split over the half cycles).

### F3 DC+ F.Cu → B.Cu transition at C70 (feeds C70 and the C47 split-cap branch) is 2 vias since stage 17b
- Severity: **note**
- What is wrong: stage 17b moved the C70 via into its pad and removed (18.7, −50.0). It left 1 × 0.8/0.4 + 1 × 0.6/0.3 = 1.7 A by the README via rule, for ≈ 1.2 A rms (half the TR3 current), 1.4×. Findings 11 had 3 vias, 2.7 A. The C47.1 end keeps 3 × 0.8/0.4. Stage 17b did not report the change.
- Evidence: `b52.json` DC+ vias (17.6, −49.5) 0.8/0.4 and (17.93, −48.5) 0.6/0.3. `rv bq neck DC+ F.Cu 18.225 -48.0 22.88 -74.347` = not joined on F.Cu.
- Smallest fix: none needed (≈ 1 mW per via). One more 0.8/0.4 beside (17.6, −49.5) if the area is touched again.
- Confidence: high.

### F4 Heater bridge loop path 1.6× and gate loops of Q8 / Q10 / Q21 longer than 5.1 (unchanged since review 11)
- Severity: **note**
- Evidence: rows C1 / C2. Heater 59.5 / 23.0 vs 36.7 / 20.6 (area 1.12×, LLC ZVS, < 1 A). Q8 45.5 vs 22.1 mm and Q10 64.4 vs 28.9 mm, both over solid planes (findings 11 C1). The Q21 pad polygon is 55.5 vs 7.6 mm² at path 1.06× (floating B.Cu group, stage 14e, accepted).
- Smallest fix: none. Bench: VDS / VGS ringing of Q8 / Q21 / Q10 at full load (RESOLUTIONS bench items).
- Confidence: medium (pad-centre polygons, not copper paths).

### F5 Stale numbers in README
- Severity: **note** (document)
- What is wrong:
  - README stage 16a, line 495 gives PFC leg 2 as 46.7 mm / 99.0 mm². After 17a (SICD2 x 3.09 → 3.40) it measures **46.3 / 96.4** (`rv bq loop Q6.2 SICD2.A SICD2.K C73.1 C73.2 R21.2 R21.1 Q6.3`).
  - Stage 17b does not mention the via removed in F3.
  - Stage 18d says "inside the 11.5 mm outline" (F1).
- Smallest fix: one line each.
- Confidence: high.

### F6 Tiny attached fill fragments near Q19.2 and Q10
- Severity: **note**
- What is wrong: five zone-fill polygons of 0.0001 – 0.0023 mm², narrower than 0.1 mm: DC+ pour 29 at (12.98 … 13.01, −49.07), (13.73, −48.33), (13.66 … 13.75, −45.50 … −45.32); HEATER_HI_SOURCE pour 12 at (−17.66, −69.7). Each touches same-net copper (distance 0, not floating), so in the Gerber they merge with the track or pour edge as sub-0.1 mm corners. No floating sliver exists; island removal is on (mode 0 on all 125 zones).
- Smallest fix: none (a refill normally removes them; JLC CAM ignores such features).
- Confidence: medium (stored fill, not a fresh refill).

### F7 No test points (as 5.1)
- Severity: **note**
- What is wrong: no TP footprints on either board. The rails, gates and switch nodes are reachable on THT pins and terminals. 15V and +3V3 appear only on SMD pads.
- Smallest fix: none for this order.

## Compared with 5.1

**Current paths** (narrowest piece; capacity by the README rule I = 3.25·w^0.725 outer, 0.98·w^0.725 inner, via 0.8/0.4 ≈ 1 A). The 5.2 currents are my basis: 540 W PFC at 115 V, η 0.95 → 4.9 A rms input. Per PFC leg, the inductor carries 3.5 A rms, the FET ≈ 2.85 A (boost √(1 − 8√2·115 / (3π·400)) = 0.81 of 4.9, / √2) and the diode ≈ 2.0 A. DAB from DAB_SIMULATION 2.1 (2.31 A transformer, 1.63 A per switch). Heater 15 A.

| Path | Current | 5.1 | 5.2 | Margin 5.2 |
|---|---|---|---|---|
| RES_IN IN1 → RL1.3 | 4.9 A | 2.97 F + 3.22 In1 | 2.97 F + 3.11 In1 | 1.3× (F alone), with In1 > 2× |
| RL1-COM → CM1.1 | 4.9 A | 3.82 F | 3.29 F | 1.55× |
| IN2 terminal → CM1.3 | 4.9 A | 2.34 × (F, In1, In2) | **2.50 F only** | **1.29×** (F2) |
| L1_PRI2 / L2_PRI2 | 4.9 A | 13.02 F / 3.72 × 3 layers | 11.19 F / 3.72 F | 3.6× / 1.7× |
| AC1 CM4 → L2 / DB1 | 4.9 A | 7.37 / 5.10 F | 7.37 / 5.10 F (equal) | ≥ 2.6× |
| AC2 CM4 → L1 / DB1 | 4.9 A | 7.54 / 7.54 F | equal | ≥ 3× |
| PFC_DRAIN_1 L2 → Q5 | 3.5 A | 3.96 F + 3.96 In1 | 2.59 F | 1.86× (F2) |
| PFC_DRAIN_1 Q5 → SICD1.A | 2.0 A | 4.55 F + In1 | 3.13 F | 3.7× |
| PFC_DRAIN_2 L1 → Q6 | 3.5 A | 3.44 F + 3.44 In1 | 2.40 B (+ 3.63 F to SICD2) | 1.75× |
| DC+ island ↔ trunk (C73.1 → C56.1) | ≈ 2.0 A | 3.14 F | 2.48 F + B 1.0 / 2.0 links (4 + 4 vias) | > 3× |
| GND R21.2 → C73.2 / DB1.4 vias | 2.85 A | 1.55 B / 11 vias | 1.55 B / 11 vias (equal) | 1.6× |
| DC+ → Q19.2 | 1.63 A | 2.05 F | 0.92 + 0.92 F | 3.7× |
| DC+ F → B at C70 → C47 | ≈ 1.2 A | pour | 2 vias (1.7 A) + B 2.0 / 2.5 mm + 3 vias | 1.4× (F3) |
| Switch node Q7.2 → strip → TR3 | 1.63 / 2.31 A | 2.02 | strip 1.65 / Q19.3 → TR3 4.26 | 2.9× / > 4× |
| DHB_CAP C47 / C54 → TR3.4 / 5 | 2.31 A | – | 4.80 F (pin 5, 4 spokes 1.2) / 0.74 (pin 4) | > 3× (both pins one winding end) |
| DHB_CURRENT Q7.3 → R83 | 1.63 A | pour | 0.78 F, 2.3 mm long | 1.66× |
| Q21 drain (420V) entry | 1.63 A | 2.30 | 0.90 F | 1.8× |
| Q21.3 → TR3.11 / 12 | 2.22 A | – | 1.2 exit, 1.6 trunk | 1.7× / 2.1× |
| Q8.2 → node | 1.63 A | 4 vias + In2 pour | 0.75 B (1.65 mm) + 4 vias | 1.6× |
| TRANS_SEC C16 / C55 → TR3.9 / 10 | 2.3 A | – | 1.69 F, 2 spokes per pin | 2.1× |
| ISO_GND Q8.3 → C55.2 | 1.63 A | plane | In1 / In4 planes, ≥ 2 spokes 0.6 per layer + 3 vias at C55.2 | ≥ 1.7× |
| 420V C16 → C30 → P400V | ≈ 1 A dc | – | 2.05 / 4.22 F | > 5× |
| Q14_DRAIN TR2.9 / 10 → Q1 | 10.6 A rms | 7.68 + 7.76 × 4 layers | (4.48 + 4.94) F + (4.48 + 5.02) B, 16 vias | ≈ 4× (ΔT ≈ 2 K, findings 11 E1) |
| Q13_DRAIN TR2.6 / 7 → Q2 | 10.6 A rms | 7.09 / 6.42 × 4 | 7.10 / 4.89 × 2 | ≈ 4× |
| 6V3 WP2 / 3 → C31 / HT_6V3 | 15 A | 5.73 B | 4.91 B at the WP entry, ≥ 9.9 B elsewhere, + In3 19 – 26 mm | as 5.1 |
| HT_GND terminal → Q1 / Q2 | 15 A | 4.31 F + In1 5.69 + In2 3.11 | 3.64 F; Q1 pin row 3.69 (= 5.1) | as 5.1 at the pin row (F2) |

**Loops**: PFC equal (46.4 / 46.3 vs 46.3 / 44.3 mm). DAB primary equal or better (copper 52.9 / 58.4 vs 47.3 – 49.6 / 69 – 78). DAB secondary better (74.0 / 37.4 vs 112.4 / 157.1). Heater path worse (1.6×, area 1.1×). DAB primary gate loops much better (Q19 21.0 vs 55.8 mm). Q8 / Q10 gate paths about 2× (plane-referenced).

**Mechanics**: outline, the seven holes, J2 and its pin 1, the output and mains terminals, DB1, Q5 / Q6 and the bulk caps are identical to 5.1. PE and J4 moved (owner, given). The heatsink line is coplanar to the 17b table. The DRC residue is 88 pairs exactly as 5.1 plus 50 courtyard-only pairs. Worse / new: the X-capacitor real-part fit (F1). Better: 5.2 THT pins are relieved on the inner planes (no starved thermals), the mounting holes have no ring, and C102 is clear of H8.

## Could not verify
- Real typical body widths of TDK B32923C3105M026, KEMET SCF20-05-550, TDK CS45-E2GA222M and B32921C3473K289. The datasheets give maxima only. Also the width of the X capacitors actually fitted on the 5.1 board (BOM C2888216 Dongtong MKP62: JLC lists no datasheet). Calipers settle F1.
- The TO-247 / FullPAK / TO-220-2 drawings do not say clearly whether A1 / A2 / V run to the lead centre or to its surface (lead thickness c 0.55 – 0.68 / 0.40 – 0.63 / W 0.35 – 0.64 mm, i.e. ±0.3 mm). The 17b table and my E1 values use the README's centre convention. Caliper check open (owner item).
- The current split C67 / C70 vs C47 / C54 vs bulk (sets F3 and the DHB_CURRENT figure); the actual temperatures (F2). These need first-board measurements.
- P1's operating-point table was not available to me (parallel wave). The B1 currents are my own basis, stated above.

## Outside scope
- **P3**: RES_IN ↔ IN2 on F.Cu 3.197 mm (5.1 8.610; line-to-neutral functional, stage 14b). The ISO_SEC_DHB_HI In2 lane runs 2.1 mm beside DHB_HI_SOURCE_SEC (CMTI / coupling into the DRV6 input; bench item).
- **P5**: C64 / C66 / C84 / C86 / C117 / CM1 are in the JLC through-hole BOM (fab README lines 162 – 166). If F1's owner check fails, they move to HAND_ASSEMBLY.md and the PCBA order changes. R163 0.515 mm from the east edge (no V-cut there; ORDER_REMARK).
- **P1**: RL1 contact current at 115 V / 540 W (4.9 A rms by my basis) against the relay rating; IN2 neck in F2.
