# Next prompt

Ready-to-paste prompt for the next agent session. Replaced at the end of every phase or session, see
PLAN.md section 9.

State written 2026-12-21. **The tube_power 5.2 board was ordered from JLCPCB on 2026-12-15** (fab package of commit `a9b0754`, `kicad_next/`). Last board stages: 20a (TR3 pins), 20b (R13 100R).

---

The tube_power 5.2 board is ordered: **do not change the board, schematic or fab files** unless the owner asks;
board changes are items for the next revision (`NEXT_REVISION.md`). Work continues on bring-up preparation, in `/home/jari/dev/tube_psu_kicad` (`kicad_next/tube_psu_5_2.kicad_pcb`, 6 layers).
Read first: this file, `kicad_next/review/RESOLUTIONS.md` (status of every should-fix finding of the fourteen reviews
and the pre-order verification), `kicad_next/review/preorder/SIGNOFF.md`, `kicad_next/CHANGES_5_2.md` section 6,
`kicad_next/fab/README.md`, and the newest "Stage" sections at the top of `kicad_next/README.md` (20b … 15a).

## Session 2026-11-25 (status check only, no design change)

- Re-verified at `1e37a8a`: `tools/next/check_next.sh` ALL PASSED, `jlc_fab.py --check` up to date. Creepage not
  re-run: stages 18a–18c moved no copper, so the 0-violation result from stage 17b stands.
- Pre-order checklist made. **Blockers for the bare board:** (1) TR1 / TR3 pin diameters vs drills (14 F2),
  (2) caliper check of C2M0160120D / C3D02060A / IPA60R280CFD7 for the heatsink plate (12 F1), (3) J2 mating height
  and orientation against the card. **Decide before ordering:** use 5.1 spares or substitutes for Q5 / Q6 / SICD1 /
  SICD2 (check substitute pin-outs against `TO-220-2_Vertical_KA`); fit of C38 / C86 / C117; land pattern of the
  5 mΩ shunts. **At the order:** `fab/ROTATION_CHECK.md` in JLC's preview, stock on the day (C105987, J4, CM1 /
  CM4 = 20), THT decision, stackup name, J2 annular ring 0.159 mm, JLC Gerber viewer / DFM. Can wait: dab_spice CFD7
  update, bench items.
- Stale line to fix: `RESOLUTIONS.md` "Checklists 12 (thermal / mechanical) and 13 (assembly) still to run". Both
  have been run.
- KiCad MCP server (`~/dev/KiCAD-MCP-Server`, KiCad 10.0.7 Python through `kicad10_python.sh`) registered for this
  project, local scope (`claude mcp get kicad`). Its tools load in a new session.

## Session 2026-11-27 (no copper change)

- Creepage slots re-checked against the pads and domains: all five correctly placed, `check_domains.py` 0 below limit.
- **14 F2 closed**: owner says TR1 / TR3 square pins are just below the limits for the existing 0.9 / 1.0 / 1.2 mm
  drills; drills unchanged (RESOLUTIONS, README, `jlc_fab.py` notes → `fab/HAND_ASSEMBLY.md`). Stale "checklists 12 / 13
  still to run" line removed.
- Owner will hand-solder the large parts and choose Q5 / Q6 / SICD1 / SICD2 on the bench (TO-247-3 G-D-S,
  TO-220-2 KA = pin 1 / tab cathode; DSC04C065 checked compatible). The plate is made after the parts are chosen, so
  the package caliper check is no longer an ordering blocker. J2 mating
  checked 2026-11-28 (position / pin 1 identical to 5.1, owner photo of the card in the 5.1 socket). **No bare-board
  blockers left.** Fab set copied to `/mnt/c/dev/tube_psu_5v2_jlc`; owner checks JLC placement (`ROTATION_CHECK.md`), then
  the order-time items (SMD-only assembly, stock, stackup, DFM).

## Session 2026-11-28: stage 18d, PFC input filter (value-only)

- `simulation/emi_filter/` (`fit_check.py`, `x_cap_study.py`): 5.1 filter model from the hVHDL_ode submodule (`misc/`,
  bench sweep fit: 19 µH DM per CM choke, ESR 0.1 Ω). Only total X capacitance helps; **C86 / C117 → 1 µF TDK
  B32923C3105M026 (C125439)**, C38 stays 470n (6 mm footprint): −7.6 dB PFC ripple into the mains at 140 kHz.
  **R4–R6 → 120k (C17908)** for the 2 s discharge with ±20 % caps (1.92 s worst case). CHANGES 6.11, README stage 18d.
