# Pre-order findings: P2 aux / measurement / control  (reviewer: Claude Opus 5.5, 2026-11-29, commit 8c86a96)

HEAD `8c86a96` is one commit after `62c4bba`. `git log 62c4bba..HEAD` lists only the checklist commit, which changes no
design file. The cache in `/tmp/tube_psu_review_1000` was built by the orchestrator. `drc_summary.py` says
`erc.rpt` and `drc.json` are newer than their sources.

## Verdict
**GO after document fixes**: (1) J2_PINOUT.md, firmware section: add the ADC channel moves against 5.1 (F1);
(2) J2_PINOUT.md, firmware section: drop "all analog channels are referred to +1V65_BIAS"; DC_LINK, AUX and 5V_MEAS
are referred to GND (F2).

Every rail, scale, J2 pin, isolator pinout and footprint checked in this slice is correct on the board as it stands.
All scales recomputed from netlist values match the documents: PFC 9.71, DAB 4.40, heater 2.00 A/V; VAC 0.004;
DC link 0.005; AUX 0.17603; 5V 0.400. The heater Kelvin tap now sits on R30 pad 1. C69 1 µF is inside the REF3325
range. J2 is pad-for-pad the 5.1 footprint with 0.70 mm drills that match the XKB drawing. Nothing blocks the order.
The two fixes are needed because the firmware writer bringing up the existing 5.1 card on this board would otherwise
miss them.

