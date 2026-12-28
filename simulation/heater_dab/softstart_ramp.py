"""Slow frequency ramp at 320 V with body-diode rectifiers and warming filaments (quasi-static; filament of warmup.py)."""
import math
import numpy as np, spice_llc as L, fet_models as F, warmup as W
from concurrent.futures import ThreadPoolExecutor
fs=[160,180,200,230,270,330,400]; vs=[0.4,1.5,2.5,3.5,4.5,5.2]
isd=30*math.exp(-0.75/0.02585)
import re
def one(p):
    f,v=p; c=dict(L.BASE,vdc=320.0,vo=v,periods=120)
    for o in ("method=gear reltol=1e-3","method=trap reltol=1e-3","method=gear reltol=3e-3"):
        for csn in (5e-9,20e-9):
            d=L.deck(c,f*1e3,opts=o,csn=csn)
            d=re.sub(r"\.model DSR D\(.*\)",".model DSR D(IS=%.3e RS=1m CJO=1n)"%isd,d)
            m=F.ngspice(d,timeout=60)
            if "io" in m: return m["io"]
    return float("nan")
P=[(f,v) for f in fs for v in vs]
with ThreadPoolExecutor(4) as ex: I=np.array(list(ex.map(one,P))).reshape(len(fs),len(vs))
print("Io with body diodes, 320 V; columns Vo",vs)
for f,r in zip(fs,I): print(f,np.round(r,1))
def io(f,v):
    k=np.interp(f,fs,np.arange(len(fs))); a=int(min(k,len(fs)-2)); w=k-a
    return (1-w)*np.interp(v,vs,I[a])+w*np.interp(v,vs,I[a+1])
def sim(hold,tr,f1=180,cth=2.12):
    T,t,dt,pk,E,t45=W.T0,0,5e-3,0,0,None
    while t<40:
        f=400 if t<hold else max(f1,400-(400-f1)*(t-hold)/tr); r=W.RH*(T/W.TH)**1.47
        lo,hi=0.05,5.2
        for _ in range(25):
            m=(lo+hi)/2; lo,hi=(m,hi) if io(f,m)>m/r else (lo,m)
        v=lo;i=v/r; pk=max(pk,i); E=max(E,.75*i)
        if t45 is None and v>4.5: t45=t
        T+=dt/cth*(v*i-6.4**2/W.RH*(T**4-W.T0**4)/(W.TH**4-W.T0**4)); t+=dt
    return pk,E,t45,v,i
for h,tr in ((0,.5),(0,2),(0,5),(0,10),(0,20),(3,5),(5,10)):
    pk,E,t45,v,i=sim(h,tr); print("hold %g s, 400->180 kHz in %g s: peak %.0f A, body diodes max %.0f W, 4.5 V at %s s, final %.2f V %.1f A"%(h,tr,pk,E,t45 and round(t45,1),v,i))
