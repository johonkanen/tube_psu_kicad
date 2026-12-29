# Resistance, capacitance and inductance of the FC PFC

PFC board `kicad_pfc/` on main board 5.3 (`kicad_5_3/`), state of 2026-12-29. Values come from the two board files; the design reasons are in [PFC_FC_PLAN.md](PFC_FC_PLAN.md).
**[M]** = main board, **[P]** = plug-in PFC board. Entries marked *estimate* or *assumed* are neither measured nor from a data sheet.

## 1. Values for a simulation or for the control code

| Quantity | Value | Where it comes from |
|---|---|---|
| Boost inductor L1 | **33 µH** ± 10 %, 2.3 mΩ | data sheet; −20 % at 9.2 A, −30 % at 10.3 A |
| Flying capacitors CF1, CF2 | **0.66 µF** each, nominal; calculate with 0.33 µF as well | 50 % loss at DC bias is *assumed*, the curve has not been checked |
| Bus capacitance | **333 µF** (4 × 82 µF + 5.2 µF ceramic, nominal) | section 2 |
| Series resistance of the current path | 0.17 Ω | *assumed* in `fc_pfc.c`: warm FETs, inductor, copper |
| One fast FET, EPC2019 | 22 mΩ typical, 42 mΩ maximum; × 1.6 when warm (*assumed*) | data sheet; three in series |
| One slow FET, IPL60R065P7 | 65 mΩ maximum; 85 mΩ in the model (*assumed*, warm) | data sheet; one in the path |
| Common-mode choke, each | 5.5 mH minimum; differential 19 µH + 0.2 Ω | data sheet; fit to the bench sweep of the 5.1 board |
| Series resistance of the X capacitors | 0.1 Ω | *assumed* |
| Mains impedance | 50 µH + 5 Ω, in parallel with 50 Ω, per line | standard artificial network, not your mains. The model uses only 50 µH and 50 Ω |
| Stray capacitance, primary GND to earth | 0.5 nF | *assumed*; **measure it, it should be below 2 nF** |

## 2. Power circuit

### Mains filter and inrush [M]

| Part | Value | Between |
|---|---|---|
| R27 | 100 Ω, 10 W | mains input and filter, bridged by relay RL1 after charging. Belongs to the 100 kΩ below, never 47 Ω |
| R4, R5, R6 | 3 × 110 kΩ in series = 330 kΩ | the two mains inputs (discharges the X capacitors) |
| C86 | 1 µF, X2 | line to line, before CM1 |
| CM1 | 5.5 mH, 28 mΩ | first choke, SCF20-05-550 |
| C38 | 680 nF | line to line, between the chokes |
| CM4 | 5.5 mH, 28 mΩ | second choke, SCF20-05-550 |
| C117 | 1 µF, X2 | AC1 to AC2, after CM4 |
| C64, C66 | 47 nF each | AC2 to GND, AC1 to GND |
| C84, C85 | 2.2 nF each | each line to earth, before CM1 |
| C65, C81 | 2.2 nF each | each line to earth, between the chokes |
| C82 | 2.2 nF | primary GND to earth. **Do not enlarge** (plan, section 9) |

### Switching stage [P]

| Part | Value | Between |
|---|---|---|
| L1 | 33 µH, AGP2923-333KL | current sensor (AC1) to switch node. 22 µH (-223KL) has the same footprint, for 500 kHz |
| CF1 = C5, C6, C7 | 3 × 220 nF 450 V = 0.66 µF | outer flying capacitor, 267 V |
| CF2 = C8, C9, C10 | 3 × 220 nF 250 V = 0.66 µF | inner flying capacitor, 133 V |
| R116, R126, R216, R226 | 100 kΩ 0.75 W each | across the outer and middle fast FETs |
| R316, R326 | 100 kΩ 0.75 W each | in series across CF2 (C2P to C2N), not connected to SW |
| R1–R3 and C11–C13 | 10 Ω + 20 pF | snubbers, **not fitted** |

### Bus DC+ to GND

| Part | Value |
|---|---|
| C28, C29, C37, C56 [M] | 4 × 82 µF 450 V = 328 µF |
| C73 [M] | 2.2 µF 450 V |
| C15 [M] | 100 nF |
| C4 [P] | 2.2 µF 450 V |
| C1, C2, C3 [P] | 3 × 220 nF 450 V = 0.66 µF, at the fast leg |

## 3. Gate drives [P]

| Part | Value | Purpose |
|---|---|---|
| R111, R121, R211, R221, R311, R321 | 10 Ω | fast FETs, turn-on |
| R112, R122, R212, R222, R312, R322 | 2.2 Ω | fast FETs, turn-off |
| R113, R123, R213, R223, R313, R323 | 10 kΩ | fast FETs, gate to source |
| R114, R124, R214, R224, R314, R324 | 4.7 kΩ | PWM inputs to GND |
| R115, R125, R215, R225, R315, R325 | 47 Ω | PWM input filter, series |
| C111, C121, C211, C221, C311, C321 | 47 pF | PWM input filter, to GND |
| R45, R46 | 22 Ω | slow FETs, gate |
| R47 | 100 kΩ | Q41, gate to source |
| R48 | 10 kΩ | Q42, gate to source |
| R42, R43 | 10 kΩ | slow-leg inputs to GND |
| R41, C41 | 22 Ω, 22 µF | bootstrap supply of Q41 |
| R44, C45 | 49.9 kΩ, 2.2 nF | dead time in the slow-leg driver, about 500 ns |

Main board [M]: R69, R71 10 kΩ on the slow-leg inputs, R164 4.7 kΩ on PFC_OK, R168 1 kΩ on BOARD_ID, all to GND.

