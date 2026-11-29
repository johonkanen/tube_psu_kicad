# P2: auxiliary supply, measurement chains, J2 card interface, UART, firmware constants

Read `kicad_next/review/preorder/README.md` first: it holds the rules, the given decisions and the findings format.
Output: `kicad_next/review/preorder/findings/P2_aux_measurement_control.md`.

## Scope

**Sheets:**
- `01_aux_supply`
- `03_isolated_measurements`
- `04_mcu_connector`
- `08_current_measurement`
- `09_ac_measurement` (without the PFC drivers, which belong to P1)
- `10_pfc_current_measurement`

Old background checklists: `review/01`, `03`, `04`, `08`, `09`. Their numbers are stale.

**Key fact: the control card is the existing FPGA card that works on 5.1.** Every J2 signal must stay compatible
with it, in pin, direction, voltage and scale. Where a scale changed, the firmware note must say so.

## A. Auxiliary flyback and rails

- **A1.** PWM2 (ICE5AR0680AG) and TR1 (EEL19):
  - the schematic and `simulation/flyback/EEL19_DESIGN.md` (consolidated spec at the top) agree on turns, rails and
    pin numbers;
  - the TR1 footprint pin numbering matches the winding spec.
- **A2.** Every rail: 15V, 5V, +3V3, 15V_ISO_SEC, the heater and UART isolated supplies, −100V BIAS. For each, check:
  - the regulator or source;
  - the load estimate;
  - output capacitor voltage ratings;
  - LDO dissipation (V4, V2, V3).
- **A3.** R68 bleeder (six 73.2k 1206 in parallel): power per resistor at the −100 V bias, against the rating;
  placement away from C102.
- **A4.** Preloads and start-up path (sheet 11 start-up parts that are not bulk capacitors, if any): unchanged from
  5.1 or explained.
- **A5.** `rv sch cmp51 1`: every difference is explained in CHANGES_5_2.md.

## B. Measurement chains and their scales

Recompute each scale from the netlist values (divider ratios, amplifier gains, ADC reference), not from the documents.
Then compare with the documents.

- **B1.** Current chains:
  - R93 / R21 (PFC), R83 (DAB) and R30 (heater), through U4 / U1 (LMH6643) to J2;
  - shunt 5 mΩ;
  - recompute 9.71 / 4.40 / 2.00 A/V;
  - check the full-scale current against the ADC range and the worst-case current from P1's operating point;
  - the heater Kelvin tap at R30 (stage 14a).
- **B2.** VAC (U8) and DC link (U6): divider values, the scale (VAC 0.004, CHANGES 4.9), and the divider resistor
  voltage ratings at 264 V × √2 and DC+ max.
- **B3.** 15V / 5V monitors (U10).
- **B4.** Isolated ADCs:
  - AD1 (heater 6.3 V) and AD2 (420 V) through ISO1 / ISO2;
  - divider values, the 420 V divider resistor voltage ratings, the reference;
  - C69 1 µF at REF3325 against the datasheet range (fetch it).
- **B5.** `kicad_next/J2_PINOUT.md` firmware constants: every scale, offset and limit in it equals your recomputed
  value. List each mismatch.
- **B6.** `rv sch cmp51 N` for N = 3, 8, 9, 10: every difference is explained.

## C. J2 interface

- **C1.** Pin by pin: `rv sch ref J2` against `rv sch51 ref J2`. Every pin carries the same function as on 5.1, or
  the change is in CHANGES_5_2.md and J2_PINOUT.md.
  - Pay special attention to supply pins (the card's power), ground pins and DAB_DIS (J2-18).
- **C2.** Signal levels:
  - every signal into the card stays within 0 … 3.3 V in the worst case (amplifier rails, divider at over-voltage);
  - every output from the card drives a high-impedance or rated input.
- **C3.** Footprint and part:
  - the J2 footprint (2×25, 1.27 mm, drill 0.70 / pad 1.02 mm) matches the XKB X1321FV-2x25-C43D24 drawing (fetch
    it through the JLC API, C2881768);
  - pin-1 location identical to the 5.1 board (`rv bq fp J2`, `rv bq51 fp J2`).

## D. UART and digital isolation

- **D1.** U11 (CA-IS3721HW) and J4 (1×6: GND, TXD in, GND, RXD out, GND, 3V3 in):
  - pin order on the board footprint;
  - supply on both sides;
  - direction of each channel.
- **D2.** The ISO1 / ISO2 / U11 supply decoupling at the pins.
- **D3.** ERC: `reports/next/erc.rpt` shows 0 errors and 15 warnings. Classify every warning as harmless or a
  problem, with the reason.

## E. Things the reviews may have missed

Look across the whole slice:

- unconnected pins that should be tied (enable, reset, unused amplifier halves);
- missing pull-ups or pull-downs on card signals at power-up while the card is not driving (gate-drive enables must
  default off);
- every value that disagrees between sheet note, parts table and board (`parts_table.py board`).
