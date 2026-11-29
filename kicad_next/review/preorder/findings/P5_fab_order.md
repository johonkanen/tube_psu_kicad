# Pre-order findings: P5 fab order  (reviewer: Claude Opus 5.5, 2026-11-29, commit 8c86a96)

HEAD is `8c86a96`. `git log 62c4bba..HEAD` shows one commit, the pre-order checklists (files under `kicad_next/review/preorder/` only), so the design and fab files are those of stage 18e.

`rv guard`: no lock file. The only KiCad processes were two idle KiCAD-MCP-Server `kicad_interface.py` processes (Nov 28) and the AppImage mount. No `kicad-cli` was running and no ac_psu DRC was running. MemAvailable was 15.5 GB.

KiCad / kipy jobs I ran, one at a time in the foreground:
- `jlc_fab.py --check` (7.3 s, 287 MB RSS);
- two scratch copies of `check_domains.py` (board read-only, about 190 MB each).

The shared cache `/tmp/tube_psu_review_1000` (built 17:04 today) was used for `rv bq`.

Scratch files are in the session scratchpad (`/tmp/claude-1000/-home-jari-dev-tube-psu-kicad/19ef2053-da65-4bb7-a9d1-7a4b39b3b5ce/scratchpad/`):
- `jlc.py` / `jlc_stock.json` / `rep.py`: JLC API stock of all 103 BOM lines;
- `h2c.py`: hole-to-copper distances;
- `cd_round.py`: `check_domains.py` with milled-corner slots;
- `dl/c125439.pdf`: the TDK data sheet.

## Verdict
**GO after document fixes**:
1. Make the THT split in the PCBA order agree with the owner's plan, and fix the package to match (F1). `next_prompt.md:37,42` says the owner hand-solders the large parts and orders "SMD-only assembly". The package, however, puts 23 THT parts in the BOM / CPL, and the PCBA remark says "top 117 parts". If JLC does fit those THT parts, C117 goes in before the hand-fitted DB1. C117 then covers DB1's west pads, and DB1 can no longer be seated. Either untick all 23 THT parts and edit the PCBA remark (top 94, the 23 refdes added to "NOT to be placed"), or at least untick C117, or consign DB1 to JLC.
2. Before paying, confirm in JLC's BOM page that the owner's private stock of PWM2 (C17699638) holds at least the board count. Public stock is 3 today, against 5 needed for five boards (F2).

The bare board is ready to order:
- `jlc_fab.py --check` is up to date, `fab_check.py` gives all OK, and the `/mnt/c` copy is identical.
- Six copper layers are in the right X2 order, with no silkscreen and the five slots in GM1.
- Every JLC limit fetched today is met, including hole-to-copper and the 0.159 mm J2 annular ring.
- With the slot corners rounded as JLC mills them, the creepage still passes.

