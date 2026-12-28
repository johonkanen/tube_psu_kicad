#!/usr/bin/env python3
"""4-level flying-capacitor totem-pole PFC: fast-leg FET choice and switching frequency.

Quasi-static loss sum over one line half-cycle for the 5.2 operating point (540 W, 230 V, 400 V).
FET data: EPC datasheets read 2026-12-27 (typ, 25 C; Rds(on) x 1.6 for a warm junction).
Estimate for comparing options, not a thermal sign-off. Inductor, slow leg and driver-supply losses are not included.
"""
import numpy as np

VBUS, CELLS = 400.0, 3
VC = VBUS / CELLS                       # cell voltage, 133 V
RDS_HOT = 1.6
RG_ON, RG_OFF, VPL, VDRV = 10.5, 2.7, 2.2, 5.0   # EPC91107 gate resistors (10R / 2R2) + about 0.5R internal
TDEAD, VSD = 80e-9, 2.0                 # dead time at the FETs: starts at 80 ns because the Si8271 delays spread 20-60 ns
# name: Rds typ [ohm], Qg [C], Qgs2~Qgs-Qgth [C], Qgd [C], Qoss(100 V) [C], Coss(100 V) [F]
FETS = {
    "EPC2304":  (3.5e-3, 21e-9, 2.3e-9, 2.0e-9, 120e-9, 704e-12),
    "EPC2215":  (6e-3, 13.6e-9, 0.9e-9, 2.1e-9, 69e-9, 390e-12),
    "EPC2307":  (7.2e-3, 10.1e-9, 1.0e-9, 1.2e-9, 58e-9, 343e-12),
    "EPC2207":  (15e-3, 4.5e-9, 0.5e-9, 0.7e-9, 23e-9, 130e-12),
    "EPC2019":  (22e-3, 2.4e-9, 0.2e-9, 0.6e-9, 20e-9, 135e-12),
    "EPC2054":  (32e-3, 2.9e-9, 0.2e-9, 0.3e-9, 15e-9, 89e-12),
    "EPC2012C": (70e-3, 1.0e-9, 0.1e-9, 0.2e-9, 10e-9, 64e-12),
}

def ripple_pp(vin, f, L):
    """Inductor ripple of an N-cell interleaved leg (ripple frequency N*f)."""
    d = np.mod(CELLS * (1 - vin / VBUS), 1.0)
    return VC * d * (1 - d) / (CELLS * f * L)

def losses(fet, f, L, p=540.0, vac=230.0):
    r, qg, qgs2, qgd, q100, c100 = FETS[fet]
    th = (np.arange(2000) + 0.5) / 2000 * np.pi
    vin, i = np.sqrt(2) * vac * np.sin(th), np.sqrt(2) * p / vac * np.sin(th)
    di = ripple_pp(vin, f, L)
    qoss = q100 + c100 * (VC - 100)
    ival, ipk = i - di / 2, i + di / 2
    cond = CELLS * r * RDS_HOT * np.mean(i**2 + di**2 / 12)
    # each cell: hard turn-on at the valley current; free when the valley current is negative enough to move 2*Qoss
    # within the dead time, partial in between (linear)
    need = 2 * qoss / TDEAD
    hard = np.clip(1 + np.minimum(ival, 0) / need, 0, 1)
    ig_on, ig_off = (VDRV - VPL) / RG_ON, VPL / RG_OFF
    t_on, t_off = (qgs2 + qgd) / ig_on, (qgs2 + qgd) / ig_off
    coss = CELLS * f * VC * qoss * np.mean(hard)
    ovl = CELLS * f * 0.5 * VC * np.mean(np.maximum(ival, 0) * t_on + ipk * t_off)
    dead = CELLS * f * 2 * TDEAD * VSD * np.mean(np.abs(i))
    gate = 2 * CELLS * f * qg * VDRV
    return dict(cond=cond, coss=coss, ovl=ovl, dead=dead, gate=gate, total=cond + coss + ovl + dead + gate,
                ripple=di.max())

def cfly_ripple(f, c, p=540.0, vac=230.0):
    return np.sqrt(2) * p / vac / (CELLS * f * c)

if __name__ == "__main__":
    print("Fast leg losses [W], 540 W / 230 V / 400 V, L chosen for 1.7 A pp ripple")
    print(f"{'FET':9s}{'fsw kHz':>8s}{'L uH':>7s}{'cond':>7s}{'Qoss':>7s}{'overlap':>8s}{'dead':>6s}{'gate':>6s}{'total':>7s}{'per FET':>8s}")
    for f in (140e3, 300e3, 500e3):
        L = VBUS / (4 * CELLS**2 * f * 1.7)
        for n in FETS:
            x = losses(n, f, L)
            print(f"{n:9s}{f/1e3:8.0f}{L*1e6:7.1f}{x['cond']:7.2f}{x['coss']:7.2f}{x['ovl']:8.2f}{x['dead']:6.2f}{x['gate']:6.2f}{x['total']:7.2f}{x['total']/6:8.2f}")
        print()
    print("EPC2019: load sweep, total fast-leg loss [W]")
    for p in (130, 200, 540):
        print(f"  {p:4d} W: " + ", ".join(
            f"{f/1e3:.0f} kHz {losses('EPC2019', f, VBUS/(4*CELLS**2*f*1.7), p)['total']:.2f}" for f in (140e3, 300e3, 500e3)))
    print("Low line 207 V, 540 W, EPC2019, 300 kHz, 22 uH:", {k: round(float(v), 2) for k, v in losses("EPC2019", 300e3, 22e-6, 540, 207).items()})
    print("Flying-capacitor ripple pp at the current peak [V], 1 uF effective:",
          ", ".join(f"{f/1e3:.0f} kHz {cfly_ripple(f, 1e-6):.1f}" for f in (140e3, 300e3, 500e3)))