## 4. Measurements

| Signal | Parts | Scale | Filter |
|---|---|---|---|
| Line current [P] | ACS733-20AB, R7 0 Ω (supply 3.3 V), R9 0 Ω, R6 470 Ω, C16 220 pF; R8 and R10 not fitted | 66 mV/A, 1.65 V at 0 A | sensor 1 MHz; RC 1.5 MHz |
| VCF1 [P] | R501–R506 6 × 330 kΩ, R507 R508 6.65 kΩ, C501 C502 120 pF, R509 1 kΩ, C503 3.3 nF | 6.72 mV/V | 199 kHz, then 48 kHz |
| VCF2 [P] | R511–R516 6 × 330 kΩ, R517 R518 6.65 kΩ, C511 C512 120 pF, R519 1 kΩ, C513 3.3 nF | 6.72 mV/V | 199 kHz, then 48 kHz |
| Bus, for the trips [P] | R521–R523 3 × 330 kΩ, R524 6.65 kΩ, R525 45.3 Ω, C521 120 pF | 6.72 mV/V | about 200 kHz |
| Bus, DC_LINK_MEAS [M] | R10 R15 R16 and R109 R111 R112 3 × 1 MΩ each, R17 R82 15 kΩ, C130 C131 1 nF, R2 100 Ω | 5.0 mV/V | 10.6 kHz |
| Mains, VAC_MEAS [M] | R47 R48 R79 and R50 R51 R52 3 × 1 MΩ each, R49 R80 12 kΩ, C126 C127 1 nF, R65 100 Ω | 4.0 mV/V, 1.65 V at 0 V | 13.3 kHz |

R165, R166 and R167 (1 MΩ, [M]) hold the three signals from the PFC board at GND when that board is missing.

**With the 5 V current sensor** ACS37035KLACTR-020B5 instead of the ACS733 (assembly files `_5V_sensor` in `kicad_pfc/fab/`):

| Part | ACS733 (3.3 V) | ACS37035-020B5 (5 V) | Purpose |
|---|---|---|---|
| R7 | 0 Ω | **not fitted** | sensor supply from 3.3 V |
| R8 | not fitted | 0 Ω | sensor supply from 5 V |
| R9 | 0 Ω | 3.48 kΩ | output divider, series |
| R10 | not fitted | 6.81 kΩ | output divider, to GND |
| C16 | 220 pF | 47 pF | filter at the ADC line |
| R601 | 12.7 kΩ | 30.1 kΩ | current limits |
| R602 | 10 kΩ | 8.06 kΩ | current limits |
| Result | 66 mV/A, 1.65 V, ± 7.06 A | 66.2 mV/A, 1.655 V, −6.1 / +5.8 A | |

Never fit R7 and R8 together: they would connect 5 V to 3.3 V.

## 5. Trip levels [P]

| Limit | Parts | Level |
|---|---|---|
| Line current | R601 12.7 kΩ, R602 10 kΩ, R603 12.7 kΩ | ± 7.06 A (− 6.1 / + 5.8 A with the 5 V sensor) |
| Sensor fault output | R4 82 kΩ, R5 10 kΩ | 10.8 A |
| Cell voltage | R604 20 kΩ, R605 10 kΩ, R610–R617 10 kΩ | 163.8 V |
| Bus voltage | R606 1.18 kΩ, R607 10 kΩ | 439 V |

"R4" exists on both boards: 82 kΩ on [P], 110 kΩ on [M].

## 6. Parasitic values

| Quantity | Value | Source |
|---|---|---|
| Commutation loop, cells 1 / 2 / 3 | 1.3 / 1.2 / 1.45 nH | calculated from the copper; FET package and capacitors not included |
| Output capacitance of EPC2019 at 100 V | 135 pF, charge 20 nC | data sheet, typical |
| Copper of each switching node to the GND plane | 7–10 pF | calculated |
| Isolated supply UCC33420, across the barrier | below 3 pF | data sheet |

## 7. What follows from the values

| Quantity | Result | Calculation |
|---|---|---|
| Largest inductor ripple, 300 kHz | 1.1 A peak to peak | (400 V / 3) / (4 × 33 µH × 900 kHz) |
| Flying-capacitor ripple at the crest, 540 W, 207 V, 300 kHz | 5 V with 0.66 µF, 10 V with 0.33 µF, peak to peak | 3.7 A × 0.27 / (300 kHz × C) |
| Bus ripple at 100 Hz | 8.4 V at 350 W, 13 V at 540 W, peak to peak | P / (2π × 50 Hz × 333 µF × 400 V) |
| Resonance of L1 with C117 and C66 alone | 27 kHz | 33 µH, 1.05 µF |
| Resonance of the two chokes with C82 and strays | 29 kHz | 11 mH, 2.7 nF |
| Time constant of the bus charging through R27 | 33 ms; 0.30 s to 95 % on the mains | 100 Ω × 333 µF; simulated |
| Highest inrush current, 253 V | 3.6 A | 358 V / 100 Ω |
| Discharge of the X capacitors | 0.89 s to 37 % | 330 kΩ × 2.70 µF |

The two resonances lie close together and above the current loop (6 kHz in the simulation).

## 8. To check

1. **Flying capacitors at DC bias:** the real capacitance at 267 V and 133 V. TDK's curve could not be downloaded; measure one part or read the curve. The design is simulated with 0.33 and 0.66 µF.
2. **Ceramic bus capacitors:** they lose capacitance at 400 V as well; this matters for the fast leg, not for the 328 µF.
3. **Series resistance of the 82 µF capacitors:** not known here, so it is missing in the tables.
4. **Primary GND to earth:** measure the stray capacitance on the built board.
