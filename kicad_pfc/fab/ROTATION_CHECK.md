# Parts to check in JLC's placement preview

Written by `tools/pfc/fab.py`. Tick every row before paying. Positions are as seen in the preview of that side: the bottom view is from below (left and right swapped against the top view).

**Look first at PS11, PS21, PS22, PS31, PS32, Q11, Q12, Q21, Q22, Q31, Q32, Q41, Q42:** for these packages no correction is known, so the rotation is a guess of 0. A part turned by 180° would destroy the board at the first start.

| Part | Type | Side | Rotation in the CPL | Must be at | Correction from | Seen right on 5.2 | Checked |
|---|---|---|---|---|---|---|---|
| D41 | S1M | Top | 0 | cathode (band): **left** | no correction | yes | [ ] |
| D61 | BAT54ALT1G | Bottom | 90 | pin 1: **bottom right** | table ^SOT-23 |  | [ ] |
| D62 | BAT54ALT1G | Top | 180 | pin 1: **top right** | table ^SOT-23 |  | [ ] |
| D63 | BAT54ALT1G | Bottom | 90 | pin 1: **bottom right** | table ^SOT-23 |  | [ ] |
| DRV11 | SI8271GB-IS | Bottom | 180 | pin 1: **top right** | table ^SOIC- |  | [ ] |
| DRV12 | SI8271GB-IS | Bottom | 0 | pin 1: **bottom left** | table ^SOIC- |  | [ ] |
| DRV21 | SI8271GB-IS | Bottom | 180 | pin 1: **top right** | table ^SOIC- |  | [ ] |
| DRV22 | SI8271GB-IS | Bottom | 0 | pin 1: **bottom left** | table ^SOIC- |  | [ ] |
| DRV31 | SI8271GB-IS | Bottom | 180 | pin 1: **top right** | table ^SOIC- |  | [ ] |
| DRV32 | SI8271GB-IS | Bottom | 0 | pin 1: **bottom left** | table ^SOIC- |  | [ ] |
| DRV41 | UCC21520DWR | Top | 0 | pin 1: **bottom left** | table ^SOIC- | yes | [ ] |
| PS11 | UCC33420RAQR | Top | 270 | pin 1: **top right** | none |  | [ ] |
| PS21 | UCC33420RAQR | Top | 270 | pin 1: **top right** | none |  | [ ] |
| PS22 | UCC33420RAQR | Top | 90 | pin 1: **bottom left** | none |  | [ ] |
| PS31 | UCC33420RAQR | Top | 270 | pin 1: **top right** | none |  | [ ] |
| PS32 | UCC33420RAQR | Top | 90 | pin 1: **bottom left** | none |  | [ ] |
| Q11 | EPC2019 | Bottom | 270 | pin 1: **top right corner** | none |  | [ ] |
| Q12 | EPC2019 | Bottom | 90 | pin 1: **bottom left corner** | none |  | [ ] |
| Q21 | EPC2019 | Bottom | 270 | pin 1: **top right corner** | none |  | [ ] |
| Q22 | EPC2019 | Bottom | 90 | pin 1: **bottom left corner** | none |  | [ ] |
| Q31 | EPC2019 | Bottom | 270 | pin 1: **top right corner** | none |  | [ ] |
| Q32 | EPC2019 | Bottom | 90 | pin 1: **bottom left corner** | none |  | [ ] |
| Q41 | IPL60R065P7AUMA1 | Bottom | 0 | pin 1: **bottom left** | none |  | [ ] |
| Q42 | IPL60R065P7AUMA1 | Bottom | 0 | pin 1: **bottom left** | none |  | [ ] |
| U1 | ACS733KLATR-20AB-T | Bottom | 90 | pin 1: **bottom right** | table ^SOIC- |  | [ ] |
| U51 | TLV9062IDGKR | Bottom | 270 | pin 1: **top left** | table ^VSSOP-8_3.0x3.0mm_P0.65mm | yes | [ ] |
| U52 | TLV9062IDGKR | Bottom | 270 | pin 1: **top left** | table ^VSSOP-8_3.0x3.0mm_P0.65mm | yes | [ ] |
| U61 | TLV3202AIDGKR | Bottom | 270 | pin 1: **top left** | table ^VSSOP-8_3.0x3.0mm_P0.65mm |  | [ ] |
| U62 | TLV3202AIDGKR | Top | 90 | pin 1: **bottom right** | table ^VSSOP-8_3.0x3.0mm_P0.65mm |  | [ ] |
| U63 | TLV3202AIDGKR | Bottom | 270 | pin 1: **top left** | table ^VSSOP-8_3.0x3.0mm_P0.65mm |  | [ ] |
| U64 | SN74LVC1G10DCKR | Bottom | 0 | pin 1: **bottom right** | table ^SOT-363 |  | [ ] |
| U65 | SN74LVC2G00DCUR | Bottom | 0 | pin 1: **bottom right** | table ^VSSOP-8_ |  | [ ] |
| U66 | SN74LVC2G04DCKR | Bottom | 0 | pin 1: **bottom right** | table ^SOT-363 |  | [ ] |
| U67 | TPS73033DBVR | Bottom | 0 | pin 1: **bottom right** | table ^SOT-23, -90 from the 5.2 preview | yes | [ ] |

The other 182 parts are resistors and ceramic capacitors without polarity.
