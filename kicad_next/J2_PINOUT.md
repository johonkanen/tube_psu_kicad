# J2 control-card header (2 × 25, 1.27 mm) – tube_power 5.2 pin use

Generated from the 5.2 schematic netlist (kicad-cli, 2026-11-20; re-checked against the netlist 2026-11-30); the FPGA ball / card pin name is the
5.1 PDF name in `tools/next/sheets/sheet04.py` `J2_PINS`. The user confirmed 2026-11-20 that the
ball-named pins are unused on the control card.

## Firmware constants and bring-up cautions (5.2)

Collected 2026-11-24 from the design review (kicad_next/review/findings, RESOLUTIONS.md) and the owner decisions of
that day. **Zero of each channel:** the four current channels and VAC_MEAS are referred to **+1V65_BIAS ≈ 1.642 V**
(1.6554 V divider − 13.6 mV over R131; ±14 mV tolerance, common to these channels: calibrate the zero at start-up).
**DC_LINK_MEAS, AUX_MEAS and 5V_MEAS are referred to GND (zero = 0 V)**: R17 / R12 / R134 go to GND; do not subtract
the bias there (it would read DC+ about 328 V low; pre-order verification P2 F2). Usable ADC input 0.04–3.26 V.

**The ADC channel map changed against 5.1 (pre-order verification P2 F1).** Update the card's channel map before the
first power-up with the PFC enabled. With the 5.1 firmware on 5.2, the PFC_I1 input (ADB3) reads AUX_MEAS ≈ 2.64 V, a
phantom +9.7 A, and the DHB_I input (ADB6) reads GND = −7.2 A. Also update the card repository's
`power_board_header.csv` (still the 5.1 map).

| Channel (J2, card ADC) | Card ADC 5.1 → 5.2 | Zero | 5.2 scale | 5.1 / earlier value | Range | Source |
|---|---|---|---|---|---|---|
| VAC_MEAS (J2-47, ADB1) | ADB1 (unchanged) | bias | **0.004 V/V** (4.0072 mV/V simulated) | 0.005 V/V | ≈ ±400 V peak (clips at ≈ 400 V peak = 283 Vrms) | R49 / R80 12k (CHANGES 4.3), findings 09 F1 |
| DC_LINK_MEAS (J2-41, ADB4) | ADB4 (unchanged) | **GND** | 0.0050 V/V | unchanged | 0 … ≈ 652 V | FINDINGS 11.1 / 11.2 |
| AUX_MEAS (J2-43, ADB3) | **ADA5 (J2-40) → ADB3 (J2-43)** | **GND** | 0.17603 V/V | 5.1 unbuffered, same ratio | 0 … ≈ 18.5 V | FINDINGS 11.1 |
| 5V_MEAS (J2-49, ADB0) | **new: ADB0** | **GND** | 0.4000 V/V | new | 0 … ≈ 8.15 V | CHANGES 4b |
| PFC_I1 (J2-42, ADA4) | **ADB3 (J2-43) → ADA4 (J2-42)** | bias | **9.71 A/V** (103.0 mV/A) | 12.13 A/V (4 mΩ) | −15.6 / +15.7 A | 5 mΩ shunt R93, CHANGES 6.2 |
| PFC_I2 (J2-44, ADA3) | ADA3 (unchanged) | bias | **9.71 A/V** | 12.13 A/V (4 mΩ) | −15.6 / +15.7 A | 5 mΩ shunt R21, CHANGES 6.2 |
| DHB_I (J2-38, ADA6) | **ADB6 (J2-37) → ADA6 (J2-38)** | bias | **4.40 A/V** (227.1 mV/A) | 5.50 A/V (4 mΩ) | −7.1 / +7.1 A | 5 mΩ shunt R83, CHANGES 6.2 |
| HEATER_I (J2-45, ADB2) | ADB2 (unchanged) | bias | **2.00 A/V** (499.2 mV/A) | 2.50 A/V (4 mΩ) | −3.2 / +3.2 A | 5 mΩ shunt R30, CHANGES 6.2 |
| AD1 heater 6.3 V (SPI via ISO1, HT_SDATA) | unchanged | GND | 0.4533 V/V (6.3 V → 2.856 V), 12 bit, ref = VA 3.3 V (MIC5205) | same as 5.1 | 0 … 7.28 V | R54 / R55 / R121 / R122 (pre-order P2 F3) |
| AD2 420 V (SPI via ISO2, CUK_SDATA) | unchanged | GND | 0.0050 V/V (420 V → 2.100 V), 12 bit, ref = VA 3.3 V | same as 5.1 | 0 … 660 V | R23 / R34 / R39 / R38, R118–R120 / R113 (pre-order P2 F3); R13 100 Ω since stage 20b |

