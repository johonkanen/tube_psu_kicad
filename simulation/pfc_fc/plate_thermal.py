#!/usr/bin/env python3
"""Primary heatsink plate with the plug-in PFC board: temperatures by plate size, frequency and power.
Estimate: natural convection on a vertical plate + radiation (emissivity 0.85, half view factor), 2 mm aluminium, fin efficiency."""
import math, sys
sys.dont_write_bytecode = True
from fet_frequency_study import losses

PADS = {"0.20 mm, 8 W/mK": (0.20, 8.0), "0.25 mm, 5 W/mK": (0.25, 5.0), "0.15 mm, 1.3 W/mK (ordinary silicone)": (0.15, 1.3)}
R_JC, DIE = 2.7, 2.766 * 0.95     # K/W datasheet junction to case; mm2: the bar presses on the back of the die, the way through the board is not counted
R_FET = {k: R_JC + 1e3 * t / (lam * DIE) for k, (t, lam) in PADS.items()}
PAD = "0.25 mm, 5 W/mK"
PDAB_400 = 2.4                  # Q7 + Q19 at 400 W (review finding 12 F6), DAB = 400 of the 540 W, scaled with power squared
PSLOW_540 = 0.5

def ua(H, h_forced=None, fin_area=0.0, L=0.12, t=2e-3, k=150.0, dT=45.0, Ta=325.0):
    hc = h_forced or 1.42 * (dT / H) ** 0.25
    Ts = Ta + dT; hr = 0.85 * 0.5 * 5.67e-8 * (Ts**2 + Ta**2) * (Ts + Ta); h = hc + hr
    m = math.sqrt(2 * h / (k * t)); Le = 2 * L / 3
    return h * 2 * H * L * math.tanh(m * Le) / (m * Le) + (hc * 0.8) * fin_area     # fins: 80 % effective, no radiation

# The plate that fits on the 5.3 board is in plate_2d.py; 12 mm fins and 120 mm do not fit.
FINS = 8 * 2 * 0.042 * 0.012    # 8 fins 42 x 12 mm (12 mm: the bulk capacitors start 14 mm from the plate; 42 mm: above C73)
COVER = 0.75 * 0.050 / 0.120 / 2      # the PFC board stands 4 mm in front of 50 of the 120 mm on one face: 75 % of the cooling of that part is lost
SINKS = [("flat 120 x 30 mm (5.2 assumption)", ua(0.030) * (1 - COVER)), ("flat 120 x 45 mm", ua(0.045) * (1 - COVER)),
         ("120 x 45 mm + 8 fins 12 mm", ua(0.045, fin_area=FINS) - ua(0.045) * COVER), ("same, about 1.5 m/s air", ua(0.045, 22.0, FINS) - ua(0.045, 22.0) * COVER)]

def tot(x): return x if isinstance(x, (int, float)) else (x["total"] if isinstance(x, dict) else (sum(x)))

if __name__ == "__main__":
    ops = [(f, L, p) for f, L in ((300e3, 33e-6), (500e3, 20e-6)) for p in (200.0, 350.0, 540.0)]
    print(f"{'':36s}{'K/W':>6s}" + "".join(f"{f/1e3:.0f}k/{p:.0f}W".rjust(11) for f, _, p in ops))
    heat, fet = [], []
    for f, L, p in ops:
        pf = tot(losses("EPC2019", f, L, p, 230.0)); fet.append(pf / 6)
        heat.append(pf + PSLOW_540 * (p / 540) ** 2 + PDAB_400 * (p / 540) ** 2)
    print(f"{'heat into the plate [W]':42s}" + "".join(f"{x:11.1f}" for x in heat))
    for n, g in SINKS:
        print(f"{n:36s}{1/g:6.1f}" + "".join(f"{q/g:6.0f}/{70+q/g+pf*R_FET[PAD]:4.0f}" for q, pf in zip(heat, fet)))
    print("each cell: plate rise [K] / GaN junction [deg C] at 70 deg C ambient")
    print(f"pad in the table: {PAD}. Junction above the plate at 540 W, 300 / 500 kHz:")
    for k, r in R_FET.items():
        print(f"  {k:40s} {r:5.1f} K/W  {fet[2] * r:4.0f} / {fet[5] * r:4.0f} K")
