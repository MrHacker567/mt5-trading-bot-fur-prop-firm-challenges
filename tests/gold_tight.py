"""Passt der Gold-ICC-Trend mit engerem Stop oder kleinerem Zeitrahmen auf ein 5K-Konto? Auswahl 2011-19, Pruefung 2020-26. python3 gold_tight.py data"""
import sys, numpy as np, lab, smc, gold_account as ga
from lab import ts, tstat, DAY
f, cost, sl, ss, gold = ga.gt.MK["GOLD"]; t, ny, p = lab.load(f"{sys.argv[1]}/{f}/m5.csv", gold); o, h, l, c = p.T.copy(); V = {}
for tf, sec in (("H4", 14400), ("H1", 3600), ("M30", 1800), ("M15", 900)):
    b = lab.bars(t, ny, p, sec); _, atr, trend, hr = lab.signals(b); g, lm, st = smc.structure(b["o"], b["h"], b["l"], b["c"], atr, 2, 0, .5, 0); g = np.where(trend == g, g, 0).astype(np.int8)
    for q in (1., .6, .4):  # Stop als Anteil des normalen Abstands
        s = b["c"] - q * (b["c"] - st); V[f"ICC {tf} Stop {q:.0%}"] = smc.trade(g, lm, s, b["end"], 0, o, h, l, c, t, 0., True, 200 * sec // 300, cost, sl, ss)
R = lambda x, a, b: x[(x[:, 0] >= a) & (x[:, 0] < b)]
def acct(x, a, b, rc, yrs=1):
    x = x.copy(); x[:, 6] = o[np.searchsorted(t, x[:, 0])]; E = ga.events({"x": x}, ["x"], t)
    return np.array([ga.sim(t, c, E, np.searchsorted(t, q), np.searchsorted(t, q + yrs * 365 * DAY), rc, .75, 5., 5000., 5000., 5255., 1., 1, False) for q in range(a, b - yrs * 365 * DAY + 1, 14 * DAY)])
print("Variante             2011-19              2020-23              2024-26              Stop 2026 | 5K, 1 % Risiko, 1 Jahr: bestanden / gerissen / Payout")
for k, x in V.items():
    z = [R(x, a, b) for a, b in ((ts(2011), ts(2020)), (ts(2020), ts(2024)), (ts(2024), ts(2026, 12)))]; q = [acct(x, a, b, 1.) for a, b in ((ts(2020), ts(2024)), (ts(2024), ts(2026, 12)))]
    print(f"{k:18s}", "  ".join(f"{y[:, 2].mean():+.2f}R t{tstat(y[:, 2]):+.1f} n{len(y):4d}" for y in z), f"  {np.median(R(x, ts(2026), ts(2026, 12))[:, 5]):4.0f} $   |", "  ".join(f"[{n}] {np.mean(y[:, 1] >= 0):3.0%} {np.mean(y[:, 0] == 1):3.0%} {np.mean(y[:, 2] > 0):3.0%}" for n, y in zip(("20-23", "24-26"), q)))