- **AD1 / AD2 at 1 MSPS (stage 20b, owner 2026-12-15):** both isolated ADCs are driven by a TLV316 through 100 Ω / 1 nF (τ 100 ns: R18 / C7, R13 / C5 – R13 was 1 kΩ), so they settle at 1 MSPS for oversampling. Signal bandwidth: AD1 wide (no filter on the R54 / R55 divider), AD2 **8.9 kHz** (C27, the anti-alias filter; the R13 / C5 pole moved 159 kHz → 1.59 MHz). At 20 MHz SCLK the SDATA bit returns through the isolator (ISO1 / ISO2 CA-IS3761, there and back) plus the ADC data delay, longer than half an SCLK period: capture SDATA late in the FPGA (measure the delay), or run SCLK at ≈ 10 MHz (then ≈ 600 kSPS).
- **Current channels:** LMH6643 offset up to 7 mV over temperature = 1.4 A input-referred on every current channel
  (5 mΩ): zero-current calibration at start-up is required (ranges after an uncalibrated worst-case offset ±14.1 /
  ±5.6 / ±1.8 A). The ESL compensation caps were sized for 4 mΩ and over-compensate by about 25 % with 5 mΩ: tune on
  the bench (slow over/undershoot = C too large). **HEATER_I** is a Kelvin tap at the shunt R30 pad 1, as on 5.1, since
  stage 14a (the early-5.2 tap at the Q10 source via read 12.5 mm of power track); its 0.16–0.18 % gain error is a calibration
  item. Check the PFC range against the low-line DCM peak and the heater range against the LLC primary peak.
- **DAB (Q7 / Q8 / Q19 / Q21 = IPA60R280CFD7 since 2026-11-24):** dead time **200 ns total, not above 200 ns** (was
  150 ns with the STF7N60M2); the UCC21520 DT of 100 ns is a hardware minimum, not added. TR3 Lm starts at ≈ 120 µH
  (tape spacer), tuned on the bench for soft switching at light load. **Re-measure the zero-power phase offset and the
  loop gain** (the larger Co(tr) and lower Lm change both). Light load: keep V(420V) / V(DC+) ≈ 21 / 20 (NEXT_REVISION
  2.7).
- **DAB_DIS = J2-18 → card J1-17 = Ti60 ball R3** (card net J1_P17, direct HVIO; weak pull-up 25–67 kΩ during
  configuration against R129 10k pull-down on the board). The "F16" in the pin table below and the "D15" of older notes
  are the 5.1 PDF names, not the card ball (findings 04 F3). High = all four DAB gates off.
- **Heater LLC:** resonant capacitors **13.2 nF C0G** (4 × 3.3 nF, no bias / temperature drift; 5.1 had about 12.5 nF of
  biased X7R). **Synchronous-rectifier conduction window: start at ≤ 2.2 µs and lengthen** while watching the secondary
  current, to just before it reverses. The 5.1 value 2.65 µs is right only if the operating leakage of TR2 is
  ≈ 59 µH (half period 2.69–2.77 µs); with 42 µH the half period is 2.34 µs and 2.65 µs would leave the SR on after the
  current reverses (drain overshoot on Q1 / Q2). Measure TR2 leakage both ways first (simulation/llc/TR2_OPENMAGNETICS.md).
  The minimum frequency may have to go down to **≈ 130 kHz** (FHA: ≈ 137–159 kHz needed at 380–400 V with the higher
  leakage; the ZVS boundary is at 73–90 kHz); keep the 270 kHz start (findings 06 F2).
  **Q10 / Q11 are IPD60R280P7S with a standard body diode** (Qrr 1.1 µC, trr 158 ns; 5.1 had IPA60R280CFD7 here,
  0.29 µC / 77 ns): hard commutation of the body diode must never happen (pre-order verification P1 F1).
  (1) **Capacitive-mode guard** (simulation/dab/DAB_SIMULATION.md §4): start high (270 kHz), raise the frequency on
  HEATER_I over-current (cold heaters are 1/5–1/10 of the hot resistance), and treat a half-bridge current that does
  not lag the switching edge (wrong HEATER_I sign at the edge) as a fault: raise f or stop.
  (2) **Dead time for ZVS** ≥ 2 · Co(tr) · 400 V / I_m with Co(tr) 280 pF: **≈ 210 ns at 150 kHz, ≈ 390 ns at the
  270 kHz start** (about 12 % more than the 5.1 parts needed; I_m from the TR2 Lm of findings 06 A9, so re-check once
  TR2 is measured). Check the switch node at the 270 kHz start.
- **5V_MEAS** time constant 0.6 ms (6 kΩ × 100 nF); **AUX** divider filter C61 = 100 nF (findings 09 F4).
- **J4 (UART, isolated by U11; plain 1×6 2.54 mm header, owner 2026-11-30):** 1 GND, 2 TXD in, 3 GND, 4 RXD out,
  5 GND, 6 3V3 in. This order is the reference for the amplifier's W18 serial link and must not change. Pin 6 must be
  the far end's I/O supply (VDDB 2.375–5.5 V, ≈ 6 mA max at 12 Mbit/s, ≈ 7 mA with the cable, CA-IS372x Version 1.08;
  ask the far end for ≥ 10 mA) and must always be connected (findings 04 F6).