## Checklist results
| Item | Verdict | Evidence |
|---|---|---|
| A1 | PASS (note F6) | `git status --short`: only ` M kicad/tube_psu.kicad_pro`, `?? kicad/.history/`, `?? kicad_next/.history/` and the four wave-1 findings files. `git rev-parse --short HEAD` = `8c86a96`. The package names no git revision; `ORDER_REMARK.md:3` and `HAND_ASSEMBLY.md:3` say "Stage 18c" (the stage of the generator feature, not the board revision). Finding 14 F9 is accepted as a note in RESOLUTIONS:96 |
| A2 | PASS | `python3 tools/next/jlc_fab.py --check` → `jlc_fab: kicad_next/fab/ up to date (24 files)`, exit 0 |
| A3 | PASS | `fab_check.py` prints no non-OK line: "every fab file is newer than the board and the parts table"; NPTH 7/7 and PTH 592/592 holes at their board positions, per diameter; "339 of 339 CPL rows at the board footprint anchor … on the right side"; zip 13 members. The 41 board footprints not in the BOM are 11 board-only, 22 consigned, 2 dnp and 6 missing, which is the expected set |
| A4 | PASS | `diff -r kicad_next/fab /mnt/c/dev/tube_psu_5v2_jlc` → no output, rc 0 |
| B1 | PASS | `unzip -l`: 6 copper + F/B mask + F/B paste + Edge_Cuts + PTH + NPTH = 13 files; no silkscreen file. X2 `FileFunction`: gtl Copper,L1,Top · g1 L2 Inr (In1_GND) · g2 L3 (In2_Signal_HV) · g3 L4 (In3_Power) · g4 L5 (In4_GND) · gbl L6,Bot · Soldermask Top/Bot (negative) · Paste Top/Bot · Profile,NP. `rv bq slots`: 5 internal cut-outs in Edge.Cuts |
| B2 | PASS (note F4) | PTH file: drills 0.3 … 2.55, smallest 0.3 mm (via); NPTH 7 × 3.0. JLC capabilities page (https://jlcpcb.com/capabilities/pcb-capabilities, fetched today): min multilayer drill 0.15, via 0.25/0.15, PTH annular ring 0.15 min / 0.20 recommended, NPTH min 0.50, NPTH pad ring ≥ 0.45, **non-plated slot min 1.0 mm, ±0.2 mm, made by CNC**, "Rectangular holes and slots without rounded corners are not supported". Board: J2 ring (1.02 − 0.70)/2 = 0.16 mm (fab README 0.159) ≥ 0.15. Slots 3 × 1.5 (U11, ISO2, ISO1 L) + 2 × 1.2 (TR1, TR3/Q21 L polygon): worst case 1.3 / 1.0 mm ≥ 1.0. The TR3/Q21 slot is a gr_poly with square corners: `(50.815 -62) (52.015 -62) (52.015 -40.4) (68.6 -40.4) (68.6 -39.2) (50.815 -39.2)`. The ISO1 L has two square inside corners. JLC will round these corners. `cd_round.py` (slots opened with tool radius 0.595 for the 1.2 mm slots, 0.745 for the 1.5 mm slots, and also narrowed by 0.1 mm per side): `no pair of two isolation domains below its limit` both times |
| B3 | PASS | https://jlcpcb.com/impedance (fetched today): JLC06161H-7628D is listed for 6 layers. L1 Cu 0.035 / 7628 0.218 + 0.2104 / core 0.2 (inner Cu 0.0152 = L2, L3) / 7628 0.2028 / core 0.2 (L4, L5) / 7628 0.2104 + 0.218 / L6 0.035, total ≈ 1.59 mm. Outer 1 oz, inner 0.5 oz, as the README assumes. Its layer names L1 … L6 match the X2 attributes L1 … L6 and the order in the PCB remark |
| B4 | PASS | Size 163.1 × 110.1 mm (`rv bq slots`) against max 656 × 586. Min track 0.15, min gap 0.15 against 0.09 / 0.09 (fab README table, which agrees with the page fetched today; JLC still gives no inner 0.5 oz figure). Hole to other-net copper (`h2c.py` on b52.json): via hole – copper outer 0.269 (HT_SDATA via / HT_CLK track, F.Cu), JLC 0.2; via hole inner 0.279, JLC 0.2; PTH hole – track outer 0.349 (J2.47 / HEATER_I_MEAS), JLC 0.28 min / 0.35 rec.; PTH hole inner 0.457, JLC 0.3. Copper to edge / slot 0.3 against 0.2 |
| C1 | PASS | Scratch cross-check: board 380 footprints, CPL 339 = BOM 339 designators (symmetric difference empty); every BOM line has an LCSC number. Not placed: 41, all named in NOT_ASSEMBLED.md and HAND_ASSEMBLY.md. C10 / C26 (DNP on the board) and C38, Q5–Q8, Q19, Q21, SICD1/2, TR1–3, L1/2 are in neither file. SMD footprints not in the CPL: only C10, C26 (DNP) and DB1 (in NOT_ASSEMBLED) |
| C2 | PASS with flags (F2, F3) | JLC API (`selectSmtComponentList`) today, all 103 numbers found; `componentModelEn` agrees with the parts-table MPN for every line; library type agrees (38 basic, 65 extended). Below 2 × need (5 boards): **C17699638 PWM2 3 / need 5 (SHORT, public stock)**. At exactly 2 ×: C1534140 CM1/CM4 20 / need 10 (API `canPresaleNumber` 6). Others low but ≥ 2 ×: C913388 C19/C30 43 / 10 (table says 103); C245506 R124 75 / 5 (JLC attrition 10, least 15); C2073455 321 / 20; C74860 AD1/AD2 216 / 10 (but `canPresaleNumber` −44); C2881768 J2 162 / 5; C105987 756 / 20; C492405 J4 90 378 / 5. Parts cost at the 1+ tier ≈ USD 66.8 per board (excl. extended-part fees). Full table in the scratchpad `rep.py` output |
| C3 | PASS | API package strings against the board footprint (pitch from `rv bq fp`): C125439 "Plugin,P=22.5mm" / pads 22.5 mm apart, drill 1.2 (lead 0.8 per TDK); C17904 1206 / R_1206; C2073455 "2012" (2.0 × 1.25) / R_0508_1220Metric_KRL2012 (long-side terminals); C15849 0603 / C_0603 (C69 and 8 more); C2881768 "Plugin,P=1.27mm 2x25P 4.3mm" / J2 1.27 × 1.27, drill 0.7; C14663 0603 / C141 C_0603; C368302 1206 / R68 + R159–R163 R_1206; C536813 TO-252-3 / TO-252-2; C458196 LFPAK56 / LFPAK56_Proteus; C2676982 SOT-23-6; C185857 SOIC-8; C601651, C528659, C5337993 SOIC-16-300mil / SOIC-16W; C478382 VSSOP-8 / TSSOP-8_3x3mm_P0.65 (same land pattern); C445674, C784102 2220. **C125439 is placed by JLC** (it is in the BOM as THT); it is not in the hand list, which is consistent only if JLC fits THT (F1). C17699638 "BSOP-12-EP-300mil" is wrong in JLC's data. The PCBA remark already says so |
| C4 | PASS for the arithmetic; JLC side CANNOT VERIFY (owner preview) | I recomputed 22 parts: Q9, REF1, DRV1, U2, DRV3, ISO1, U11, U1, U10, PWM2, C1, C58, Q1, Q2, Q10, Q11, D4, D2, D28, AD1, AD2, DRV4. Rule: top = KiCad + corr, bottom = 180 − KiCad + corr. Every one equals the CPL value (e.g. DRV3 bottom 90 → 0, U11 top 0 → 270, C58 bottom 90 → 270). The corrections match the JLCKicadTools table fetched today (raw.githubusercontent.com/matthewlai/JLCKicadTools/master/jlc_kicad_tools/cpl_rotations_db.csv: `^SOT-23,-90`, `^SOIC-,270`, `^TSSOP-,270`, `^VSSOP-8_3.0x3.0mm_P0.65mm,270`, `^CP_Elec_6.3x7.7,180`; no LFPAK / TO-252 / SMA / SOD-323 line). JLC's own part images were not fetched. The 13 uncorrected footprint kinds and all 67 parts are in ROTATION_CHECK.md as an owner preview task |
| C5 | PASS for coverage and polarity; FAIL for consistency with JLC THT (F1) | Coverage: 30 + 11 = 41 = board − CPL (C1). Polarity against the board pads: SICD1/2 pad K (4-vertex rectangle) = DC+; C28/C29/C37/C56 pad 1 (square) = DC+; C19/C30 pad 1 = 420V; C102 pad 1 = ISO_GND, pad 2 = −100V BIAS (as the sheet says); C31/C32 pad 1 = 6V3. The pin-1 directions also match the pad offsets: TR1 pin 1 (−6.25, −5.25) NW, TR2 pin 1 (6.35, 10.16) SE, TR3 pin 4 (−20, −2.5) NW, DB1 pin 1 (−3.67, +2.55) SW (y down). Order: groups 1–6 are buildable **only if JLC fits no THT**. "C38 … fit it before the two chokes" (HAND_ASSEMBLY.md:25) and "DB1 … before any through-hole part" (:17) both conflict with CM1 / CM4 / C117 being in the JLC BOM |
| C6 | PASS except F1 / F5 | PCB remark: stackup, layer order, no silkscreen, remove order number, slots, NPTH, via-in-pad — all agree with README "Order parameters". PCBA remark: standard PCBA both sides, rails / fiducials by JLC, the NOT-placed list = NOT_ASSEMBLED (30 refdes). Inconsistent: "top 117 parts" includes the 23 THT parts, against the owner's stated SMD-only assembly (F1). Slot wording "1 other cut-out" (F5) |
| D1 | PASS with notes (F6) | `HAND_ASSEMBLY.md`, `fab/README.md`, `kicad_next/README.md` stage 18e, CHANGES 6.12, BOM: C86/C117 1 µF C125439, C38 680n hand-fitted, R4–R6 110k C17904, shunts 5 mΩ C2073455, J2 X1321FV female, Q7/8/19/21 IPA60R280CFD7 consigned, C69 1 µF C15849, C141 100 nF C14663, R68 + R159–163 73.2k C368302. These agree everywhere. The superseded 18d values ("C38 stays 470n", "R4–R6 → 120k (C17908)") remain in `next_prompt.md:48-49` and CHANGES 6.11, but each is followed by the 18e line or supersede note. They are session history, not builder instructions. `J2_PINOUT.md:19-21` gives 4 mΩ only as the old-scale column. The parts-table C86 note "inside the 11.5 mm outline" is misleading (P4 F1, confirmed below) |
| D2 | PASS | `fab/README.md` "Open items" 1–13: missing parts (consign), stock (items 2/3 now read: C105987 756, J4 90 378), rotations, THT decision, J2 ring, nylon hardware, no silk, SICD orientation, heatsink plate (caliper / H4 cut-out / C87 notch), stackup name, JLC viewer / DFM. All are owner or order-time items. None is a bare-board blocker. Owner items L1/L2, TR2, heatsink potential, H2 washer match README "Open owner items" |
| E | see below | |

## Findings (ranked, most severe first)

### F1 The hand / JLC split is inconsistent: the package has JLC fit 23 THT parts, but the hand sheet's order and the owner's plan assume SMD-only, and C117 then blocks DB1
- Severity: **should fix, must be settled in the order form before paying**. Left as packaged, the board cannot be assembled correctly. No copper change is needed.
- What is wrong:
  - The owner's plan is "hand-solder the large parts", with "SMD-only assembly" as an order-time item (`next_prompt.md:37`, `:42`).
  - The package puts 23 THT parts in the BOM / CPL. They are C19 C28 C29 C30 C31 C32 C37 C56 C64 C65 C66 C81 C82 C84 C85 C86 C102 C117 CM1 CM4 J2 J4 RL1 (fab README "Through-hole parts in the BOM").
  - The PCBA remark says "top 117 parts" (= 94 SMD + 23 THT).
  - `HAND_ASSEMBLY.md` says "JLC fits them unless unticked". But its own order needs them unticked: DB1 (hand SMD) "before any through-hole part" (:17), and C38 "before the two chokes" CM1 / CM4 (:25).
  - The physical conflict is C117 against DB1:
    - C117 has pins at x −5.324 (y −28.486 / −5.986). The TDK 1 µF body is at most 11.0 × 20.5 × 26.5 mm and centred on the leads, so it spans x −10.82 … +0.18 and y −30.49 … −3.99.
    - DB1's west pads 1 / 3 span x −1.15 … 0.85 at y −9.6 / −14.7 (`rv bq fp C117,DB1`).
    - The body therefore covers the outer 1.33 mm of both pads. It would still cover them at any width above 8.35 mm.
    - If JLC fits C117 first, DB1's west leads cannot be seated or soldered. If DB1 goes first, C117 rests on DB1's leads (P4 F1: tilt about 1.5 mm). That is what happens on the bench when the owner fits everything.
- Lead P4 F1 confirmed:
  - C86 at maximum width (x −63.15 … −52.15) also overlaps the 1206 bodies of R4–R6 (x −64.4 … −62.8, pads to −63.04) by 0.35 mm. R4–R6 are JLC SMT, so C86 rests on them whoever fits it.
  - The C84 / CM1 / C64 / C66 overlaps are JLC-THT against JLC-THT. I did not re-verify their widths.
  - These positions are identical on 5.1 (`rv bq51 fp R4,C86,C117,DB1`). 5.1's X-capacitor width is unknown.
- Evidence: TDK B32921C/D … B32928C/D, "EMI suppression capacitors (MKP)", June 2023, ordering-code table for lead spacing 22.5 mm (page 7 of 28), row "1.0 µF 11.0 × 20.5 × 26.5 B32923C3105". Fetched today through the JLC API `dataManualFileAccessIdUrl` for C125439 (LCSC copy: https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_TDK-B32923C3105M026_C125439.pdf). Board pads: `rv bq fp C117,DB1,R4,R5,R6`.
- Smallest fix, preferred:
  - At the order, untick all 23 THT lines in JLC's BOM page, as the owner planned.
  - Change the PCBA remark to "top 94 parts", and add the 23 refdes to "NOT to be placed". `ORDER_REMARK.md` already describes this edit in its footnote.
  - In `HAND_ASSEMBLY.md`, state that the THT lines are unticked. Put C117 explicitly after DB1, and C86 / C117 after the C84 / C64 / C66 discs.
  - If the owner wants JLC to fit THT after all: untick at least C117 (and C86), or consign DB1 to JLC so it goes on in SMT before the THT parts. In that case also remove C38's "before the two chokes".
  - Either way, fix `jlc_fab.py`'s HAND_ASSEMBLY / ORDER_REMARK text, so the package says what will be ordered.
- Confidence: high on the geometry and the data sheet; medium on the owner's final THT intent. `next_prompt.md` is explicit, but the package is not.

### F2 PWM2 (C17699638): public JLC stock 3, five boards need 5. The order relies on the owner's private stock
- Severity: **should fix, check at the order** (blocker for five boards if the private stock is not there).
- What is wrong: JLC API today: `stockCount` 3, `canPresaleNumber` 3. The parts table says the owner bought 10 pcs into the JLC parts stock on 2026-11-19 (fab README open item 4). That private inventory cannot be seen through the public API.
- Evidence: `jlc_stock.json`, C17699638: stock 3, extended, USD 2.0554.
- Smallest fix: in JLC's BOM page, confirm that "My Parts" / private stock is applied to PWM2 for the board count. Order at most as many boards as private plus public stock covers.
- Confidence: high (API). The private stock is CANNOT VERIFY.

### F3 Tight stock: CM1 / CM4, C19 / C30, AD1 / AD2
- Severity: **note**. With SMD-only assembly (F1), CM1 / CM4 and C19 / C30 are bought by the owner and leave the JLC order.
- What is wrong:
  - C1534140 SCF20-05-550: stock 20, need 10. That is exactly 2 ×, and the API's `canPresaleNumber` is only 6.
  - C913388 KCXE5002W680MF: 43, not the 103 of the parts table (lead P1 confirmed). Need 10.
  - C74860 ADC121S101 (AD1 / AD2, SMD): stock 216, need 10, but `canPresaleNumber` −44. Part of the stock appears committed.
  - C245506 R124: 75, need 5 plus JLC attrition 10 (lead P2 confirmed: fine).
- Evidence: `jlc_stock.json` (fields `stockCount`, `canPresaleNumber`, `lossNumber`, `leastPatchNumber`).
- Smallest fix: check these three in JLC's BOM page on the day. Buy CM1 / CM4 at once if they are hand-fitted.
- Confidence: high on the numbers, low on what `canPresaleNumber` means exactly.

### F4 Square-cornered slots: JLC "does not support" them; the milled rounding was checked and creepage still passes
- Severity: **note**.
- What is wrong: the TR3 / Q21 1.2 mm L-slot is a polygon with square ends and corners. The ISO1 L has two square inside corners. JLC's capabilities page says "Rectangular holes and slots without rounded corners are not supported". JLC's DFM may query it or round it silently. The README already says "the router leaves its tool radius in inside corners".
- Evidence:
  - `cd_round.py` (copy of `check_domains.py`) opens each slot with the largest tool that fits: r 0.595 for the 1.2 mm slots, 0.745 for the 1.5 mm slots.
  - Result: `no pair of two isolation domains below its limit (besides the accepted ones)`.
  - It still passes with every slot additionally narrowed by 0.1 mm per side.
- Smallest fix: none needed. Optionally add "corners may be rounded by the router radius" to the PCB remark.
- Confidence: high.

### F5 The PCB remark calls the TR3 / Q21 slot "1 other cut-out"
- Severity: **note** (lead P3 confirmed).
- What is wrong: `ORDER_REMARK.md` PCB remark: "2 x 1.2 mm (at TR1; 1 other cut-out)". The second 1.2 mm slot is the L-shaped PRI-SEC slot at TR3 / Q21 (x 50.8 … 68.6, y −62 … −39.2 KiCad).
- Smallest fix: "2 x 1.2 mm (at TR1, and L-shaped at TR3 / Q21)", in `jlc_fab.py`.
- Confidence: high.

### F6 Minor document notes
- Severity: **note**.
- `ORDER_REMARK.md:3` / `HAND_ASSEMBLY.md:3` say "Stage 18c". The board is stage 18e and no commit is named (14 F9 accepted). Adding `git rev-parse --short HEAD` to the generated headers would tie the package to the commit.
- fab README open item 2, "stock not read" for C105987 / J4: both read today (756 / 90 378).
- Parts-table note for C86 / C117, "inside the 11.5 mm outline": misleading, see F1 / P4 F1.
- The PCBA remark text has 966 characters. JLC's remark-field limit is still unchecked: see in the form whether it truncates.

## Compared with 5.1
- **Equal:**
  - X-capacitor, DB1, R4–R6, C84, CM1, C64 and C66 positions are identical (`rv bq51 fp`). The X-capacitor / DB1 / R4–R6 body overlaps at maximum width are therefore the same as 5.1 would have with an 11 mm-wide capacitor.
  - J2 footprint (0.16 mm ring).
- **Better:** a complete JLC package. It has BOM / CPL with checked frame, rotation tick list, hand sheet, assembly drawings, order remarks and a stackup recorded. Five milled creepage slots now pass with JLC's slot tolerance and corner rounding.
- **Different:** the larger 1 µF X capacitors (data-sheet max 11.0 mm wide) make the C117 / DB1 order dependency real (F1).

## Could not verify
- JLC's own placement images and orientation for the 67 parts in ROTATION_CHECK.md. JLC part images were not fetched, so the owner checks them in the preview.
- The owner's private JLC stock of PWM2.
- The meaning of the API field `canPresaleNumber`.
- The typical (not maximum) width of B32923C3105M026, which TDK does not publish.
- The C84 / CM1 body widths used in P4 F1.
- The JLC remark-field length limit.
- JLC's Gerber viewer / DFM result and the final price.

## Outside scope
- **P3:** none new. Slot rounding plus 0.1 mm narrowing re-run gives 0 below limit (F4), which supports P3 C1.
- **P4:** C86 rests on R4–R6 (0.35 mm) at maximum body width, in addition to P4 F1's list.

## E. Final order go / no-go

**1. Must do before clicking order:**
- Decide the THT split and make the order match it (F1). Preferred: untick all 23 THT lines, change the PCBA remark to top 94 and add the 23 refdes to the NOT-placed list, and update HAND_ASSEMBLY. At minimum, C117 must not be fitted by JLC unless DB1 is consigned to JLC.
- Confirm PWM2 private stock ≥ board count (F2).

**2. Do in JLC's web tool during the order:**
- PCB:
  - 6 layers, 163 × 110 mm, 1.6 mm;
  - stackup **JLC06161H-7628D** (listed today);
  - ENIG, no silkscreen;
  - "remove order number";
  - via-in-pad filled / capped;
  - paste the PCB remark (with the F5 wording);
  - accept the DFM query about the missing silkscreen and the slot corners.
- PCBA:
  - standard (not economic), both sides;
  - edge rails / fiducials / tooling holes by JLC;
  - "confirm production file" = yes;
  - tick off all 67 rows of ROTATION_CHECK.md in the preview (top and bottom; first establish the bottom-view convention on one SOIC);
  - pull the 24 offset anchors (J2, C86, …) onto their pads if the preview shows them off.
- Stock on the day: PWM2, CM1 / CM4, C19 / C30, AD1 / AD2 (F3).

**3. After the board arrives:**
- Hand assembly in HAND_ASSEMBLY order: DB1 before C117; C38 before CM1 / CM4 if those are hand-fitted.
- Check the C86 / C117 fit against C84 / CM1 / C64 / C66 / DB1 / R4–R6 (P4 F1).
- The bench items at the end of `kicad_next/review/RESOLUTIONS.md` and the open owner items of the pre-order README.
