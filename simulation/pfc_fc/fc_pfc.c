/* 4-level flying-capacitor totem-pole PFC, switching model. Built and driven by switching_study.py.
 * States: inductor current i (line -> switch node), V1 (CF1), V2 (CF2), Vb (bus), vn (slow-leg node), sensor filters.
 * Fixed step h; the switched intervals inside a step are integrated by their exact fraction, so timing errors of a
 * few ns act correctly. Dead time follows the current sign (reverse conduction). Ideal FETs with Rds(on), no ringing. */
#include <math.h>
#include <string.h>
#define PI 3.14159265358979323846
typedef struct {
  double fsw, L, C1, C2, Cb, R, Cn, td, vpk, fline, h, tend;
  double pload0, pload1, tstep;            /* load step */
  double eH[3], eL[3];                     /* on-time stretch of the high / low driver of each cell [s] */
  double tc;                               /* control period */
  double fci, fbal, trimmax;               /* current-loop and balance-loop bandwidth */
  double fsens, tadc, cm;                  /* sensor pole, sample period, common-mode error (fraction) */
  double v10, v20, vb0;                    /* initial voltages */
  double tdip0, tdip1;                     /* mains zero between these times */
  double tfault; int fcell, fkind;         /* 1 = low driver dead (off), 2 = high driver dead (off) */
  double Lg, Rg, Rdamp, Cx;                /* mains side: choke / line inductance, X capacitor; Lg = 0: stiff mains */
  double Isat;                              /* 0 = linear, else L(i) = L * (0.1 + 0.9 / (1 + (|i|/Isat)^5)); 10 % is left when saturated */
  double vtrip, ftrip, itrip, tdel;         /* tdel: comparator + driver delay after the filtered trip */              /* protection: cell trip level, its filter pole, current trip; 0 = off */
  double Rsw, idt, ihold;                 /* dead-time correction ramp; no balancing trim below this current reference */
  double dH[3], dL[3];                     /* driver delay: whole gate pulse late [s] */                              /* equal resistor across every FET, 0 = none: balancing current (u1 - u2) / R at any duty */
  int log_every; 
} par;
static double ov(double a, double b, double c, double d) { double l = a > c ? a : c, r = b < d ? b : d; return r > l ? r - l : 0; }
static double clampd(double x, double a, double b) { return x < a ? a : x > b ? b : x; }
/* overlap of [x0,x1] (local phase, may pass 1) with the periodic interval [a,b], 0 <= a < b, width < 1 */
static double ovp(double x0, double x1, double a, double b) { return ov(x0,x1,a,b) + ov(x0,x1,a+1,b+1) + ov(x0,x1,a-1,b-1); }

