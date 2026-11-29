# Pre-order verification of tube_power 5.2: five fresh-context agents

The final check before the board goes to JLCPCB. **Five checklists, one per agent**, together cover the whole design.
Each one is written for a fresh Opus agent that knows nothing about the project. It gets the checklist file and the
repository, and nothing else.

How this differs from the fourteen design reviews in `kicad_next/review/01…14` (2026-11-23, board `ecf0024`):

- **Purpose.** Those reviews looked for design problems. This round answers one question: *can this exact commit be
  ordered?* Concretely: are the files consistent with each other, was every fix since the reviews done correctly, and
  is anything wrong that the reviews missed?
- **Stale numbers.** Forty-five commits (stages 13a … 18e) came after the reviews. Many values quoted in the old
  checklists are now wrong. Examples: C86 680 nF, R4–R6 470k, 4 mΩ shunts, STF7N60M2, the male J2 header. Read the
  old checklists and `findings/` only as background and leads. **Current values come from the netlist
  (`rv sch`), the parts table `lib/jlc_parts_next.csv` and the board (`rv bq`)**.
- **Larger slices.** Each agent covers a bigger slice of the design, so five agents cover everything.

Written 2026-11-29 against commit `62c4bba` (stage 18e). Each agent records the commit it checked
(`git rev-parse --short HEAD`). If HEAD is newer than `62c4bba`, the agent reads `git log 62c4bba..HEAD` first.

## The five checklists

| File | Agent covers | Wave |
|---|---|---|
| [P1_power_stages.md](P1_power_stages.md) | Mains input, EMI filter, inrush, PFC, DC link, heater LLC, DAB power stage, all gate drivers (sheets 2, 5, 6, 7, 11, drivers of 9) | 1 |
| [P2_aux_measurement_control.md](P2_aux_measurement_control.md) | Auxiliary flyback and rails, isolated ADCs, current / voltage measurement, J2 card interface, UART, firmware constants (sheets 1, 3, 4, 8, 9, 10) | 1 |
| [P3_isolation_safety.md](P3_isolation_safety.md) | Isolation domains, creepage / clearance, slots, mains safety (X discharge, Y caps, PE, holes), isolator ratings, whole board | 1 |
| [P4_layout_mechanical.md](P4_layout_mechanical.md) | Copper changes of stages 13a–17b, current paths, power loops vs 5.1, DRC residue, heatsink line, mechanical fit, enclosure, card | 1 |
| [P5_fab_order.md](P5_fab_order.md) | Gerbers / drills / stackup, BOM / CPL / rotations, stock on the day, hand-assembly sheet, order remarks, `/mnt/c` copy, documents | 2 (last) |

Five checklists are the default. **With only four agents**, give P2 and P5 to one agent, in that order. **With
three agents**: P1 + P2, P3 + P4, P5.

## How to run

1. **Orchestrator, once, before launching anyone.** Run `kicad_next/review/tools/rv guard`, then
   `kicad_next/review/tools/rv setup`. This builds the shared netlist / board-dump cache, so the agents do not
   each start KiCad jobs. Also confirm `python3 kicad_next/review/tools/drc_summary.py` says the DRC / ERC reports
   are newer than the board.
2. **Wave 1: start P1, P2, P3 and P4 together**, one fresh Opus agent each, working directory
   `/home/jari/dev/tube_psu_kicad`. Prompt for each:
   > Do the pre-order verification described in `kicad_next/review/preorder/PN_name.md`. Follow the rules in
   > `kicad_next/review/preorder/README.md` and in that file. Write your findings to
   > `kicad_next/review/preorder/findings/PN_name.md`. Report your go / no-go verdict and your three most
   > important findings.

   None of the wave-1 agents runs a KiCad DRC. P3 runs `check_domains.py`, which is plain python3, a few hundred MB.
