# P4: layout, current paths, power loops, DRC residue, heatsink line and mechanical fit

Read `kicad_next/review/preorder/README.md` first: it holds the rules, the given decisions and the findings format.
Output: `kicad_next/review/preorder/findings/P4_layout_mechanical.md`.

## Scope

**The board copper and the mechanics.** Background:
- `review/11_power_loops_layout.md`, `review/12_thermal_mechanical.md` and their findings;
- the README stage sections 13a … 17b, and "Power, HV and ground routing" (table "Current and width");
- 5.1 as the reference: `rv bq51 …`.

Use the existing `reports/next/drc.json`. `drc_summary.py` must say it is newer than the board; do not re-run it.

## A. Copper changes since the reviews (stages 13a … 17b)

Each stage section in `kicad_next/README.md` claims numbers: necks, via counts, gaps, loop lengths. Re-measure the
main claim of each stage with `rv bq` and say whether it holds:

- **A1.** 13a: Q8 drain link, four vias on the Q8.2 path.
- **A2.** 14a: Kelvin tap of R30.
- **A3.** 14b: RES_IN ↔ IN2 3.20 mm on F.Cu.
- **A4.** 14c and 16a: the DC+ neck at SICD1 and the PFC_DRAIN_1 neck. Loops 46.4 / 46.7 mm against 5.1
  46.3 / 44.3 mm.
- **A5.** 14d: Q1 drain tab vias = 16.
- **A6.** 14e: the Q21 gate track away from the DRV6 input side.
- **A7.** 14f: C79 / C80 distance to the DRV1 / DRV2 VDD pins.
- **A8.** 14g: VAC divider pad gaps 1.25 mm.
- **A9.** 15a / 15b: C141 at DRV6 pins 11 / 9; the R68 group placement.
- **A10.** 16b: C102 clear of a 6 mm head at H8.
- **A11.** 17a / 17b: SICD2 pins x 3.40; Q19 / Q7 pins x 11.60; the DRV5 group moved; the DAB primary loop and gate
  loops not worse than before.

## B. Current paths

- **B1.** For the high-current nets, find the narrowest copper channel on each layer it uses (`rv bq net NET`, then
  `neck` / `xsec` at the narrow spots) and compare it with the current. The nets are:
  - IN1 / RES_IN / IN2;
  - AC1 / AC2;
  - L1 / L2 nodes;
  - PFC drains;
  - DC+ / GND;
  - the DAB nodes;
  - 420V / ISO_GND;
  - 6V3 / HT_GND (10–15 A).

  The current comes from P1's operating point: 115 V worst case for the input. Use IPC-2152 or the README's own
  method (outer 1 oz, inner 0.5 oz). Compare with the same path on 5.1.
- **B2.** Vias carrying power: the number per path against the current (about 1 A per 0.3 mm via, or state your
  basis).

## C. Commutation and gate loops against 5.1

- **C1.** Measure with `rv bq loop` and compare with the same loop on 5.1 (`rv bq51 loop`):
  - the PFC loop per leg: Q5 / Q6 → SICD → bulk cap → shunt;
  - the DAB primary and secondary half-bridge loops with their split capacitors;
  - the heater half-bridge loop.

  A loop clearly larger than on 5.1 is a should-fix.
- **C2.** Gate loops of Q5 / Q6 / Q7 / Q19 / Q8 / Q21 / Q10 / Q11: driver output → gate → source return.
- **C3.** Sensitive nets (shunt sense, ADC inputs, the UART on In3 / B.Cu) running next to or under switch nodes:
  list any parallel run longer than about 10 mm over a switching node without a ground layer between them.

## D. DRC residue

`drc.json` has 138 items: 136 courtyards_overlap and 2 pth_inside_courtyard.

- **D1.** Group them by part pair. For each group, decide whether it is intended (a part under a toroid or
  transformer standing high, a part under the heatsink plate with enough height, a 5.1 placement kept) or two bodies
  that collide. Use the 3D model heights or datasheet heights, and the README notes on tall parts.
- **D2.** Confirm the DRC also shows 0 unconnected, 0 parity, 0 clearance, 0 shorts and 0 dangling.

## E. Heatsink line and mechanics

- **E1.** Primary heatsink line (Q5, Q6, SICD1, SICD2, Q7, Q19, plus DB1 if on it):
  - from the footprint positions and the package datasheets (fetch them), compute each part's back-face x-coordinate;
  - compare with the stage 17b table (west 6.15 / 5.99, east 8.99 / 9.22 / 8.96);
  - the 2.34–2.56 mm plate with 0.25 mm pads.

  The plate is made later, so this is a note unless a part cannot touch any flat plate.
- **E2.** Secondary heatsink (Q8 / Q21, tab south): the keep-out "Q21 / Q8 to ISO2 under the heatsink plate"; what
  sits under it. Heatsink potential is an open owner item: only state what the board assumes.
- **E3.** Board outline, mounting holes and the edge connectors (IN1, IN2, PE, outputs, J4) are at the same
  positions as on 5.1, so the board fits the existing enclosure. Check that `make_board.py --check` covers the
  outline and holes (read-only `--check`; it is kipy-light), or compare `rv bq holes` with `rv bq51 holes`.
- **E4.** The card on J2: J2 position and pin 1 equal to 5.1. Check that nothing taller than on 5.1 sits in the area
  the card covers: C28 / C56 behind the card, C1 on its component side.
- **E5.** Tall and hand-fitted parts:
  - L1 / L2 (upright toroids on the old RM8 holes), TR1, TR2, TR3, bulk caps, CM1 / CM4, C38 / C86 / C117 (22.5 mm
    pitch film), RL1, R27;
  - no two bodies overlap in plan view where their heights collide;
  - C38 fits between CM1 and CM4 (outlines about 5.8 mm apart).
- **E6.** THT orientation marks for hand soldering: `fab/tube_psu_5_2-assembly_top.pdf` shows pad 1 / polarity for
  every polarised hand-fitted part. SICD1 / SICD2 (KA), the bulk caps and the TR pin 1 are the critical ones.

## F. Things the reviews may have missed

Look for:

- acid traps or slivers in zones near power pads;
- thermal relief on high-current THT pads (starved thermals);
- pads with too few spokes for the current;
- copper close to the board edge or the slots (JLC edge clearance);
- test access for bring-up (probe points on the rails and the gate signals). Test access is a note only.