int run(const par *p, double *log, int nlog, int ncol, double *res) {
  double T = 1 / p->fsw, h = p->h, w = 2 * PI * p->fline;
  double i = 0, V1 = p->v10, V2 = p->v20, Vb = p->vb0, vn = 0;
  double y1 = V1, y2 = V2, s1 = V1, s2 = V2, sb = Vb;      /* filter states, samples */
  double z1 = Vb - V1, z2 = V1 - V2, z3 = V2;              /* protection filters */
  double D = 0, d[3] = {0,0,0}, dn[3] = {0,0,0}, xi = 0, isum = 0, vbsum = 0; long nb = 0; int ni = 0;
  double Pint = p->pload0, Pc = p->pload0;
  double tctl = 0, tadc = 0, tv = 0; int slow = 0, mode = 0, off = 0, pol = 1; double tramp = 0, dz0 = 0, vm = 0, vx = 0, ig = 0, tpend = -1; int trip = 0;
  double cmax[3] = {0,0,0}, t165 = -1, t200 = -1, dev1 = 0, dev2 = 0, ipk = 0, ttrip = -1, e1max = 0, vnj = 0;
  long n = (long)(p->tend / h); int k, li = 0;
  double tset = res[0];                                    /* statistics start time */
  double ks = 1 - exp(-2*PI*p->fsens*h), kt = p->ftrip > 0 ? 1 - exp(-2*PI*p->ftrip*h) : 1;
  double kp = 2*PI*p->fci*p->L, ki = kp*2*PI*p->fci/8*p->tc;
  for (long s = 0; s < n; s++) {
    double t = s * h, th = w * t;
    double vg = (t >= p->tdip0 && t < p->tdip1) ? 0 : p->vpk * sin(th), vac = vg, brx = fabs(vx) - Vb - 1.8;
    if (p->Lg > 0) { double il = ig + (vg - vx) / p->Rdamp;                              /* choke with parallel damping */
      ig += (vg - vx - p->Rg * ig) * h / p->Lg; vx += (il - i - (brx > 0 ? (vx > 0 ? brx : -brx) : 0)) * h / p->Cx; vac = vx; }
    double vid = p->vpk * sin(th);                          /* PLL reference */
    vm += (1 - exp(-2*PI*10e3*h)) * (vac - vm);             /* VAC_MEAS, 10 kHz */
    /* ---- control ---- */
    if (t >= tctl) {
      tctl += p->tc;
      double iav = ni ? isum / ni : 0; isum = 0; ni = 0;
      memcpy(d, dn, sizeof d);                              /* one period of computation delay */
      if (t >= tv) { double va = nb ? vbsum / nb : Vb; tv += 0.5 / p->fline; vbsum = 0; nb = 0;
        double e = 400 - va; Pint = clampd(Pint + 1.5 * e, 0, 750); Pc = clampd(Pint + 5.0 * e, 0, 750); }
      double iref = clampd(2 * Pc / p->vpk, 0, 5.6) * sin(th);
      int lost = (t > p->tdip0 + 1.5e-3 && t < p->tdip1 + 3e-3);        /* mains-loss detection: gates off, resume 3 ms after return */
      if (lost) { off = 1; if (trip) trip = 2; mode = 0; xi = 0; slow = 0; Pint = t < p->tstep ? p->pload0 : p->pload1; }   /* load feed-forward at restart */
      else if (off && trip != 1 && fabs(vid) > 30) { off = 0; trip = 0; mode = 1; pol = vid > 0 ? 1 : -1;
        for (k = 0; k < 3; k++) d[k] = dn[k] = clampd((vm + (pol < 0 ? sb : 0)) / sb, 0, 1); }            /* preload the duty, else the old one drives > 10 A */
      if (!trip && !off) {
        const double vz = sb * (p->td + 60e-9) / T, tr = 2 * asin(vz / p->vpk) / w;   /* no pulse below the driver minimum */
        if (mode == 1 && fabs(vid) < vz && cos(th) * pol < 0) { mode = 2; tramp = t; slow = 0; dz0 = clampd((vid + (pol < 0 ? sb : 0)) / sb, 0, 1); }
        if (mode == 0) { pol = vid >= 0 ? 1 : -1; mode = 1; }
        double ff = clampd((vm + (pol < 0 ? sb : 0)) / sb, 0, 1);
        if (mode == 2) {                                    /* soft zero crossing: slow leg off, fast leg ramps to the other rail */
          double x = clampd((t - tramp) / tr, 0, 1);
          D = dz0 + (1 - 2 * dz0) * x; xi = 0;
          if (x >= 1) { pol = -pol; mode = 1; }
        } else {
          slow = pol;
          double e = iref - iav; xi = clampd(xi + ki * e, -150, 150);
          D = clampd(ff - (kp * e + xi) / sb - (p->idt > 0 ? p->td / T * clampd(iref / p->idt, -1, 1) : 0), 0, 1);   /* dead-time correction, full above idt */
        }
        double a = 0, b = 0;
        if (p->fbal > 0 && mode == 1 && fabs(iref) > p->ihold) {
          double im = iref > 0 ? (iref > 1 ? iref : 1) : (iref < -1 ? iref : -1);
          a = clampd(-2*PI*p->fbal * p->C1 * (s1 - sb*2/3) / im, -p->trimmax, p->trimmax);
          b = clampd(-2*PI*p->fbal * p->C2 * (s2 - sb/3) / im, -p->trimmax, p->trimmax);
        }
        dn[0] = clampd(D - (2*a + b)/3, 0, 1); dn[1] = clampd(D + (a - b)/3, 0, 1); dn[2] = clampd(D + (a + 2*b)/3, 0, 1);
      }
    }
    if (t >= tadc) { tadc += p->tadc; s1 = y1; s2 = y2; sb = Vb; }
    /* ---- fast leg: fraction of the step with each switch node cell high ---- */
    double S[3]; int gates = !off && !trip;
    for (k = 0; k < 3; k++) {
      if (!gates) { S[k] = i > 0 ? 1 : 0; continue; }
      double x0 = t / T - k / 3.0; x0 -= floor(x0); double x1 = x0 + h / T, H = 0, Lw = 0;
      int fH = 0, fL = 0; if (p->tfault > 0 && t >= p->tfault && k == p->fcell) { fL = p->fkind == 1; fH = p->fkind == 2; }
      double c1 = 0.5 - d[k]/2, c2 = 0.5 + d[k]/2, td = p->td / T;
      double wh = d[k] - td + p->eH[k]/T, wl = 1 - d[k] - td + p->eL[k]/T, mn = 30e-9 / T;   /* driver swallows pulses < 30 ns */
      if (d[k] >= 1 - td) { wh = 1; } if (d[k] <= td) { wl = 1; }
      if (!fH) { if (wh >= 1) H = x1 - x0; else if (wh > mn) H = ovp(x0, x1, c1 + td + p->dH[k]/T, c1 + td + p->dH[k]/T + wh); }
      if (!fL) { if (wl >= 1) Lw = x1 - x0; else if (wl > mn) { double a = c2 + td + p->dL[k]/T; if (a >= 1) a -= 1; Lw = ovp(x0, x1, a, a + wl); } }
      H /= (x1 - x0); Lw /= (x1 - x0); double dead = 1 - H - Lw; if (dead < 0) dead = 0;
      S[k] = clampd(H + (i > 0 ? dead : 0), 0, 1);
    }
    double vsw = S[0]*(Vb - V1) + S[1]*(V1 - V2) + S[2]*V2;
    if (gates && slow) { double tgt = slow > 0 ? 0 : Vb; double j = fabs(vn - tgt); if (j > 5 && j > vnj && t > tset) vnj = j; vn = tgt; }
    double i0 = i, vl = vac + vn - vsw - p->R * i;
    if (!gates && i == 0) { double up = vac + vn - Vb, dw = vac + vn; vl = up > 0 ? up : dw < 0 ? dw : 0; if (up > 0) S[0]=S[1]=S[2]=1; }
    { double x = p->Isat > 0 ? fabs(i) / p->Isat : 0; i += vl * h / p->L / (0.1 + 0.9 / (1 + x*x*x*x*x)); } if (!gates && i0 * i < 0) i = 0;
    double im = 0.5 * (i + i0);
    if (!(gates && slow)) { vn = clampd(vn - im * h / p->Cn, 0, Vb); }
    V1 += im * (S[1] - S[0]) * h / p->C1; V2 += im * (S[2] - S[1]) * h / p->C2;
    if (p->Rsw > 0) { double ua = Vb - V1, ub = V1 - V2, uc = V2; V1 += (ua - ub) / p->Rsw * h / p->C1; V2 += (ub - uc) / p->Rsw * h / p->C2; }
    double pl = t < p->tstep ? p->pload0 : p->pload1, ib = im * S[0];
    if (gates && slow < 0) ib -= im; else if (!(gates && slow) && vn >= Vb) ib -= im;     /* return current from DC+ in the negative half */
    double br = fabs(vac) - Vb - 1.8; if (br > 0) ib += br / 1.0;                        /* DB1, 1 ohm source */
    Vb += (ib - pl / Vb) * h / p->Cb;
    /* ---- sensors: difference amplifier with one pole and a common-mode error ---- */
    double c1n = S[0]*(Vb - V1), c2n = c1n + S[1]*(V1 - V2);
    y1 += ks * (V1 + p->cm * c1n - y1); y2 += ks * (V2 + p->cm * c2n - y2);
    double u1 = Vb - V1, u2 = V1 - V2, u3 = V2, um = u1 > u2 ? u1 : u2; if (u3 > um) um = u3;
    z1 += kt*(u1 - z1); z2 += kt*(u2 - z2); z3 += kt*(u3 - z3);
    double zm = z1 > z2 ? z1 : z2; if (z3 > zm) zm = z3;
    if (tpend < 0 && !trip && ((p->vtrip > 0 && zm > p->vtrip) || (p->itrip > 0 && fabs(i) > p->itrip))) tpend = t + p->tdel;
    if (tpend >= 0 && t >= tpend) { trip = 1; ttrip = t; slow = 0; tpend = -1; }
    isum += im; ni++; vbsum += Vb; nb++;
    if (t > tset) { if (u1 > cmax[0]) cmax[0] = u1; if (u2 > cmax[1]) cmax[1] = u2; if (u3 > cmax[2]) cmax[2] = u3;
      double e1 = fabs(V1 - Vb*2/3), e2 = fabs(V2 - Vb/3); if (e1 > dev1) dev1 = e1; if (e2 > dev2) dev2 = e2; if (fabs(i) > ipk) ipk = fabs(i); }
    if (p->tfault > 0 && t > p->tfault) { if (t165 < 0 && um > 165) t165 = t - p->tfault; if (t200 < 0 && um > 200) t200 = t - p->tfault; }
    if (s % p->log_every == 0 && li < nlog) { double *q = log + (long)li * ncol; q[0]=t; q[1]=vac; q[2]=i; q[3]=V1; q[4]=V2; q[5]=Vb; q[6]=vn; q[7]=vsw; q[8]=y1; q[9]=y2; q[10]=d[0]; q[11]=trip; li++; }
  }
  res[0]=cmax[0]; res[1]=cmax[1]; res[2]=cmax[2]; res[3]=dev1; res[4]=dev2; res[5]=ipk; res[6]=t165; res[7]=t200; res[8]=ttrip; res[9]=Vb; res[10]=vnj; (void)e1max;
  return li;
}
