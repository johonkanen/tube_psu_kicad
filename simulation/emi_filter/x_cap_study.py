"""PFC input filter: X-capacitor study for tube_power 5.2 (stages 18d / 18e: C86 / C117 1 uF, C38 680 nF).

Ladder (5.2 netlist, sheet 05): mains (LISN) - R27 / RL1 (relay closed) - C86 - CM1 - C38 - CM4 - C117 - boost chokes.
The differential inductance of CM1 / CM4 and the parasitic R / ESR come from the 5.1 bench sweep and its fitted model in
simulation/hVHDL_ode/misc (L 19 uH + 0.2 ohm per choke, ESR 0.1 ohm per X cap; checked by fit_check.py: within
+-3 dB of the measurement from 1 kHz to 200 kHz except +7.8 dB at the 3.3 kHz resonance peak and -3.8 dB
at 200 kHz; 1.6 dB at 140 kHz). ESL is not visible in that sweep (floor above ~300 kHz): assumed.

The PFC is a current source at the C117 node (the boost choke impedance is far above the filter impedance at fsw).
Metric: current into the differential LISN (2 x [50 ohm || (50 uH + 5 ohm)]) per ampere of ripple current at C117,
at the switching frequency and its harmonics.

    python3 simulation/emi_filter/x_cap_study.py
"""
import numpy as np

L_DM, R_DM = 19e-6, 0.2           # per CM choke, differential (fit to the 5.1 sweep)
ESR = 0.1                         # per X cap (fit)
ESL = 20e-9                       # per X cap incl. leads / tracks, assumed (P22.5 film)
FSW = 140e3                       # PFC switching frequency
V_PK_MAX, V_ES1, T_LIMIT = 373.0, 60.0, 2.0     # 264 Vrms peak -> 60 V within 2 s (IEC 62368-1 5.5.2.2)
R_VAC_DIV = 6e6                   # VAC divider in parallel with the discharge string (CHANGES 6.10)


def z_cap(s, c, esl=ESL, esr=ESR):
    return 1 / (s * c) + s * esl + esr


def z_lisn(s):
    one = 1 / (1 / 50 + 1 / (s * 50e-6 + 5))
    return 2 * one


def i_ratio(f, c86, c38, c117, esl=ESL):
    """I(LISN) / I(source at C117)."""
    s = 2j * np.pi * f
    zl = s * L_DM + R_DM
    # from the mains side inward
    z_a = 1 / (1 / z_lisn(s) + 1 / z_cap(s, c86, esl))           # node C86
    z_b = 1 / (1 / (zl + z_a) + 1 / z_cap(s, c38, esl))          # node C38
    z_c = 1 / (1 / (zl + z_b) + 1 / z_cap(s, c117, esl))         # node C117
    v_c = z_c                                                    # 1 A injected
    i_cm4 = v_c / (zl + z_b)
    v_b = i_cm4 * z_b
    i_cm1 = v_b / (zl + z_a)
    v_a = i_cm1 * z_a
    return v_a / z_lisn(s), z_c


def r_discharge_max(c_total):
    """Largest discharge string (in parallel with the VAC divider) for 60 V within 2 s at 264 Vrms, +10 % C."""
    tau = T_LIMIT / np.log(V_PK_MAX / V_ES1)
    r_par = tau / (1.1 * c_total)
    return 1 / (1 / r_par - 1 / R_VAC_DIV)


CASES = [
    ("5.1 as built 680n / 680n / 680n", 680e-9, 680e-9, 680e-9),
    ("5.2 list before 18d 680/470/680", 680e-9, 470e-9, 680e-9),
    ("same total, equal 610n x 3", 610e-9, 610e-9, 610e-9),
    ("same total, C117 big 470/470/890", 470e-9, 470e-9, 890e-9),
    ("1u / 470n / 1u", 1.0e-6, 470e-9, 1.0e-6),
    ("1u / 680n / 1u", 1.0e-6, 680e-9, 1.0e-6),
    ("1u / 1u / 1u", 1.0e-6, 1.0e-6, 1.0e-6),
    ("1.5u / 470n / 1.5u", 1.5e-6, 470e-9, 1.5e-6),
    ("2.2u / 470n / 2.2u", 2.2e-6, 470e-9, 2.2e-6),
]

if __name__ == "__main__":
    harm = [1, 2, 3, 5, 7, 10]
    ref = None
    print(f"I(LISN)/I(ripple at C117) in dB; ESL {ESL*1e9:.0f} nH, ESR {ESR} ohm, L_DM {L_DM*1e6:.0f} uH")
    print(f"{'case':36s} {'C tot':>6s} " + " ".join(f"{h*FSW/1e3:>7.0f}k" for h in harm)
          + "   d@140k  R_dis max  P_dis@264V  Iq@230V")
    for name, a, b, c in CASES:
        db = [20 * np.log10(abs(i_ratio(h * FSW, a, b, c)[0])) for h in harm]
        if ref is None:
            ref = db[0]
        ct = a + b + c
        rmax = r_discharge_max(ct)
        print(f"{name:36s} {ct*1e6:5.2f}u " + " ".join(f"{d:8.1f}" for d in db)
              + f"   {db[0]-ref:+5.1f}  {rmax/1e3:6.0f}k   {264**2/rmax*1e3:6.0f} mW  {2*np.pi*50*230*ct*1e3:5.0f} mA")

    print("\nESL sensitivity, 1u / 470n / 1u vs 5.2 now (dB at 140k / 280k / 700k / 1.4M):")
    for esl in (10e-9, 20e-9, 30e-9):
        r = [20 * np.log10(abs(i_ratio(f, 1e-6, 470e-9, 1e-6, esl)[0] / i_ratio(f, 680e-9, 470e-9, 680e-9, esl)[0]))
             for f in (140e3, 280e3, 700e3, 1.4e6)]
        print(f"  ESL {esl*1e9:.0f} nH: " + " / ".join(f"{x:+.1f}" for x in r))

    print("\nFilter output impedance seen by the PFC (|Z| at C117, mains = LISN) - peaks below 100 kHz:")
    f = np.logspace(3, 5, 4000)
    for name, a, b, c in CASES[:1] + CASES[3:5]:
        z = abs(i_ratio(f, a, b, c)[1])
        i = np.argmax(z)
        print(f"  {name:36s} max {z[i]:6.1f} ohm at {f[i]/1e3:6.1f} kHz (PFC |Rin| = 98 ohm at 230 V / 540 W, 24 ohm at 115 V)")