## Free pins (12) – not connected on the 5.2 board

| J2 pin | Card pin / ball | Note |
|---|---|---|
| 20 | G15 | spare FPGA I/O |
| 21 | K16 | spare FPGA I/O |
| 22 | J16 | net name EPWM1A since 5.1 (a PWM-capable pin on the card); unconnected on the 5.1 board too |
| 23 | L16 | spare FPGA I/O |
| 25 | N14 | spare FPGA I/O |
| 27 | N15 | spare FPGA I/O |
| 28 | N16 | spare FPGA I/O |
| 29 | P15 | spare FPGA I/O |
| 30 | P16 | spare FPGA I/O |
| 31 | T15 | spare FPGA I/O |
| 32 | R16 | spare FPGA I/O |
| 34 | T14 | spare FPGA I/O |

## Spare ADC inputs tied to GND on the board (6)

Free analog channels of the card; the 5.2 board grounds them (NR 4b). Usable later by cutting the GND
connection at the pin and routing a signal there.

| J2 pin | Card ADC input |
|---|---|
| 37 | ADB6 |
| 39 | ADB5 |
| 40 | ADA5 |
| 46 | ADA2 |
| 48 | ADA1 |
| 50 | ADA0 |

## All pins

| J2 pin | Card pin / ball | 5.2 net | Board connections |
|---|---|---|---|
| 1 | DGND | GND | power / ground |
| 2 | 5V | 5V | power / ground |
| 3 | A12 | EPWM6A | DRV3.2, R77.2 |
| 4 | A11 | PRI_DHB_HI | DRV5.1, R73.2 |
| 5 | A13 | EPWM5A | DRV3.1, R78.2 |
| 6 | B12 | B12 | DRV5.2, R74.2 |
| 7 | A14 | $HT_CS | ISO1.5 |
| 8 | B13 | $CUK_CS | ISO2.5 |
| 9 | A15 | SYNCH_2 | ISO1.4 |
| 10 | B14 | EPWM2A | ISO2.2 |
| 11 | C15 | HT_SDATA | ISO1.7 |
| 12 | B16 | EPWM2B | ISO2.3 |
| 13 | D16 | SYNCH_1 | ISO1.3 |
| 14 | C16 | CUK_CLK | ISO2.6 |
| 15 | F15 | HT_CLK | ISO1.6 |
| 16 | D15 | CUK_SDATA | ISO2.7 |
| 17 | G16 | GPIO_BYPASS_RLY | R32.1, R44.2 |
| 18 | F16 (5.1 PDF name; card: J1-17 → ball R3) | DAB_DIS | C120.1, DRV5.5, ISO2.4, R129.1 |
| 19 | J15 | PFC_PWM1 | DRV1.6, R71.2 |
| 20 | G15 | G15 | **free** |
| 21 | K16 | K16 | **free** |
| 22 | J16 | EPWM1A | **free** |
| 23 | L16 | L16 | **free** |
| 24 | K15 | RX | U11.5 |
| 25 | N14 | N14 | **free** |
| 26 | L15 | TX | U11.4 |
| 27 | N15 | N15 | **free** |
| 28 | N16 | N16 | **free** |
| 29 | P15 | P15 | **free** |
| 30 | P16 | P16 | **free** |
| 31 | T15 | T15 | **free** |
| 32 | R16 | R16 | **free** |
| 33 | T13 | PFC_PWM2 | DRV2.6, R69.2 |
| 34 | T14 | T14 | **free** |
| 35 | DGND | GND | power / ground |
| 36 | DGND | GND | power / ground |
| 37 | ADB6 | GND | power / ground |
| 38 | ADA6 | DHB_I_MEAS | C26.2, R42.2 |
| 39 | ADB5 | GND | power / ground |
| 40 | ADA5 | GND | power / ground |
| 41 | ADB4 | DC_LINK_MEAS | R2.1 |
| 42 | ADA4 | PFC_I1_MEAS | C88.1, R96.1 |
| 43 | ADB3 | AUX_MEAS | R132.2 |
| 44 | ADA3 | PFC_I2_MEAS | C77.1, R61.1 |
| 45 | ADB2 | HEATER_I_MEAS | C10.2, R35.2 |
| 46 | ADA2 | GND | power / ground |
| 47 | ADB1 | VAC_MEAS | R65.1 |
| 48 | ADA1 | GND | power / ground |
| 49 | ADB0 | 5V_MEAS | R135.2 |
| 50 | ADA0 | GND | power / ground |
