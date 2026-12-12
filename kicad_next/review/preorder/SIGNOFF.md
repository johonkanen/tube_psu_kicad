# Pre-order sign-off: tube_power 5.2 (2026-11-29, commit 8c86a96 = stage 18e + checklists)

**Status after stage 18f (same day):** item 1 done (SMD-only assembly, `THT_BY_HAND`); D1–D9 done except the external fuse rating (owner to record) and the C19 / C30 stock figure in the parts table (check on the day). Item 2 closed: owner confirmed 2026-11-29 that the 10 PWM2 are in the private JLC stock. Owner addition: primary plate L brackets at H4 / H7 (README stage 18f). 2026-11-30: J4 stays a plain 1×6 header (pin order = reference for the amplifier's W18 link); U11 side-2 current corrected to CA-IS372x Version 1.08 (≈ 6 mA max at 12 Mbit/s); documentation audit applied. Closed 2026-11-30: external fuse 4 A slow-blow (D4), plate floating as on 5.1, C19 / C30 hand-fitted (43 in stock ≥ 10 needed). **2026-12-01: stage 19a changed copper after this sign-off** (current necks: Q8 source tongue, heater SR source vias, R83 GND via; README stage 19a); DRC, domain and creepage checks re-run, Gerbers regenerated. **2026-12-12: stage 20a changed the TR3 pins after this sign-off** (owner: winding ends on pins 4 / 6 and 11 / 13, one pin per end, pins 1 / 16 soldered for support, drill 1.3 mm; README stage 20a, CHANGES 6.15); P1–P5 statements about TR3 pins 4 + 5 / 7 + 8 / 9 + 10 / 11 + 12 describe the board before it. DRC, domain and creepage checks re-run, Gerbers regenerated.

**Overall verdict: GO after the fixes listed below.** None of the five agents found a blocker in the copper, the
schematic or the bare-board files. Everything below is either a decision to make in the order form or a document
fix.

| Agent | Verdict | Findings |
|---|---|---|
| P1 power stages | GO | [findings/P1_power_stages.md](findings/P1_power_stages.md) |
| P2 aux / measurement / J2 | GO after document fixes | [findings/P2_aux_measurement_control.md](findings/P2_aux_measurement_control.md) |
| P3 isolation / safety | GO after document fixes | [findings/P3_isolation_safety.md](findings/P3_isolation_safety.md) |
| P4 layout / mechanical | GO after document fixes | [findings/P4_layout_mechanical.md](findings/P4_layout_mechanical.md) |
| P5 fab / order | GO after document fixes | [findings/P5_fab_order.md](findings/P5_fab_order.md) |

What was confirmed:
- **Checks:**
  - `jlc_fab.py --check` up to date;
  - `fab_check.py` clean;
  - the `/mnt/c` copy identical;
  - `make_board.py --check` OK;
  - `check_domains.py` 0 below limit, also with slots narrowed by 0.2 mm per side and with rounded corners.
- **Creepage:** the 2026-11-24 creepage run still applies, because the board diff since `21db0c2` is values and DNP
  only.
- **Netlist, parts and documents:**
  - every pin-out right (SICD KA, cathode on DC+);
  - every scale recomputed and matching;
  - the parts table, board, BOM and CPL agree;
  - every JLC limit met (J2 ring 0.16 / 0.15 mm).

## Must settle before paying for the order

| # | Item | Source | Action |
|---|---|---|---|
| 1 | **Through-hole split.** The fab package puts 23 THT parts in the JLC BOM / CPL ("top 117 parts"). The owner's plan is SMD-only assembly with the large parts hand-soldered, and HAND_ASSEMBLY's order (DB1 first, C38 before CM1 / CM4) needs that. If JLC fits them, C117 (TDK, 11.0 mm max) covers 1.33 mm of DB1's west pads and DB1 can no longer be seated. | P5 F1, P4 F1 | **Decide:** SMD-only assembly. Untick the 23 THT lines, change the remark to "top 94" and list the 23 refdes as not placed. Regenerating the package with them excluded is cleaner. Either way, measure the 5.1 X-cap width: C86 / C117 overlap C84 / CM1 / R4–R6 and C64 / C66 at maximum size, the same geometry as on 5.1 |
| 2 | **PWM2 (C17699638)** has public stock of 3; five boards need 5 | P5 F2 | **Closed** – owner 2026-11-29: 10 pcs in the private JLC stock |

## Document fixes (no board change)

| # | Fix | Source |
|---|---|---|
| D1 | `J2_PINOUT.md` firmware section: three ADC channels moved since 5.1. DHB_I J2-37 → 38, PFC_I1 J2-43 → 42, AUX J2-40 → 43, plus the new 5V_MEAS J2-49. 5.1 firmware on 5.2 would read AUX as +9.7 A of PFC current. Add a 5.1 → 5.2 column and a note to update the channel map before the PFC is first enabled | P2 F1 |
| D2 | `J2_PINOUT.md:11` says "all analog channels referred to +1V65_BIAS". DC_LINK, AUX and 5V_MEAS are referred to GND | P2 F2 |
| D3 | `J2_PINOUT.md` heater bullet: Q10 / Q11 IPD60R280P7S body diode (Qrr 1.1 µC against 0.29 µC for CFD7). Add the over-current frequency raise, the HEATER_I sign check, and dead time about 210 ns at 150 kHz / 390 ns at 270 kHz | P1 F1 |
| D4 | No fuse on the board and none documented: state the external fuse (rating, position) | P3 F1 |
| D5 | TR2 (reused 5.1 EF25) is not reinforced as wound. Record that the primary ↔ heater barrier relies on the earth-referenced heater, as on 5.1, or give a re-wind spec (06 F6 has no RESOLUTIONS entry) | P3 F2 |
| D6 | `HAND_ASSEMBLY.md:52`: metal hardware at H3 / H6 must be a round head or standoff ≤ 6.0 mm, with no washer. H6 → IN2 has a 0.012 mm margin | P3 F3 |
| D7 | Stage 18d note: "fits in the 11.5 mm outline" ignores the overlap with neighbours (see item 1). PFC leg 2 loop 46.7 → 46.3 mm after stage 17a. Stage 17b DC+ vias to C70 3 → 2 not mentioned | P4 F1, F3 |
| D8 | ORDER_REMARK: "1 other cut-out" is the TR3 / Q21 primary ↔ secondary creepage slot | P3, P5 |
| D9 | Smaller stale lines: AD1 / AD2 scales (0.4533 / 0.0050 V/V) missing from the documents; the 5.1 heater tap was at R30, not Q10; LMH6643 offset 3.4 mV; CHANGES 1.1 −5V_SEC; C19 / C30 stock 103 → 43; the EMI fit is ±3 dB only away from the 3.3 kHz resonance, and `fit_check.py` compares sweep 2 with the wrong node | P2 F3/F5, P1 F2, P5 F4 |

## Notes, same as 5.1 or no action needed for this order

- PFC FETs are driven at 15 V (Wolfspeed recommends 20 V). PFC gate resistors are 5 Ω each way against 2.5 Ω on 5.1,
  and CHANGES does not explain it (P1 F7).
- Q8 is the only DAB FET without a gate–source pull-down (P1 F4).
- The CFD7 body-diode dv/dt rating is 70 V/ns against an 81 V/ns simulated worst case; the margin is 1.48–1.94× (P1 F3).
- X discharge 1.94–1.98 s worst case (about 3 % margin). No DC+ over-voltage trip is documented, and the hardware
  backstop is 460–505 V (P1 F5 / F6, P3).
- The 1 MΩ 0805 dividers are at 93 % of their 150 V working-voltage rating (P2 F4).
- IN2 and the PFC drains are on one layer, at 1.29–1.86× the current rule: check with a thermal camera on the first
  board (P4 F2).
- No rule covers hole / PE ↔ heater or PE ↔ UART: H1 is 1.89 mm from 6V3 (P3).
- Tight stock: CM1 / CM4 20 (presale 6); AD1 / AD2 presale −44 (P5 F3). JLC does not support square-cornered
  slots, but the rounded-corner check passes (P5 F4).
- Rotations: 22 sampled CPL rows recompute correctly. Tick off `ROTATION_CHECK.md` in JLC's preview.

## Open owner items (unchanged, not blockers)

Caliper check and plate design; L1 / L2 inductance; TR2 data; heatsink potential (Q8 / Q21 heatsink 4 mm air to the
DC+ pour, P3); H2 washer; the card's `power_board_header.csv`; CA-IS3761LW VDE scope; `dab_spice.py` CFD7; bench items
in RESOLUTIONS.md.