- **Stage 18e**: the 5.1 board has 680 nF at C38 (owner's Mouser part), so the model is 5.1 as built. **C38 → 680 nF,
  hand-fitted (no LCSC, HAND_ASSEMBLY group 3, before CM1 / CM4)**, R4–R6 → 110k (C17904, 1.94 s worst case).
  −7.5 dB ripple into the mains at 140 kHz against 5.1 as built. CHANGES 6.12, README stage 18e.
- Fab BOM / CPL / assembly drawings regenerated (Gerbers unchanged); `/mnt/c/dev/tube_psu_5v2_jlc` refreshed.

## Session 2026-11-29: pre-order verification, stage 18f (no copper change)

- Five fresh-context agents ran `kicad_next/review/preorder/P1 … P5` on `8c86a96`: **no blocker**; sign-off
  `kicad_next/review/preorder/SIGNOFF.md`. Creepage run of 2026-11-24 still valid (board diff since `21db0c2` is
  values / DNP only).
- Stage 18f (README): **SMD-only assembly** (`THT_BY_HAND` in `jlc_fab.py`, BOM / CPL top 94 + bottom 222, the 23 THT
  parts with LCSC numbers in NOT_ASSEMBLED / HAND_ASSEMBLY); J2_PINOUT firmware fixes (ADC channel moves vs 5.1,
  channel zeros, AD1 / AD2 scales, heater P7S guard); fuse / mounting hardware / TR2 notes; **primary plate L
  brackets at H4 and H7** (nylon, insulating spacer under the feet, plate extended south to y ≈ 18.5, cut-out above
  the H4 countersunk screw; not H2 = UART island). Fab regenerated, `/mnt/c/dev/tube_psu_5v2_jlc` refreshed.
- PWM2: 10 pcs in the owner's private JLC stock (confirmed 2026-11-29; public 3). **At the order:** stock CM1 / CM4 20, C19 / C30 43; record the
  external mains fuse rating of the 5.1 amplifier.

## Session 2026-11-30 (documents only)

- **J4 stays a plain 1x6 2.54 mm pin header** (owner; the far control board uses a KK-254 friction-lock header, the
  harness is discrete wires). Its pin order 1 GND, 2 TXD in, 3 GND, 4 RXD out, 5 GND, 6 3V3 in is now the reference for
  the amplifier's W18 serial link (tube_amplifier_kicad docs/interfaces.md 6.6): **do not change it without telling the
  amplifier session.**
- U11 cable-side supply from J4-6, CA-IS372x datasheet Version 1.08 (2024-12-17) table 7.9.2: ≈ 4.3 mA typ / 6.0 mA max
  at 12 Mbit/s, ≈ 7 mA with the cable; VDDB 2.375–5.5 V; pin 6 always connected. Review 04 B1 / D4 and P2 A2 corrected
  (rev C had 3.2 mA). Sent to the amplifier session.
- Plate earthing discussed: earthing through the H4 / H7 brackets would need copper pulled back ≥ 3.2 mm (board change);
  a separate PE wire needs rated pads and shoulder washers. **Owner: the 5.1 heatsink floats → 5.2 plate floating, no
  change.** **External fuse = 4 A slow-blow** (5.1 amplifier). C19 / C30 (68 µF 450 V DAB output bulk) are hand-fitted,
  43 in LCSC stock covers 10.
- Documentation audit by two agents; stale lines fixed across the documents.
- Commits 8c86a96 … are local, not pushed.

## Session 2026-12-01: stage 19a (copper only)

- Current-capacity sweep of all high-current paths. Fixed in `tools/next/route_s19a_current_necks.py` (README stage 19a):
  Q8.3 source → In1 / In4 ISO_GND tongue (was a 0.3 mm In2 track, 0.25×), 7 HT_GND vias at the heater SR sources,
  1 GND via at R83.2. DRC 138 unchanged, check_domains 0 below the limit, creepage re-run. Fab regenerated (Gerbers
  changed), `/mnt/c/dev/tube_psu_5v2_jlc` refreshed.

## Session 2026-12-12: stage 20a, TR3 pins (symbol, footprint, copper)

- Fresh clone state: `tools/p2k` submodule initialised; this machine has no `shapely` and no `~/.venvs/cq`
  (checks run from temporary venvs). `/mnt/c/dev/tube_psu_5v2_jlc` does not exist here; **the fab copy is
  `/mnt/c/dev/tube_psu_jlc`** (owner 2026-12-12).
- Status check at `def7b85` before the change: `check_next.sh` passed, `jlc_fab.py --check` up to date, creepage 0.
- **Stage 20a (owner 2026-12-12):** TR3 winding ends on the middle pins for more distance between the core ends and
  the winding ends: primary 4 (start, DHB_CAP) / 6 (finish), secondary 11 (start, TRANS_SEC) / 13 (finish); one pin
  per end. Pins 1 and 16 have pads without a net, soldered for support (`MECH_PINS` in `setup_project.py`). Drill
  1.3 mm for the 1.0 mm pins. `tools/next/route_s20a_tr3_pins.py`, README stage 20a, CHANGES 6.15, WINDING_GUIDE 2.2,
  DAB_TRANSFORMER 5. Checks: `check_next.sh` ALL PASSED (DRC 138 unchanged), creepage re-run 0 violations. Fab
  regenerated (Gerbers, drills, HAND_ASSEMBLY changed; BOM / CPL not affected: TR3 is hand-fitted).
- The TR3 STEP model was written with CadQuery 2.8.0 from a temporary venv; if `gen_next_3d.py --check` reports it in
  the usual venv, run `gen_next_3d.py` once.
- Committed, merged to main (`eac6f6b`, follow-up `88b82a1`) and pushed.

## Sessions 2026-12-11 to 2026-12-21: order

- Owner 2026-12-11: heater LLC switches Q10 / Q11 stay IPD60R280P7S (NEXT_REVISION 5.4). Stackup JLC06161H-7628D.
- CPL: Q1 / Q2 / Q10 / Q11 placed at their pad-box centre (`4284288`). Per-LCSC rotation corrections from JLC's
  placement preview (`PREVIEW_FIX` in `jlc_fab.py`, `992b97c`): TLV316, ADC121S101, TPS73033, BSS138, REF3325 -90,
  MIC5205 +90, LFPAK Q1 / Q2 180.
- **Stage 20b** (`5783683`, value only): R13 1k -> 100R (C22775) so AD2 settles at 1 MSPS as AD1; C27 8.9 kHz
  anti-alias pole kept. CHANGES 6.16, J2_PINOUT (1 MSPS notes, SCLK isolator round trip).
- **Ordered 2026-12-15** at `a9b0754`. On 2026-12-18 the owner's full top / bottom preview images were overlaid with
  the board's pads: every position, every pin 1, all 21 diode cathodes and the three electrolytics correct; U10 now
  shows a model. `ROTATION_CHECK.md`: all 53 rows ticked.
- 2026-12-21: status documents updated; merged branch `transformer_rewire` deleted on origin.
- This machine: fab copy in `/mnt/c/dev/tube_psu_5v2_jlc`; `~/.venvs/cq` exists.

## Where the design stands

- Fully routed: 0 unconnected, 0 shorts, 0 clearance, 0 dangling, 0 parity, 0 isolation violations; DRC 138 items
  (courtyards_overlap 136, pth_inside_courtyard 2); gate `tools/next/check_next.sh` passes;
  `python3 tools/next/check_creepage.py` (four layer-split passes, ≈ 8 min) 0 violations after stage 20a (2026-12-12). Acceptance bar: match the bench-verified 5.1 board and add creepage.
- All fourteen design reviews done (`kicad_next/review/findings/` 01–14). Fixes on the board: stages 13a–13d,
  14a–14h, 15a–15g, 16a–16b, 17a–17b, 18a–18f, 19a, 20a, 20b; pre-order verification P1–P5 GO (`review/preorder/SIGNOFF.md`). **Stage 16a fixed a blocker found by review 13: SICD1 / SICD2 were reversed for a diode
  clamped tab-to-plate (cathode on the PFC drain); new footprint `TO-220-2_Vertical_KA`, copper swapped. Boards must
  not be made from any revision before d3be2f7.** Stage 16b moved C102 clear of the H8 screw head. Stages 17a / 17b put the primary heatsink line on one flat plate (SICD2 pins x 3.40, Q19 / Q7 pins x 11.60, DRV5 group 0.85 mm west). Owner decisions of 2026-11-24, all in the design:
  - 15a C141 100 nF at DRV6 VDDB; 15b R68 → six 73.2k 1206 (97 mW each); R4–R6 200k (15c) → 180k (18a) → 120k (18d) → **110k (C17904, 18e, X-cap discharge 1.94 s worst case)**; C69 1 µF at REF3325 (18a); C38 680 nF hand-fitted (18e);
  - 15d DAB FETs Q7 / Q8 / Q19 / Q21 → IPA60R280CFD7 (consigned from the owner's stock), TR3 gapped with tape,
    start Lm ≈ 120 µH (≈ 0.83 mm), DAB dead time 200 ns;
  - 15e shunts 5 mΩ KRL2012E-M-R005-F-T5 (scales PFC 9.71 / DAB 4.40 / heater 2.00 A/V);
  - 15f / 15g J2 = female socket XKB X1321FV-2x25-C43D24, drill 0.70 / pad 1.02 mm;
  - isolators CA-IS3761LW / CA-IS3721HW accepted (ratings and CMTI in CHANGES 6.a);
  - nylon mounting hardware at H2 / H4 / H7 / H8; no extra 100 nF on the DAB primary loop; no switch-node capacitor
    footprints.
- Documents: TR1 winding specification consolidated at the top of `simulation/flyback/EEL19_DESIGN.md`; firmware
  constants and bring-up cautions in `kicad_next/J2_PINOUT.md`.
- Fabrication set: `kicad_next/fab/` from `tools/next/jlc_fab.py` (the ordered package is commit `a9b0754`; SMD-only assembly, rotation check list, hand-assembly sheet, order remarks and assembly drawings; `--check` up to date; copy in `/mnt/c/dev/tube_psu_5v2_jlc` or `/mnt/c/dev/tube_psu_jlc`, by machine).
- New one-shot board-edit helpers: `tools/next/s15_common.py` (add / replace footprints from the netlist) on top of
  `s14_common.py`; `tools/next/update_board_parts.py` now also empties an LCSC field the schematic leaves empty.

## Next steps, in order

1. Heatsink line (findings 12 F1, F3): **board side done** (stages 17a / 17b): SICD2 pins x 3.40, Q19 / Q7 pins
   x 11.60 (DRV5 group 0.85 mm west). Nominal back faces (corrected 2026-12-08: datasheet dimensions end at the lead's near edge)
   west Q5 6.47 / SICD2 6.23, east Q6 8.67 / SICD1 8.97 / Q19 / Q7 8.70; flat plate 2.0 mm (1.69 - 1.98) with 0.25 mm
   pads under Q5 / Q6 / SICD1 / SICD2 only (README stage 17b correction).
   Plate fastening specified in stage 18f (insulated L brackets at H4 / H7, H4 cut-out, plate extended south).
   Still open: the owner's caliper check of the packages chosen, the plate drawing (fab README open items), notch at
   C87, plate potential (floating as documented, or earthed by a separate PE wire) and tab insulation.
2. **Update `simulation/dab/dab_spice.py` to the IPA60R280CFD7** (it still models the STF7N60M2; the CFD7 check in
   DAB_SIMULATION.md 2.9 is a scratch-run result) and re-run ZVS / losses, start-up and the ±2 % mismatch at
   Lm 120 µH / 200 ns.
3. **Order: done 2026-12-15** (rotations checked in JLC's preview, all rows of `ROTATION_CHECK.md` ticked). Left for
   the owner: buy the 23 THT parts and the consigned parts listed in `NOT_ASSEMBLED.md`; when the boards arrive,
   check the placement against `ROTATION_CHECK.md` and the assembly drawings, then solder by `HAND_ASSEMBLY.md`.
4. Bench items once a board exists: listed at the end of RESOLUTIONS.md (TR3 Lm tuning, DAB phase offset / loop gain,
   ESL caps, heater SR window / f_min, DRV6 VDDB ringing, isolator outputs during DAB switching).

## Waiting for the owner

- Caliper measurements of one C2M0160120D, one C3D02060A and one IPA60R280CFD7 (lead centreline to back face, body
  thickness) to confirm the 2.0 mm plate (datasheet drawings re-read 2026-12-08; no board change depends on it); C102 can diameter; screw-head / washer sizes at H2 and H8.
- Physical check before soldering: a C3D02060A held over SICD1 / SICD2 with the tab to the plate has its cathode
  (pin 1, tab) on the DC+ pad.
- Q5 / Q6 (C2M0160120D) and SICD1 / SICD2 (C3D02060A) are obsolete at Wolfspeed: 5.1 spares, or C3M0160120D /
  C6D04065A (diode pin-out to check).
- TR1 bobbin base outline (pin diameters closed 2026-11-27, 14 F2).
- L1 / L2 inductance; TR2 real turns (64 / 66), gap, winding temperature at 10 / 15 A, leakage both ways.
- Heatsinks: outlines, insulation pad part (potential settled: floating as on 5.1).
- J2: only the socket body height (4.3 mm) may shift the card by about 1 mm (position / pin 1 checked 2026-11-28).
- The CA-IS3761LW VDE certificate scope for the WB part.
- The card's `power_board_header.csv`: J2-18 = J1-17 = ball R3 = DAB_DIS, 5.2 ADC map.

## Standing rules

- Push only when the owner says so. Never push the sibling repo `ac_psu_kicad`.
- Subagents run on Opus. KiCad GUI closed before any board edit. RAM under 3 GB: one heavy KiCad job at a time,
  no unsplit creepage DRC, never `pkill -f`, never the KiCad AppImage with `--version`.
- Routing scripts `tools/next/route_s*.py` are one-shot records: never re-run them; new edits go into new
  `route_s16*.py` scripts on a board copy with DRC from the start.
- Commit with explicit paths; never commit `kicad/tube_psu.kicad_pro` or the `.history` directories.
