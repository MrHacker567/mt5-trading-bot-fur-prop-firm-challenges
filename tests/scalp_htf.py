"""M1-Einstieg nur waehrend eines H4-ICC-Setups in Tagestrendrichtung, dazu Vortageshoch/-tief-Ausbruch je Jahr. python3 scalp_htf.py data"""
import sys, pickle, numpy as np, lab, smc, scalp
from lab import ts, tstat, DAY
t, o, h, l, c, end, G, sess, trend = scalp.build(sys.argv[1]); ny = t - lab.ny_offset(t) * 3600; p = np.c_[o, h, l, c]; net = lambda x, k=scalp.COST: x[:, 2] - k / x[:, 5]
def line(nm, x, k=scalp.COST): print(f"  {nm:52s}" + " | ".join(f"{net(q, k).mean() if len(q) else 0:+.2f}R (ohne Kosten {q[:, 2].mean() if len(q) else 0:+.2f}) t{tstat(net(q, k)):+.1f} n{len(q)}" for _, a, b in scalp.PER for q in (x[(x[:, 0] >= a) & (x[:, 0] < b)],)))
b = lab.bars(t, ny, p, 14400); _, atr, day, _ = lab.signals(b); gate = np.zeros(len(t), np.int8)
for par in (.382, .5): 
    g, _, _ = smc.structure(b["o"], b["h"], b["l"], b["c"], atr, 2, 0, par, 0); g = np.where(day == g, g, 0)
    for i in np.flatnonzero(g): a = b["end"][i] + 1; gate[a:np.searchsorted(t, t[min(a, len(t) - 1)] + DAY)] = g[i]
print(f"H4-Setup aktiv in {np.mean(gate != 0):.0%} der Zeit. M1-Einstieg in Setup-Richtung, 02-12 Uhr New York")
for n in ("EMA10/30", "ICC", "Sweep20", "ICT Sweep+MSS+FVG", "Rejection Block", "Ausbruch100", "Pullback"):
    for en, rr in (("1R", 1.), ("2R", 2.), ("4R", 4.), ("Trailing", 0.)): g, lim, st = G[n]; m = sess["02-12 Uhr"] & (gate == g); line(f"{n} {en}", smc.trade(np.where(m, g, 0).astype(np.int8), lim, st, end, 15, o, h, l, c, t, rr, rr == 0, 600, 0., 0., 0.))
R = dict(pickle.load(open("build/scalp.pkl", "rb"))); x = R["PDH/PDL-Ausbruch | NY 08:20-11 | Tagestrend | Trailing"]; print("\nPDH/PDL-Ausbruch NY 08:20-11, Tagestrend, Trailing: je Jahr netto (ohne Kosten)")
for y in range(2016, 2027): q = x[(x[:, 0] >= ts(y)) & (x[:, 0] < (ts(y + 1)))]; print(f"  {y} n={len(q):3d} {(q[:, 2] - .35 / q[:, 4]).mean():+.2f}R ({q[:, 2].mean():+.2f})  Stop {np.median(q[:, 4]):.1f} $")
