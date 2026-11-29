# P3: isolation, creepage / clearance and mains safety (whole board)

Read `kicad_next/review/preorder/README.md` first: it holds the rules, the given decisions and the findings format.
Output: `kicad_next/review/preorder/findings/P3_isolation_safety.md`.

## Scope

**The whole board:**
- isolation domains PRI / SEC / HEATER / UART / PE;
- creepage and clearance on every layer;
- the creepage slots;
- the mounting holes;
- mains safety parts.

Background: `review/10_isolation_creepage.md`, `findings/10_*`, and the README sections "Isolation domains and
creepage / clearance (D6)", "Stage 13b", "Stage 13c" and "Stage 13d".

You may run `python3 tools/next/check_domains.py kicad_next/tube_psu_5_2.kicad_pcb`, which is light. Do **not**
run `check_creepage.py` or any `kicad-cli pcb drc`.

## A. Domains and required distances

- **A1.** `python3 tools/next/setup_project.py --check`: every net is in one class, and every class is in one
  domain. Spot-check about 10 nets near the barriers (`rv bq classes`, `rv bq nets`).
- **A2.** Recompute the required distance for each barrier from first principles. The barriers are:
  - PRI ↔ SEC (reinforced);
  - PRI ↔ HEATER (410 Vrms basis with the −100 V bias, stage 13d);
  - PRI ↔ UART;
  - SEC ↔ HEATER;
  - PRI ↔ PE.

  For each, take the working voltage (state its derivation), pollution degree 2, material group IIIa (or the
  laminate's CTI if documented), and creepage / clearance from IEC 62368-1 or IEC 60664-1. Fetch the tables, or
  quote them from a source fetched now. Compare with the limits the project uses (`kicad_next/tube_psu_5_2.kicad_dru`,
  README D6).
- **A3.** Run `check_domains.py`: 0 below limit. Note the smallest margin for each barrier.

## B. Is the last creepage run still valid?

`reports/next/creepage.json` (0 violations) is from 2026-11-24 19:08, on the stage-17b board `21db0c2`. Since then,
stages 18a / 18b / 18d / 18e are supposed to be value / DNP only.

- **B1.** Prove or refute it: `git diff 21db0c2 HEAD -- kicad_next/tube_psu_5_2.kicad_pcb`. Every changed line must
  be a property (Value / LCSC), DNP or attribute line, with no copper, pad, footprint position or outline change.
  Show the filtered diff command and its result.
- **B2.** Read `creepage.json`: four passes, 0 violations, the rules it covered. Does any barrier from A2 lack a
  pass? (For example SEC ↔ HEATER, or anything to PE.)

## C. Slots, holes and the outline

- **C1.** `rv bq slots`: there are five cut-outs (`fab/ORDER_REMARK.md`). The three at ISO1 / ISO2 / U11 are 1.5 mm
  (stage 13b). The two at TR1 and the other cut-out are 1.2 mm. Check that each sits under its isolator or
  transformer barrier, and that its width minus JLC's tolerance still gives the slot credit `check_domains.py`
  assumes. For each, check that it fully separates the pad rows: the slot ends extend past the outermost pads by enough to make the surface path round the slot ≥ the
  required creepage.
- **C2.** Mounting holes H1 … H8 (H5 removed):
  - no copper ring;
  - the keep-off from a 6 mm screw head to every copper net, with the domain;
  - nylon hardware at H2 / H4 / H7 / H8, which holes are earthed metal, and whether that is consistent with the PE
    concept.
- **C3.** Transformers TR1 / TR2 / TR3: the pin-row creepage on the board (primary pins to secondary pins), and
  whether the transformer construction (bobbin, tape, triple-insulated wire) provides the rest. The construction is
  a document check against `EEL19_DESIGN.md` / `DAB_TRANSFORMER.md`.

## D. Inner layers and layer to layer

- **D1.** No DC+ or power-GND copper on In1 … In4 (given decision): run `rv bq net DC+` and look at the zone and
  track lengths per layer.
- **D2.** Layer-to-layer distance through the prepreg / core, where different domains overlap in plan view. The
  stackup thicknesses come from JLC06161H-7628D (fetch the JLC stackup page). This is distance through insulation;
  compare with the 0.4 mm reinforced requirement of 62368-1 for a single layer, or the "thin sheet" rules.
  `check_domains.py` covers part of this: say which part.

## E. Mains safety parts

- **E1.** X capacitors are X2 class (C86 / C117 B32923C3105M026; C38 the owner's part). Check the discharge to
  60 V within 2 s: confirm P1's C2 independently or cite it, with the worst-case capacitance.
- **E2.** Y capacitors C65 / C81 / C84 / C85 and C82:
  - Y1 / Y2 class against the barrier they bridge (a reinforced barrier needs Y1, or two Y2 in series);
  - the total touch / protective-conductor current at 264 V, 50 Hz, against the limit for the equipment class.
- **E3.** Fusing: the board has no fuse on the 5.2 sheets. Confirm 5.1 has none either (`rv sch51 kind F`), and
  find where the documents say the over-current protection is (an external inlet fuse?). If it is documented
  nowhere, this is a should-fix for the documents.
- **E4.** PE: the path from the PE terminal to the Y capacitors and to any earthed holes. Check its copper width
  against a fault current (the fuse rating from E3).
- **E5.** Isolator ratings against the barrier:
  - ISO1 / ISO2 (CA-IS3761LW, wide body) and U11 (CA-IS3721HW);
  - V_IORM / V_IOWM and creepage of the package, against A2;
  - certificates as recorded in CHANGES 6.a.

  The owner accepted them: only flag a figure that is wrong.

## F. Things the reviews may have missed

Look for:

- any copper of one domain inside another domain's area;
- test points, vias or stitching near a barrier;
- zone fills that changed since the last fill (the zones are as stored);
- footprints whose courtyard crosses a slot;
- 3D bodies (heatsinks, transformer cores) that bridge a barrier in the air above the board. Metal heatsinks: see
  P4 for the potential.
