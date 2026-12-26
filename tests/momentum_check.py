"""Einziger Kandidat aus gold_real.py negativ: Gold, 120-Tage-Momentum, Ziel 0,5R. Vorteil oder nur Goldrally?"""
import pickle, numpy as np, lab, payouts
from lab import ts, DAY
rows, tr, old, *_ = pickle.load(open("build/gold_real.pkl", "rb"))
print("Zeitraum    Trades  Long-Anteil  Long      Short     | Gold im Zeitraum")
for nm, xs, f, a, b in (("2023-26", tr, "gold", ts(2023), ts(2026, 12)), ("2015-18", old, "gold_alt", ts(2015), ts(2018, 7))):
    x = xs[rows.index("D1 Momentum120 immer - 0.5R")]; t, ny, p = lab.load(f"data/{f}/m5.csv", True); d = x[:, 4] > 0; g = lambda v: f"{v.mean():+.3f}R" if len(v) else "   -   "
    print(f"{nm}   {len(x):5d}     {d.mean():4.0%}      {g(x[d, 2])}   {g(x[~d, 2])}   | {p[-1, 3] / p[0, 0] - 1:+.0%}")
    lab.T0, lab.T3 = a, b; P = payouts.path([0], [("GOLD",)], [x], {"GOLD": (t, p[:, 0], p[:, 3])}, {"GOLD": 1.0})
    payouts.report("  Starts jede Woche, 1 Jahr", P, a + 180 * DAY, b, (0.5, 1.0, 2.0))
print("\nVergleich mit 'immer Gold kaufen' (gleicher Stop, gleiches Ziel)")
for nm, f, a, b, cost in (("2015-18", "gold_alt", ts(2015), ts(2018, 7), .00025), ("2021-22 PAXG", "paxg", ts(2021), ts(2023), .00025), ("2023-26", "gold", ts(2023), ts(2026, 12), .00018)):
    t, ny, p = lab.load(f"data/{f}/m5.csv", True); q = (t >= a) & (t < b); t, ny, p = t[q], ny[q], p[q]; o, h, l, c = p.T.copy()
    B = lab.bars(t, ny, p, DAY); S, atr, *_ = lab.signals(B); go = lambda s: lab.trade(s.astype(np.int8), B["end"], atr, t, o, h, l, c, ny, 1.5, .5, False, 288 * 20, cost, .06, .01, False)[:, 2]
    m, k = go(S["Momentum120"]), go(np.ones(len(atr))); print(f"  {nm:13s} Momentum {m.mean():+.3f}R (n={len(m)}, Treffer {(m > 0).mean():.0%})   immer kaufen {k.mean():+.3f}R (n={len(k)}, Treffer {(k > 0).mean():.0%})")
