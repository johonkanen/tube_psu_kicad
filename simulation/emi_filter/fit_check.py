"""Check the hVHDL_ode misc/ LC-filter model (5.1 EMI filter) against the two bench sweeps."""
import numpy as np, csv
from pathlib import Path
M = Path(__file__).resolve().parents[1] / "hVHDL_ode" / "misc"

def load(fn):
    rows = [l for l in open(M / fn, encoding="latin-1") if l[:1].isdigit()]
    r = list(csv.reader(rows))
    f = np.array([float(x[0]) for x in r]); m = np.array([float(x[1]) for x in r]); p = np.array([float(x[2]) for x in r])
    return f, m, p

def model(f, L=(1.2e-3, 19e-6, 19e-6), RL=(0.5, 0.2, 0.2), C=(680e-9,)*3, ESR=(0.1,)*3):
    s = 2j*np.pi*f
    zc = [1/(s*c)+e for c, e in zip(C, ESR)]
    zl = [s*l+r for l, r in zip(L, RL)]
    z3 = zc[2]
    z2 = 1/(1/zc[1] + 1/(zl[2]+z3))
    z1 = 1/(1/zc[0] + 1/(zl[1]+z2))
    v1 = z1/(zl[0]+z1)              # N04 (C1 node)
    v2 = v1*z2/(zl[1]+z2)           # N06 (C2 node)
    v3 = v2*z3/(zl[2]+z3)
    return v1, v2, v3

for fn, node in (("L1C1_resp.csv", 0), ("L1C1_resp_50k1M.csv", 0)):   # both sweeps are of node N04 (pre-order P1 F2)
    f, m, p = load(fn)
    v = model(f)[node]
    md = 20*np.log10(abs(v))
    print(f"== {fn} vs model node {'N04 N06'.split()[node]}")
    for ft in (500, 1e3, 2e3, 3e3, 3.3e3, 5e3, 1e4, 3e4, 5e4, 6e4, 7e4, 1e5, 1.4e5, 2e5, 3e5, 5e5, 1e6):
        if ft < f[0] or ft > f[-1]: continue
        i = np.argmin(abs(f-ft))
        print(f"  {f[i]:9.0f} Hz  meas {m[i]:7.2f} dB  model {md[i]:7.2f} dB  diff {m[i]-md[i]:6.2f}")