3. **Wave 2: P5 alone**, after wave 1 has finished. P5 is the only agent that runs a KiCad export
   (`jlc_fab.py --check`). It may read the wave-1 findings as leads, but must verify each lead itself.
4. **Orchestrator: write `kicad_next/review/preorder/SIGNOFF.md`.** It has:
   - one table of every blocker and should-fix item from the five findings files;
   - the overall verdict: **GO**, **GO after listed document fixes**, or **NO-GO**;
   - the owner items that stay open but do not block the order (list below).

   Design fixes are **not** made by the agents. The owner decides which fixes to make, and they happen in a
   normal session afterwards.

## Common rules (every agent)

The full rules are `kicad_next/review/README.md`, "Common rules" 1–10. Read them. They are binding here, with these
changes:

1. **Read-only.** Write only your own findings file, plus scratch files under `$TMPDIR` or the session scratchpad.
   - No commit, push, stash or checkout.
   - Never run a script that saves the board or regenerates design files. That covers `route_s*.py`,
     `update_board_parts.py`, `gen_*` / `netlist_diff.py` / `setup_project.py` / `make_board.py` without `--check`,
     and `jlc_fab.py` without `--check`.
   - `python3 simulation/emi_filter/*.py` and other simulation scripts that only print are allowed.
2. **KiCad GUI closed.** Stop if `rv guard` reports a lock file.
3. **RAM.** Stay under 3 GB.
   - Only P5 runs a KiCad job, and only in wave 2.
   - Nobody runs `check_next.sh`, `check_board.py`, `check_creepage.py` or a `kicad-cli pcb drc`. Use the reports in
     `reports/next/`. If a report is older than the board, say so; do not re-run it.
   - Never `pkill -f`. Never start the KiCad AppImage with `--version`.
4. **Acceptance bar.** 5.2 must match the bench-verified 5.1 board and add creepage. Anything that could be better is
   at most a note. Severity:
   - **blocker** means the board cannot be ordered as it is: it would not work, would be unsafe, or cannot be built
     or assembled;
   - **should fix** means it works but is worse than 5.1, exceeds a rating on paper, or a document would mislead the
     builder;
   - **note** is everything else.
5. **Evidence.** Every verdict needs one of:
   - a file:line;
   - a command plus its output lines;
   - a calculation with its inputs;
   - a datasheet fact from a datasheet **fetched in this session**, with document number, revision, page and URL.

   If the source cannot be fetched, the verdict is CANNOT VERIFY. Never fill a gap from memory.
   **JLC / LCSC data:** LCSC part pages often block automated fetches. The JLC parts API works:
   `POST https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList` with JSON
   `{"keyword":"C125439","currentPage":1,"pageSize":5}`. Each item in the result has `componentCode`, `stockCount`,
   `componentModelEn`, `describe` and `dataManualFileAccessIdUrl` (a signed datasheet URL, valid about 30 minutes).
6. **Privacy.** The owner's name and e-mail address never go into a web request. Search by part number only.
7. **Scope.** Problems seen outside your slice go into an "Outside scope" list, naming the checklist that owns them.

## Given decisions: do not re-litigate, only check they are implemented as stated

Everything in `kicad_next/review/README.md` rule 6 (no silkscreen; DC+ / power GND on outer layers only; one primary
heatsink line; DRV5 A/B swap; C95 0603; H5 removed; J4 1×6; heater 4 × 3.3 nF C0G; stackup JLC06161H-7628D;
via-in-pad fine; 20V = 15V net names; ISO_GND tied to chassis), plus the owner decisions since then:

