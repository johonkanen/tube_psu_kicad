# P5: fabrication and assembly package, order readiness, documents (wave 2, last)

Read `kicad_next/review/preorder/README.md` first: it holds the rules, the given decisions and the findings format.
Output: `kicad_next/review/preorder/findings/P5_fab_order.md`.

## Scope

**Package and order:**
- `kicad_next/fab/` (from `tools/next/jlc_fab.py`);
- the owner's copy `/mnt/c/dev/tube_psu_5v2_jlc`;
- the order parameters in `kicad_next/fab/README.md`;
- `ORDER_REMARK.md`, `ROTATION_CHECK.md`, `HAND_ASSEMBLY.md`, `NOT_ASSEMBLED.md`;
- the parts table `lib/jlc_parts_next.csv`.

Background: `review/14_fab_assembly_package.md` and its findings. Read the wave-1 findings in `preorder/findings/`
as leads only.

You are the only agent that runs a KiCad job. First run `rv guard`: no lock file, and no other `kicad-cli` / `kipy`
job running. Run KiCad jobs one at a time, in the foreground.

## A. The package is this commit

- **A1.** Run `git status --short` and `git rev-parse --short HEAD`. Only `kicad/tube_psu.kicad_pro` and the
  `.history` directories may be dirty. The fab README / remarks name the right revision, or say none (finding 14 F9).
- **A2.** `python3 tools/next/jlc_fab.py --check` reports the package up to date. It regenerates into a temporary
  directory and ignores the embedded dates.
- **A3.** `python3 kicad_next/review/tools/fab_check.py` (independent cross-check): report every non-OK line.
- **A4.** `diff -r kicad_next/fab /mnt/c/dev/tube_psu_5v2_jlc` shows no difference (or list it).

## B. Bare board

- **B1.** Gerber set:
  - six copper layers in the right order (F.Cu, In1 GND, In2 Signal_HV, In3 Power, In4 GND, B.Cu);
  - masks, paste, Edge_Cuts with the internal slots;
  - **no silkscreen** (given decision);
  - the zip contains exactly these plus the drills.
- **B2.** Drills:
  - PTH and NPTH files;
  - the smallest drill and the smallest annular ring (J2 0.159 mm) against JLC's 6-layer capability (fetch
    jlcpcb.com/capabilities/pcb-capabilities now);
  - slots: the five internal cut-outs in Edge_Cuts (3 × 1.5 mm, 2 × 1.2 mm, per `ORDER_REMARK.md`): check that JLC
    mills that form; compare their widths with JLC's minimum and tolerance for non-plated slots.
- **B3.** Stackup JLC06161H-7628D: still offered for 6 layers at this thickness (fetch JLC's stackup page). The
  layer order in the Gerbers matches the stackup's layer names. Outer 1 oz / inner 0.5 oz are what the current-width
  calculations assume (README).
- **B4.** Board size, minimum track / space and minimum hole-to-copper against JLC limits. Compare with the README
  "JLC manufacturing limits" table, and re-check the table against the capabilities page fetched now.

## C. Assembly

- **C1.** BOM ↔ CPL ↔ board:
  - every CPL designator has one BOM row with an LCSC number;
  - every BOM designator is in the CPL;
  - DNP parts (C10, C26), consigned or hand-fitted parts (C38, the DAB FETs, Q5 / Q6 / SICD1 / SICD2, the
    transformers, the large THT parts) are in neither;
  - the board has no SMD footprint that is in neither the CPL nor `NOT_ASSEMBLED.md`.
- **C2.** Stock and price today. For every LCSC number in the BOM, query the JLC API (see the README, rule 5).
  Report:
  - stock against quantity × 5 boards (no board count is recorded; 5 is the assumption);
  - basic / extended;
  - unit price.

  Flag every part out of stock or below 2 × the need, and every part whose `componentModelEn` disagrees with the
  parts table. Known tight ones: C105987, J4, CM1 / CM4.
- **C3.** Part ↔ footprint: for about 15 parts, check that the LCSC package equals the board footprint's package
  and pad pitch. Include every changed part since `ecf0024`:
  - C125439 (P22.5 film, if JLC places it; else it must be in the hand list);
  - C17904;
  - C2073455 (5 mΩ);
  - C15849;
  - C2881768 (J2);
  - the C141 part;
  - the R68 part.
- **C4.** Rotations: `ROTATION_CHECK.md` lists every polarised or asymmetric SMD part. For about 10 of them (SOT-23,
  SOIC, TSSOP, PG-DSO-12, LFPAK56, TO-252, CP_Elec, the diodes), work out the expected JLC rotation:
  - from the footprint pin 1 position and JLC's part orientation convention (fetch the JLC footprint / part image
    where possible);
  - compare with the CPL row.

  Bottom-side parts need the mirror rule. Whatever cannot be fetched stays an owner check in JLC's preview, and that
  is not a blocker if it is listed.
- **C5.** `HAND_ASSEMBLY.md`:
  - covers every part JLC does not place (the script checks the groups; confirm independently against the BOM / CPL
    complement);
  - the soldering order is buildable: C38 before CM1 / CM4, low parts before tall ones;
  - the polarity notes for SICD1 / SICD2 (cathode = tab = pin 1 on DC+), the bulk caps and the transformers are
    correct against the footprints.
- **C6.** `ORDER_REMARK.md` and the order parameters in the fab README:
  - THT parts not assembled by JLC;
  - consigned parts;
  - stackup;
  - "standard PCBA" (the special stackup excludes economic assembly);
  - edge rails / fiducials by JLC.

  Check that these agree with `HAND_ASSEMBLY.md` and the BOM.

## D. Documents the builder will use

- **D1.** The documents give the same value for every changed part (C86 / C117 / C38 / R4–R6 / shunts / J2 / DAB
  FETs / C69 / C141 / R68):
  - `fab/README.md`, `HAND_ASSEMBLY.md`;
  - `kicad_next/README.md` (newest stage), `CHANGES_5_2.md` section 6;
  - `J2_PINOUT.md`, `next_prompt.md`.

  List every stale statement that would mislead the builder.
- **D2.** The open items in `fab/README.md` are the ones the owner still has open (README "Open owner items"), and
  none of them is an unrecognised bare-board blocker.

## E. Final order go / no-go

From your own checks plus the wave-1 findings (verified by you where you rely on them), list:

1. **Must do before clicking order.** Blockers only.
2. **Do in JLC's web tool during the order.** Rotation preview, DFM, stock, stackup selection, remarks.
3. **After the board arrives.** Bench items. Do not restate the whole RESOLUTIONS list: refer to it.
