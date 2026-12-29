# PFC plug-in board: files for JLCPCB

Written by `python3 tools/pfc/fab.py` from `kicad_pfc/pfc_plugin.kicad_pcb` and `kicad_pfc/BOM.csv`; do not edit by hand. `--check` tells whether they are up to date.

## Upload

| Where | File |
|---|---|
| PCB order | `pfc_plugin_gerbers.zip` (11 Gerbers, 2 drill files) |
| Assembly, BOM | `pfc_plugin_bom.csv` (57 lines) |
| Assembly, placement | `pfc_plugin_cpl.csv` (216 parts: top 89, bottom 127) |

**With the 5 V current sensor** upload `pfc_plugin_bom_5V_sensor.csv` and `pfc_plugin_cpl_5V_sensor.csv` instead, always both, and take the text "Do not place" from the section on the sensor below. The Gerbers are the same.

Then go through `ROTATION_CHECK.md` in the preview. The drawings `pfc_plugin-assembly_top.pdf` and `-assembly_bottom.pdf` show where each part is.

## Choose on the order page

| Setting | Value |
|---|---|
| Layers, size, thickness | 6 layers, 54.2 x 44.5 mm, 1.6 mm |
| Stack-up | **JLC06161H-3313** (0.1 mm under the outer layers; the 7628 type would raise the loop inductance of the GaN cells from about 1.3 to 2 nH) |
| Copper | outer 1 oz, inner 0.5 oz |
| Finish | ENIG |
| Silkscreen | none; remove the order number |
| Vias | epoxy filled and capped (vias in pads) |
| Smallest hole | 0.2 mm |
| Assembly | standard, both sides, rails and fiducials added by JLCPCB (58 parts are less than 2.5 mm from the edge) |
| Confirm production file | yes, for the board and for the placement |

Remark for the PCB:

```text
6-layer board, please use stackup JLC06161H-3313 (1.6 mm, outer 1 oz, inner 0.5 oz): the 0.1 mm prepreg under the outer layers is needed. Layer order GTL = L1 (top), G1, G2, G3, G4, GBL = L6 (bottom). No silkscreen is intended, please add no marking and no order number. Vias in pads are intended: epoxy filled and capped. The solder mask openings of the 6 small FETs (Q11 Q12 Q21 Q22 Q31 Q32, bottom) are smaller than the copper on purpose (solder mask defined pads): please do not enlarge them. The two 4.83 x 1.54 mm slots are plated.
```

Remark for the assembly:

```text
Standard assembly on both sides: top 89, bottom 127 parts. No silkscreen, so no pin 1 marks: orientation from the CPL and the production file, which we confirm. Please add rails and fiducials. Q11 Q12 Q21 Q22 Q31 Q32 (EPC2019) are bare chip-scale GaN dies, 2.77 x 0.95 mm, with 0.23 mm solder bars: 0.1 mm stencil, fine solder powder (type 4 or finer), no pressure on the die, and X-ray of these six and of PS11 PS21 PS22 PS31 PS32. Do not place: C11 C12 C13 D1 D2 J1 J2 J3 J4 J5 L1 R1 R2 R3 R8 R10.
```

## Parts to arrange before ordering

- **UCC33420RAQR, 5 per board** (PS11 PS21 PS22 PS31 PS32): not in JLC's stock. The BOM line has no JLC number. Get them into your JLC parts library first (their global sourcing, or send your own) and choose them on the BOM page.
- **Current sensor U1, 1 per board:** ACS733KLATR-20AB-T (C22383843, 3.3 V, the files without a suffix) or, if that cannot be had, ACS37035KLACTR-020B5 (5 V, the files `_5V_sensor`). See the next section.
- Stock on 2026-12-29, short for two orders of 5 boards: SI8271GB-IS (C5200239): 58 at JLC, 30 needed for 5 boards; ACS733KLATR-20AB-T (C22383843): 4 at JLC, 5 needed for 5 boards.
- JLC parts per board about $87 without the UCC33420, inductor, connectors, assembly and part-loading fees (54 of the lines are extended parts).

## The two current sensors

| Part | ACS733KLATR-20AB-T (3.3 V) | ACS37035KLACTR-020B5 (5 V) |
|---|---|---|
| U1 | ACS733-20AB | ACS37035-020B5 |
| R7 | 0R | not fitted |
| R8 | not fitted | 0R |
| R9 | 0R | 3.48k |
| R10 | not fitted | 6.81k |
| R601 | 12.7k | 30.1k |
| R602 | 10k | 8.06k |
| C16 | 220p | 47p |

- **Never fit R7 and R8 together:** they would connect 5 V to 3.3 V.
- With the 5 V sensor the remark for the assembly must say: "Do not place: C11 C12 C13 D1 D2 J1 J2 J3 J4 J5 L1 R1 R2 R3 R7."
- The scale is the same (66 mV/A, 1.65 V at 0 A). The current limit is 6 A instead of 7 A, because the 5 V sensor answers later (0.45 µs instead of 0.2 µs).

## Fitted by hand

| Part | Type | Side | Note |
|---|---|---|---|
| J1 J2 J3 J4 | PZ254R-11-02P-A40 | top | 4 mm mating pins; main board socket 5.7 mm high, HX PM2.54-1x2P ZC H5.7 |
| J5 | X1321WR-2x12J-C40D18 | top | main board X1321FVS-2x12-C43D48 |
| L1 | AGP2923-333KL | top | Coilcraft; through-hole |

- Solder L1 last. Trim its pins on the bottom side: they stick out 1.7 mm into the 4 mm gap to the plate.
- H1, H2: two **M3 x 10 cheese-head screws made of PEEK**, head 5.5 mm (Essentra 20834456, DigiKey 145-20834456-ND). Board 1.6 mm and gap 4.0 mm leave 4.4 mm of thread for the nut in the plate. No metal screws: live copper starts 0.25 mm from the holes.
- Not fitted: C11 C12 C13 D1 D2 R1 R2 R3 R8 R10. Test pads TP1 to TP12 carry nothing.

## Measured on the board

| Smallest | Board, mm | JLC limit, mm |
|---|---|---|
| Track | 0.12 | 0.09 |
| Copper gap | 0.109 | 0.09 |
| Drill | 0.2 | 0.15 |
| Ring of a via | 0.1 | 0.05 |
| Ring of a pin | 0.159 | 0.15 |
| Copper to board edge | 0.25 | 0.2 |

Checked while writing: layers and outline of the Gerbers, 385 plated holes, 2 plated slots and 2 screw holes against the board, every part of the board once in the BOM, 182 chip parts on their Gerber pads.
Placed at the centre of their pads instead of the footprint origin: Q41 0.45 mm, Q42 0.45 mm.