| Decision | Where recorded |
|---|---|
| Nylon mounting hardware at H2 / H4 / H7 / H8; no extra 100 nF on the DAB primary loop; no switch-node capacitor footprints; isolators CA-IS3761LW / CA-IS3721HW accepted | `review/RESOLUTIONS.md` head |
| DAB FETs Q7 / Q8 / Q19 / Q21 = IPA60R280CFD7, consigned from the owner's stock; TR3 gapped with tape, Lm ≈ 120 µH start, tuned on the bench; DAB dead time 200 ns | README stage 15d, CHANGES 6 |
| Shunts R21 / R30 / R83 / R93 = 5 mΩ KRL2012E-M-R005-F-T5; scales PFC 9.71 / DAB 4.40 / heater 2.00 A/V | README stage 15e |
| J2 = female socket XKB X1321FV-2x25-C43D24, drill 0.70 / pad 1.02 mm; mating checked against the 5.1 board (2026-11-28) | stages 15f / 15g, RESOLUTIONS 04 F1 |
| R68 = six 73.2k 1206 in parallel; C141 100 nF at DRV6 VDDB; C69 1 µF at REF3325 | stages 15a / 15b / 18a |
| SICD1 / SICD2 footprint `TO-220-2_Vertical_KA` (pin 1 and tab = cathode, on DC+) | stage 16a. **Boards from before `d3be2f7` must not be made** |
| C10 / C26 do-not-populate | stage 18b |
| X capacitors C86 / C117 = 1 µF TDK B32923C3105M026 (C125439); C38 = 680 nF X2 hand-fitted by the owner (5.1 part, no LCSC number); R4–R6 = 110k (C17904) | stages 18d / 18e, CHANGES 6.11 / 6.12 |
| Owner hand-solders the large THT parts and picks Q5 / Q6 / SICD1 / SICD2 on the bench (TO-247-3 G-D-S, TO-220-2 KA). The heatsink plate is made after that | next_prompt.md session 2026-11-27 |
| TR1 / TR3 square pins fit the existing drills (owner measured, finding 14 F2 closed) | RESOLUTIONS 14 F2 |

**Open owner items that are not ordering blockers.** Mention them only if you find one of them *is* a blocker:
- caliper check of the heatsink packages, and the plate design;
- L1 / L2 inductance;
- TR2 turns, gap, leakage and temperature;
- heatsink potential / insulation;
- H2 washer size;
- the card repository's `power_board_header.csv`;
- the CA-IS3761LW VDE scope;
- the `dab_spice.py` CFD7 update;
- the bench tuning items at the end of RESOLUTIONS.md.

## Findings format

The format is `kicad_next/review/README.md`, "Common findings format", with two changes:

- **Title line:** `# Pre-order findings: PN name  (reviewer: <model>, <date>, commit <hash>)`.
- **First section:** `## Verdict` replaces `## Summary`. Its first line is exactly one of these three:
  - **GO**
  - **GO after document fixes** (list them)
  - **NO-GO** (list the blockers)

  Up to five lines of reasoning follow.

Everything else follows the common format: one row per checklist item, in checklist order, PASS / FAIL / CANNOT VERIFY
with evidence; then the ranked findings, "Compared with 5.1", "Could not verify" and "Outside scope".

## Where things are

See the table "Where things are" in `kicad_next/review/README.md`, and the "Helper tools" section there for `rv`,
`sch.py`, `bq.py`, `drc_summary.py`, `parts_table.py` and `fab_check.py`. Newer material:

| What | Where |
|---|---|
| Status of every earlier finding | `kicad_next/review/RESOLUTIONS.md` |
| Changes since the reviews | `kicad_next/README.md` "Stage 18e" … "Stage 13a" (newest first; `rv headings kicad_next/README.md`), `kicad_next/CHANGES_5_2.md` section 6 |
| Session notes and open owner items | `next_prompt.md` |
| EMI filter model (stages 18d / 18e) | `simulation/emi_filter/fit_check.py`, `x_cap_study.py`; bench sweep in `simulation/hVHDL_ode/misc/` |
| Fab package | `kicad_next/fab/` (from `tools/next/jlc_fab.py`); owner copy `/mnt/c/dev/tube_psu_5v2_jlc` |
| Last creepage run | `reports/next/creepage.json`, 2026-11-24 19:08, on the stage-17b board (`21db0c2`) |
