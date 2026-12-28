"""Voltage and current at every primary turn-on during the on-time ramp. Usage: softstart_edges.py <empty work folder>"""
import os, subprocess, sys
import softstart as Q, numpy as np
from concurrent.futures import ThreadPoolExecutor
S=sys.argv[1]+"/"
def one(a):
    n,kw=a; sch,end=Q.schedule(**kw)
    for i,(o,csn) in enumerate((("method=gear reltol=2e-3",5e-9),("method=trap reltol=1e-3",5e-9),("method=gear reltol=5e-3",20e-9))):
        d=Q.deck(sch,end,320.0,[(0,end)],o,csn)
        f=S+"cm_%s"%n
        d=d.replace(".end\n",".control\nset wr_vecnames\nset wr_singlescale\nrun\nwrdata %s.txt v(sw) i(Vi1) v(vo)\nquit\n.endc\n.end\n"%f)
        open(f+".cir","w").write(d)
        if os.path.exists(f+".txt"): os.remove(f+".txt")
        try: subprocess.run(["ngspice","-b",f+".cir"],capture_output=True,timeout=80,stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired: continue
        if os.path.exists(f+".txt"):
            x=np.loadtxt(f+".txt",skiprows=1)
            if x[-1,0]>0.98*end: break
    else: return n,None
    t,v,i=x[:,0],x[:,1],x[:,2]; out=[]
    for t0,T,w,h in sch:
        l=t0+3*T/4-w/2-4e-9; hh=t0+T/4-w/2-4e-9
        out.append((w*1e9,np.interp(l,t,v),np.interp(l,t,i),320-np.interp(hh,t,v) if h else np.nan,np.interp(hh,t,i)))
    return n,(np.array(out),np.abs(i).max())
C={"r100_2ms":dict(ton0=100e-9,t_on=2e-3,hold=.1e-3),"r100_05ms":dict(ton0=100e-9,t_on=.5e-3,hold=.1e-3),"r300_2ms":dict(ton0=300e-9,t_on=2e-3,hold=.1e-3),"r100_5ms":dict(ton0=100e-9,t_on=5e-3,hold=.1e-3)}
with ThreadPoolExecutor(4) as ex:
    for n,r in ex.map(one,C.items()):
        if r is None: print(n,"no convergence"); continue
        a,pk=r
        # LS turn-on: HS diode conducts if v(sw)>bus and current flows INTO the bus (i<0). HS turn-on: LS diode if Vds>bus, i>0
        lc=(a[:,1]>320)&(a[:,2]<-0.02); hc=(a[:,3]>320)&(a[:,4]>0.02)
        print("%s peak %.2f A; hard (>100 V) turn-ons LS %d HS %d of %d; into conducting diode LS %d HS %d, worst I %.2f/%.2f"%(n,pk,(a[:,1]>100).sum(),(a[:,3]>100).sum(),len(a),lc.sum(),hc.sum(),a[lc,2].min() if lc.any() else 0,a[hc,4].max() if hc.any() else 0), "on-times of those: %s"%([int(z) for z in a[lc|hc,0]][:3]+[int(z) for z in a[lc|hc,0]][-3:]))