## Checklist results
| Item | Verdict | Evidence |
|---|---|---|
| A1 | PASS | `rv sch sheet 1`, TR1: 1 A15 → D5 (15V), 2 GND, 3 A5 → D6 (5V), 5 SHV → D8 K (−100V BIAS), 7 S5 → D29 A (5V_ISOL), 8 SN5 → D14 K (−15V_SEC), 9 ISO_GND, 10 S15 → D4 A (15V_ISO_SEC), 11 DC+, 12 FLY_C. These equal the consolidated spec (`simulation/flyback/EEL19_DESIGN.md` lines 21–27). Polarity follows from "start = dot" (spec table): P1 starts at FL_DC. In the flyback interval the dot ends go negative, so pins 10 / 7 / 3 / 1 (finishes) are positive (anode rectifiers D4 / D29 / D6 / D5) and pins 8 / 5 (starts) negative (cathode-connected D14 / D8): correct. The schematic quotes no turns (sheet01.py texts l 183–252), so it cannot disagree with the spec's 104 : 16 : 16 : 84 : 6 : 6 : 16. Footprint (`rv bq fp TR1`): primary row x 57.27, pads 1 / 2 / 3 at 3.5 mm pitch (pad 4 site empty); isolated row x 69.77, pads 10 / 9 / 8 / 7 at 2.7 mm, pad 5 two pitches below 7 (pad 6 site empty); rows 12.5 mm apart; FL pads 11 / 12 at y 11.22. This matches the spec's 4+6 bobbin (3.5 / 2.7 mm, 12.5 mm). Small stale line: CHANGES 1.1 still says "SN5 → D14 (−5V_SEC)" (F5) |
| A2 | PASS | **Sources / caps** (`rv sch bom 1`): 15V D5 ES1D → C1 220 µF 25 V + C39 4.7 µF 50 V; 5V D6 → C6 / C36 22 µF 25 V + C71 100 µF 10 V; 15V_ISO_SEC D4 → C2 220 µF 25 V + C3 50 V (max 17.44 V simulated, CHANGES 1.5 / EEL19 summary = 70 % of 25 V); −15V_SEC D14 → C40 22 µF 25 V + C44 50 V (16.25 V bleeder-only, `lib/jlc_parts_next.csv` R123 note = 65 %); 5V_ISOL D29 → C114 / C115 25 V; −100V BIAS D8 US1M → C102 56 µF 250 V + C45 630 V (84.4 V max = 34 %). **Rectifier reverse voltage** at DC+ 450 V: A15 / S15 / SN5 15 + 450·16/104 = 84 V (ES1D 200 V); A5 / S5 5 + 26 = 31 V; SHV 84 + 450·84/104 = 447 V (US1M 1000 V). **Load**: about 6.5 W nominal against 20 W capability (CHANGES 1.11; design doc p 5 table: aux rails ≤ 0.2 A each, bias 10 mA). **LDOs**: V4 TPS73033 5V → +3V3, ≈ 44 mA (sum of the loads on +3V3; ISO1 / ISO2 side A ≤ 8.5 mA each, CA-IS376x datasheet © 2019, JLC copy for C528659, p 10 table 6.9) → 1.7 V × 44 mA = 75 mW (≈ 47 mA / 80 mW with the U11 side-A figure of CA-IS372x Version 1.08, review 04 B1 corrected 2026-11-30). V2 MIC5205 5V_ISOL (4.81–5.35 V) → AD2_3V3: ISO2 side B ≤ 10.5 mA at 10 Mbps (same table) + AD2 + U3 ≲ 15 mA → ≤ 31 mW. V3 MIC5205 6V3 − 2 × ZLLS400 → AD1 VA, ≈ 15 mA × ≈ 2.1 V ≈ 32 mW. Heater isolated side = V3 (sheet 3); UART side 2 is powered from J4-6 by the far end (CHANGES 3b.3), C135 at U11.14 |
| A3 | PASS | R68 ‖ R159–R163, 6 × 73.2k (`rv sch sheet 1`): 84.4² / 73.2k = **97 mW** each. JLC API C368302 (WR12X7322FTL): "200V 250mW … 1206", so 39 % of rating; 84 V against 200 V. Placement (`rv bq fp`): B.Cu, y 1.98–6.63 (courtyards), x 71.5–90.9. C102 (F.Cu) has pads at (75.75, 13.85) / (75.75, 8.85), so its can centre is (75.75, 11.35), r 5 mm, can edge y 6.35. The resistor bodies end at y ≈ 5.9: no longer under C102, but R159 / R160 stand ≈ 0.45 mm (in plan) from the can edge, on the other board side (note F6) |
| A4 | PASS | Sheet 11 holds only bulk caps, C14 and C73 (`rv sch sheet 11`). `rv sch cmp51 11` shows only the value / height fields of C28 / C29 / C37 / C56 (CHANGES 5.2b). Start-up is now R116 → R115 → R114 (3 × 4.7M) → PWM2 GATE (CHANGES 1.5 start-up). Preloads: R125 2.2k / 15V, R126 1k / 5V (1.7), R124 2.61k (1.8), R123 4.7k (1.13 = OQ 14), R67 12.1k (unchanged), R68 group (6.3). Power at the maximum simulated rails: R124 17.44² / 2.61k = 117 mW, R125 15.45² / 2.2k = 109 mW (1206, 250 mW: JLC API C245506 / C17948), R126 26 mW (0805) |
| A5 | PASS | `rv sch cmp51 1`, each difference explained. C15 / C45 1210 = 5.6; C40 / C44 / D14 / R123 / N15V_OUT = OQ 14 (NR 1.13); C58 = 1.5 VCC; C102 = C102 row; D4 / D5 / D6 / D14 / D29 ES1D = 1.10; D8 US1M = 1.9; D7 / TR1 / PWM2 nets = 1.1 / 1.5; D10 anode via R142 = 1.5 VCC; R8 / R9 = 1.6; R68 + R159–R163 = 6.3; R114–R116 = 1.5 start-up; R124 = 1.8; R125 / R126 = 1.7; R138–R142, R151–R154, C138–C140 = 1.5; removed C50 / R64 / R81 / R84–R86 = 1.5 removed; terminal library moves = generated diff (CHANGES l 274 ff) |
| B1 | PASS | Topology (`rv sch sheet 8`, `sheet 10`): shunt → 330 Ω → + input, Rb to +1V65_BIAS; − input 330 Ω to GND, Rf from the output → Vout = bias + (Rf/330)·I·Rs. With 5 mΩ (JLC API C2073455 "1W 5mΩ … ±1%"): PFC 6.8k/330 = 20.606 → 103.0 mV/A = **9.71 A/V**; DAB 15k/330 = 45.45 → 227.3 mV/A = **4.40 A/V**; heater 33k/330 = 100.0 → 500 mV/A = **2.00 A/V**. Range from bias 1.642 to 0.04 / 3.26 V: PFC −15.55 / +15.70 A, DAB −7.05 / +7.12 A, heater −3.20 / +3.24 A. Worst case: PFC at 230 V / 540 W (CHANGES 6.11) gives a line peak of √2 · 540 / 230 = 3.3 A, ≤ 6.6 A with a 2× DCM peak = 42 % of 15.7 A. DAB R83 carries the bridge input current only, 1.03 A DC + 2.6 A pp at 400 W (simulation/dab/DAB_SIMULATION.md l 218–220), ≈ 2.3 A peak = 33 %. Heater ≤ 1.4 A cold-start peak (findings 08 F1) = 44 %. The 5.1 range was ±19.5 A on PFC (4 mΩ), so the ranges are smaller (given decision). 115 V operation is not a design case (design doc p 5). **Kelvin tap** (b52.json track dump): B.Cu 0.2 mm from (−11.1, −79.6), inside R30 pad 1 (pad 0.35 × 2.0 at (−11.2, −80.4)), north to (−11.1, −72.5) → via (−9.3, −69.9) → In2 → R106. The Q10 trunk (0.8 mm, x −12.0) ends at (−12.0, −79.8) in the pour west of the pad, so no power track lies in the sense path. Same principle as 5.1 (`rv bq51 net HEATER_CURRENT`: via (−11.2, −79.1) at pad 1) |
| B2 | PASS | VAC (`rv sch sheet 9`): difference amp, legs R47 + R48 + R79 / R50 + R51 + R52 = 3 MΩ, R49 / R80 12k to output / bias → gain 12k / 3M = **0.004 V/V**. Zero = +1V65_BIAS; ±(3.26 − 1.642) / 0.004 = ±404 V / −400 V; 264 V · √2 = 373 V → 0.15 … 3.14 V (no clipping). DC link (`rv sch sheet 4`): R16 + R15 + R10 / R109 + R111 + R112 = 3 MΩ, R17 / R82 15k → **0.0050 V/V**, zero = GND (R17 to GND), full scale 3.26 / 0.005 = 652 V. **Resistor voltage**: UNI-ROYAL thick-film datasheet (JLC copy for C17514 0805W8F1004T5E, p 5 table): 0805 max working **150 V**, overload 300 V. VAC leg 373 / 3 = 124 V (83 %); DC link at 400 V 133 V (89 %), at 450 V 150 V (100 %), at the 483 V PWM2 LOVP trip 161 V (above working, below overload). Values are unchanged from 5.1 (`rv sch51 ref …`: all 1M / 15k as now): note F4 |
| B3 | PASS | U10A: R11 22k / R12 4.7k → 4.7 / 26.7 = **0.17603 V/V**, full scale 3.26 / 0.17603 = 18.5 V, 15.0 V → 2.64 V, τ = (22k ‖ 4.7k) · 100 nF = 0.39 ms. U10B: R133 15k / R134 10k 0.1 % → **0.400 V/V**, 5.0 V → 2.0 V, full scale 8.15 V (3.26 V) / 8.25 V (3.3 V), τ = 6k · 100 nF = 0.6 ms. Both are followers + 100 Ω (R132 / R135) on +3V3, zero = GND. TLV9062 VSSOP-8 pinout 1 OUTA … 8 V+ matches the netlist |
| B4 | PASS | **AD1** (heater): R54 15k / R55 6.8k (sheet 6) → U2 TLV316 non-inverting, gain 1 + R122 / R121 = 1 + 6.8 / 15 = 1.4533 → 6.8 / 21.8 × 1.4533 = **0.4533 V/V**, 6.3 V → 2.856 V, full scale (VA 3.3 V) 7.28 V; R18 100R + C7 1n → AD1. **AD2** (420 V): R23 + R34 + R39 3 × 1M / R38 15k → U3 + input; U3 − input has R118–R120 3 MΩ to ISO_GND and R113 15k to the output, so gain 1.005 → 420 · 15k / 3.015M · 1.005 = **2.100 V = 0.0050 V/V**, full scale 660 V; R13 1k + C5 1n → AD2. Reference = VA = MIC5205 3.3 V output (V2 / V3), as on 5.1 (all values identical in `rv sch51 ref`). **420 V divider voltage**: 420 / 3.015 = 139.3 V per 0805 = 93 % of 150 V (datasheet above); parts table note already says "at the limit": note F4. **C69 1 µF**: TI SBOS392G (rev. Dec 2016, JLC copy for C69039), p 6, Electrical Characteristics "Capacitive load 0.1 … 10 µF", so 1 µF ± 10 % is inside. REF1 footprint `SOT-23_Proteus` (descr: pad 1 = JEDEC 3, pad 2 = JEDEC 1, pad 3 = JEDEC 2): pad 2 = +3V3 (IN, pin 1), pad 3 = VOUT (OUT, pin 2), pad 1 = GND (pin 3), which matches SBOS392G p 4 Pin Functions (IN 1, OUT 2, GND 3) |
| B5 | FAIL | Every number in the J2_PINOUT.md table equals the recomputed value: bias 2.5 × 1.96 / 2.96 = 1.6554 V − 0.62 mA × 22 Ω (bias loads 2 × 1.642 / 7.13k + 1.642 / 15.33k + 1.642 / 33.33k = 0.62 mA) = 1.642 V; VAC 0.004 / ±400 V; DC_LINK 0.0050 / 652 V; AUX 0.17603 / 18.5 V; 5V 0.400 / 8.15 V; PFC 9.71 / −15.6 / +15.7 A; DAB 4.40 / ±7.1 A; heater 2.00 / ±3.2 A; Vos 7 mV × NG / G / Rs = 1.47 / 1.43 / 1.41 A → ±14.1 / ±5.6 / ±1.8 A; τ 0.6 ms; C61 100 nF. **Mismatches in the text around the table:** (a) "All analog channels are referred to +1V65_BIAS" is wrong for DC_LINK, AUX, 5V_MEAS (zero = 0 V), F2; (b) the table does not say that DHB_I, PFC_I1 and AUX moved to other ADC channels than on 5.1 ("unchanged" / "5.1 unbuffered" in the 5.1 column), F1; (c) the HEATER_I bullet says the 5.1 tap was at the Q10 source via, but the 5.1 tap is at R30 pad 1, F5; (d) AD1 / AD2 (0.4533 V/V, 0.0050 V/V) are not listed, F3 |
| B6 | PASS | `rv sch cmp51 3`: ISO1 / ISO2 value + slot footprint (CHANGES 3a, OQ 13), ISO2 pins 4 / 13 DAB_DIS / DAB_DIS_SEC (3.3). `cmp51 8`: C122–C125 (4.11, 4.6), C11 / C63 (4.11), U1 (4.10b). `cmp51 9`: C126 / C127 (4.2), R49 / R80 12k (4.3), R65 / U8 net rename from the C127 insertion, DRV1 / DRV2 + R1 / R14 / R19 / R20 nets (3a, P1's). `cmp51 10`: U4 (4.10b). Shunt value change (sheets 5–7) = 6.2 |
| C1 | PASS | `rv sch ref J2` vs `rv sch51 ref J2`: pins 1–17, 19–36, 41, 44, 45, 47 identical. Changes: 18 F16 (single pin) → DAB_DIS (CHANGES 3.3); 37 DHB_I → GND; 38 CUK_CAP_MEAS_RAW (single pin on 5.1, `rv sch51 net`) → DHB_I; 39 HEATER_CAP_AD_MEAS (single pin) → GND; 40 AUX → GND; 42 ADA4 (single pin) → PFC_I1; 43 PFC_I1 → AUX; 46 / 48 / 50 single pins → GND; 49 → 5V_MEAS. All are in CHANGES 4b / NEXT_REVISION 4b / sheet 4 note (sheet04.py l 56–57) and in the J2_PINOUT "All pins" table. Supply pins unchanged: 1 / 35 / 36 GND, 2 5V. The card's own `reference/power_board_header.csv` (card J1 n ↔ J2 n ± 1) gives J2-37 = ADB6, 38 = ADA6, 40 = ADA5, 42 = ADA4, 43 = ADB3, 49 = ADB0, the same as sheet04.py `J2_PINS`. The grounded pins are card ADC-mux inputs (findings 04 A3); the csv's load column still describes 5.1 (owner open item). Firmware consequence: F1 |
| C2 | PASS | Into the card: all analog pins come from op-amps on +3V3 / GND (U1, U4 LMH6643; U6, U8 TLV316; U10 TLV9062) through 33–100 Ω, so they stay within 0 … 3.3 V whatever the input (VAC / DC link / AUX overvoltage only rails the amplifier). HT_SDATA / CUK_SDATA come from ISO1 / ISO2 VDD1 = +3V3; RX from U11 VDDA = +3V3. From the card: ISO1 / ISO2 / U11 CMOS inputs (VDD1 3.3 V, "TTL-compatible inputs, µA leakage", CA-IS372x rev C p 19); UCC21520 INA / INB / DIS on DRV3 / DRV5 (high-impedance logic, VCCI 5 V side); UCC27511 IN+ (P1); GPIO_BYPASS_RLY into R44 2.2k + R32 2.2k = 1.5 mA at 3.3 V (as 5.1) |
| C3 | PASS | XKB drawing X1321FV-2x25-C43D24 rev A0 (JLC API C2881768 datasheet, fetched 2026-11-29, 1 page): PCB layout Ø0.70 mm, pitch 1.27 × 1.27, pin 0.45, 1 / 2 across the rows, 3 beside 1, rating 250 V / 1 A, body 3.00 × (1.27·25 + 0.40). Footprint (`rv bq fp J2`): drill 0.7, pad 1.02, pad 1 (33.135, −22.156), pad 2 (34.405, −22.156) across, pad 3 (33.135, −20.886) along, pad 50 (34.405, 8.323). `rv bq51 fp J2`: same anchor (33.135, −22.1563), rot 0, same pad 1 / 2 / 50 positions. JLC stock today 162 |
| D1 | PASS | CA-IS372x rev C (JLC copy for C5337993) p 3–4, table 6-1: 1 GNDA, 3 VDDA, 4 VI1 (A in), 5 VO2 (A out), 7 GNDA, 9 GNDB, 12 VI2 (B in), 13 VO1 (B out), 14 VDDB, 16 GNDB, NC 2 / 6 / 8 / 10 / 11 / 15 (may float, note 1). Netlist: 4 = TX (card → far end), 5 = RX, 12 ← R136 ← J4-2 TXD in, 13 → R137 → J4-4 RXD out, VDD1 +3V3, VDD2 UART_3V3 = J4-6. Board (`rv bq fp J4`): pad 1 ISO_UART_GND (y −89.0), 2 UART_TXD, 3 GND, 4 UART_RXD, 5 GND, 6 UART_3V3, which is the given order. Default-high output (JLC describe "Fail-safe output High Level") |
| D2 | PASS | `rv bq padgap`: ISO1.1–C97 1.29 mm, ISO2.1–C98 1.26, ISO1.16–C59 1.52, ISO2.16–C103 1.15, U11.3–C134 0.0 (C134 on B.Cu under pin 3), U11.14–C135 0.86, AD1.1–C104 0.88, AD2.1–C105 0.88 mm (edge to edge). All 100 nF ceramics at the pins, within the datasheet's 0.1–1 µF bypass (CA-IS372x rev C p 19) |
| D3 | PASS | `reports/next/erc.rpt` (2026-11-28 21:49, newer than the sheets): 0 errors, 15 warnings. 12 × `isolated_pin_label` = the 12 free J2 pins G15, K16, EPWM1A, L16, N14, N15, N16, P15, P16, T15, R16, T14 (single-pin labels by design, J2_PINOUT "Free pins"): harmless. 3 × `ground_pin_not_ground` = VSSA (pin 14) of DRV5, DRV6, DRV3: the high-side channel reference sits on the switch node by design (CHANGES 6.b): harmless |
| E1 | PASS | Unconnected pins: PWM2 pin 9 NC (datasheet NC, CHANGES 1.5); ISO1 pin 15 = output of the channel whose input (pin 2) is tied to GND; U11 NC pins (may float); LMH6643 / TLV9062 both halves used; TLV316 / LMH6643 have no shutdown pin; MIC5205 / TPS73033 EN tied to VIN (V2 3 = 1, V3 3 = 1, V4 3 = 1, `rv bq fp`) |
| E2 | PASS | Pull-downs on card signals (`rv sch net`): PFC_PWM1 / 2 R71 / R69 10k; PRI_DHB_HI / B12 R73 / R74 10k; EPWM5A / 6A R78 / R77 10k; GPIO_BYPASS_RLY R32 2.2k; DAB_DIS R129 10k (enabled when not driven: owner decision, OQ 4). EPWM2A / EPWM2B (DAB secondary PWM into ISO2.2 / .3) have **no** primary pull-down, as on 5.1 (`cmp51 3`: those pins unchanged). If the card's tri-stated pins with weak pull-ups (card `docs/ti60_requirements.md` l 113) lift both inputs, DRV6 sees both inputs high. With the R127 / R128 DT resistor both outputs then go low (TI SLUSCJ9F rev Nov 2024, p 24, 8.4.2.2), so there is no shoot-through. Note in F6 |
| E3 | PASS | `parts_table.py board`: 380 footprints, 0 field differences. `rv sch check`: 369 parts, 0 differences. Sheet notes against values: sheet 8 note "LMH6643 Vos ≤ 5 mV … = 1.0 A" conflicts with NEXT_REVISION 4.10b "3.4 mV max at 25 °C (5 mV was the LMH6642/44 figure)"; sheet 4 note "full scale 8.25 V" against J2_PINOUT 8.15 V (3.3 V vs 3.26 V basis). Both are doc notes (F5) |

## Findings (ranked, most severe first)

### F1 Firmware notes do not flag the ADC channel moves against 5.1
- Severity: **should fix** (document; the board is right)
- What is wrong: three analog channels moved: DHB_I J2-37 / ADB6 → J2-38 / ADA6; PFC_I1 J2-43 / ADB3 → J2-42 /
  ADA4; AUX J2-40 / ADA5 → J2-43 / ADB3. 5V_MEAS is new on J2-49 / ADB0. The table "Firmware constants and bring-up
  cautions (5.2)" in `kicad_next/J2_PINOUT.md` gives the 5.2 channel but not the move. It calls DC_LINK "unchanged"
  and AUX "5.1 unbuffered" in its 5.1 column. Suppose the existing card is started on 5.2 with its 5.1 firmware. Its
  PFC_I1 input (ADB3) then reads AUX_MEAS ≈ 2.64 V, a phantom (2.64 − 1.642) × 9.71 = **+9.7 A** (+12.1 A on the old
  12.13 A/V scale), which can trip or mis-steer the PFC. Its DHB_I input (ADB6) reads GND = −7.2 A, and AUX reads
  0 V. The move itself is documented: CHANGES 4b, NEXT_REVISION 4b ("Firmware: update the channel map"), the sheet 4
  note. It is missing from the one section that is meant to collect bring-up cautions.
- Evidence: `rv sch ref J2` vs `rv sch51 ref J2` (5.1: 37 DHB_I_MEAS, 40 AUX_MEAS, 43 PFC_I1_MEAS; 5.2: 38, 43, 42).
  Card `reference/power_board_header.csv` rows `37,38,ADA6`, `38,37,ADB6,…DHB_I_MEAS`, `39,40,ADA5,…AUX_MEAS`,
  `44,43,ADB3,…PFC_I1_MEAS`. AUX at 15 V = 15 × 0.17603 = 2.64 V.
- Smallest fix: add a column "card ADC 5.1 → 5.2" to the J2_PINOUT firmware table: DHB_I ADB6 → ADA6, PFC_I1
  ADB3 → ADA4, AUX ADA5 → ADB3, 5V_MEAS – → ADB0, others unchanged. Add one bullet: "update the channel map before
  the first power-up with the PFC enabled".
- Confidence: high.

### F2 "All analog channels are referred to +1V65_BIAS": wrong for DC_LINK, AUX, 5V_MEAS
- Severity: **should fix** (document that misleads the firmware writer)
- What is wrong: `kicad_next/J2_PINOUT.md` l 11 says all channels are referred to the 1.642 V bias, with the zero to
  calibrate at start-up. DC_LINK_MEAS, AUX_MEAS and 5V_MEAS are referred to GND (zero = 0 V). A firmware that
  subtracts 1.642 V there reads DC+ 328 V low and AUX / 5V wrong. Only the four current channels and VAC sit on the
  bias.
- Evidence: `rv sch sheet 4`: R17 15k U6+ → **GND**, R12 4.7k → GND, R134 10k → GND. Compare `rv sch sheet 9`
  R80 → +1V65_BIAS and sheets 8 / 10, where Rb goes to +1V65_BIAS.
- Smallest fix: "The current channels and VAC_MEAS are referred to +1V65_BIAS …; DC_LINK_MEAS, AUX_MEAS and
  5V_MEAS are referred to GND (zero = 0 V)."
- Confidence: high.

### F3 AD1 / AD2 scales are not in the firmware table
- Severity: **note**
- What is wrong: the isolated ADCs are read over SPI by the same firmware. Their scales are unchanged from 5.1 and
  appear in no 5.2 document: AD1 heater 0.4533 V/V (6.3 V → 2.856 V, full scale 7.28 V); AD2 420 V 0.0050 V/V
  (420 V → 2.100 V, full scale 660 V). The reference of both is VA, the MIC5205 3.3 V output (its tolerance enters
  the scale, as on 5.1).
- Evidence: B4 row (R54 / R55 / R121 / R122; R23 / R34 / R39 / R38, R118–R120 / R113).
- Smallest fix: two rows in the J2_PINOUT table ("AD1 via ISO1 / HT_SDATA", "AD2 via ISO2 / CUK_SDATA",
  12-bit, ref = VA 3.3 V).
- Confidence: high.

### F4 1 MΩ 0805 dividers run close to the 150 V working voltage
- Severity: **note** (same parts and values as the bench-verified 5.1)
- What is wrong: R23 / R34 / R39 (420 V → AD2) carry 139 V each at 420 V (93 % of 150 V). R16 / R15 / R10 (DC
  link) carry 133 V at 400 V, 150 V at 450 V and 161 V at the 483 V PWM2 LOVP trip. The VAC legs carry 124 V at
  264 Vrms.
- Evidence: UNI-ROYAL thick-film chip resistor datasheet (JLC copy for C17514), p 5: 0805 max working 150 V,
  overload 300 V. Values from `rv sch ref`; unchanged in `rv sch51 ref`.
- Smallest fix: none needed for this order. A later revision could use 4 × 1M or 1206 (200 V).
- Confidence: high.

### F5 Stale lines in the documents of this slice
- Severity: **note**
- What is wrong:
  - `kicad_next/J2_PINOUT.md` l 26–27 says the "5.1 / early-5.2 tap at the Q10 source via read 12.5 mm of power
    track". The 5.1 tap was at R30 pad 1: `rv bq51 net HEATER_CURRENT` gives the via at (−11.2, −79.1), with R30.1
    at (−11.2, −80.4). Only early 5.2 had the fault.
  - The sheet 8 note (sheet08.py l 42) "LMH6643 Vos ≤ 5 mV … = 1.0 A" conflicts with NEXT_REVISION 4.10b (3.4 mV
    max at 25 °C, 0.86 A on 4 mΩ).
  - CHANGES 1.1 still says "8 SN5 → D14 (−5V_SEC)". The net is −15V_SEC since NR 1.13.
- Evidence: as quoted.
- Smallest fix: edit the three lines.
- Confidence: high.

### F6 Minor layout / default-state notes
- Severity: **note**
- What is wrong:
  - R159 / R160 (B.Cu, 97 mW each) end ≈ 0.45 mm in plan from the C102 can edge, on the other board side. The
    six resistors dissipate 0.58 W in an 18 × 4.6 mm strip. The parts are no longer under C102 (the old finding is
    fixed); this is only local warming of the can base.
  - EPWM2A / EPWM2B have no primary pull-down (same as 5.1). DRV6's dead-time logic blocks shoot-through when both
    inputs are high (E2).
- Evidence: A3, E2 rows.
- Smallest fix: none for this order.
- Confidence: medium. The can temperature is not measured.

## Compared with 5.1
- **Equal**: J2 position, pins 1–36 except 18 (now DAB_DIS) (C1, C3); divider values and scales of DC link, AUX,
  AD1, AD2; isolator pinouts (CA-IS3761LW = Si8661 pinout, CHANGES 3a); REF1 footprint and pin use; supply pins
  of the card.
- **Better**: VAC no longer clips at 264 Vrms (0.004, ±400 V); DC_LINK / AUX buffered or filtered against mux
  leakage; bias buffered (U9); LMH6643 range and common mode (findings 08 C1); heater Kelvin tap restored (B1);
  bleeder R68 inside its rating (39 % instead of 236 %); J2 drill fits the socket pin; new 5V_MEAS channel;
  DAB_DIS gives a hardware off path.
- **Worse (given decisions)**: current ranges ×0.8 with 5 mΩ (PFC ±15.6 A instead of ±19.5 A), still ≥ 2.3× the
  230 V worst-case peak. The ADC channel map changed, so the firmware must be updated (F1).

## Could not verify
- The card's 5 V current against the socket's 1 A per contact (XKB drawing). The card repository states no
  current. Pin 2 carries it alone, as on 5.1.
- MIC5205 / TPS73033 / TLV316 / LMH6643 datasheet limits were not re-fetched. The LDO loads (A2) are estimates
  from the CA-IS376x table plus small op-amp currents. The U9 / R131 / C48 buffer stability is open question 6 of
  CHANGES (simulation / bench).
- Whether the existing card drives EPWM2A / B or tri-states them at power-up (card hardware, outside the repo).
- TR1 bobbin pin numbering direction against the footprint (owner item 01 F2: bobbin not measured).

## Outside scope
- **P5**: R124 2.61k (C245506) JLC stock **75** today (JLC API), 1 per board. C2881768 stock 162, C2073455 321.
- **P5 / owner**: card repository `reference/power_board_header.csv` still shows the 5.1 ADC use and ball D15 for
  card pin 17 (J2-18), already an open owner item.
- **P1**: UCC27511A input threshold at 3.3 V drive (PFC_PWM1 / 2) not checked here.
