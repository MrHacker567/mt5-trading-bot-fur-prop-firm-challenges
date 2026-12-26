"""Ist der ICT-OTE-Treffer auf Gold echt oder ein Fehler der Ersatzdaten (PAXG)?  python3 smc_check.py data [echtes_gold_m5.csv]"""
import sys, datetime, numpy as np, lab, smc
def go(t, ny, p, cost, k=2, through=0.0, shift=0, side=None):
    o, h, l, c = p.T.copy(); b = lab.bars(t, ny, p, 300); atr = lab.signals(b)[1]
    g, lm, st = smc.structure(b["o"], b["h"], b["l"], b["c"], atr, k, 3, .705, 20)
    H, L = h.copy(), l.copy()
    if through: g = g.copy(); lm = np.where(g > 0, lm * (1 - through), np.where(g < 0, lm * (1 + through), 0)) ; g[np.where((g != 0) & (g * (lm - st) <= 0))] = 0
    return smc.trade(g, lm, st, b["end"], 20, o, H, L, c, t, 2., False, 200, cost, .06, .01)
f = sys.argv[1]; t, ny, p = lab.load(f"{f}/paxg/m5.csv", True); fl = np.loadtxt(f"{f}/paxg/flow.csv"); v = fl[np.searchsorted(fl[:, 0], t), 1]
x = go(t, ny, p, .00012); z = go(t, ny, p, 0.); r = np.diff(np.log(p[:, 3])); yr = np.array([datetime.datetime.fromtimestamp(q, datetime.timezone.utc).year for q in t]); yx = yr[np.searchsorted(t, x[:, 0])]; yz = yr[np.searchsorted(t, z[:, 0])]
print("Jahr   OTE netto  ohne Kosten  Trades | Autokorrelation M5 (Gold real: nahe 0) | Umsatz je Kerze in $")
for y in range(2021, 2027):
    m = yr[1:] == y; q = r[m]
    print(y, f"  {x[yx == y, 2].mean():+.3f}R   {z[yz == y, 2].mean():+.3f}R   {np.sum(yx == y):5d}  | {np.corrcoef(q[1:], q[:-1])[0, 1]:+.3f} | {np.median(v[yr == y] * p[yr == y, 3]):,.0f}")
if len(sys.argv) > 2:
    T, NY, P = lab.load(sys.argv[2], True); T, NY, P = T[600:], NY[600:], P[600:]; a, e = T[0], T[-1]
    m = (t >= a) & (t <= e); u, w = go(t[m], ny[m], p[m], .00012), go(T, NY, P, .00012); q = np.diff(np.log(P[:, 3]))
    for n, i in (("PAXG", u), ("XAUUSDT (Gold-Future)", w)): print(f"gleicher Zeitraum, {n:22s} {i[:, 2].mean():+.3f}R t={lab.tstat(i[:, 2]):+.1f} n={len(i)}")
    print(f"Autokorrelation XAUUSDT {np.corrcoef(q[1:], q[:-1])[0, 1]:+.3f}")
