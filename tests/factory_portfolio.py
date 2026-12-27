"""Was bringen die Ueberlebenden der Fabrik auf einem 5K-Konto? Und wie viele Rezepte bestehen durch Glueck?
python3 factory_portfolio.py data [glueck]"""
import sys, numpy as np, factory as F, gold_payout as gp
from multiprocessing import Pool
from lab import ts, tstat
PER = [("11-15", ts(2011), ts(2016)), ("16-21", ts(2016), ts(2022)), ("22-26", ts(2022), ts(2026, 12)), ("24-26", ts(2024), ts(2026, 12))]
# (Zeitrahmen, Signal, Sitzung, Trendfilter, Stopstufe) je Familie, Ausstieg wird unten gewaehlt
REC = {"H4 Ausbruch": ("H4", "Ausbruch 150", "immer", True, 1), "H4 ICC": ("H4", "ICC 50% k3", "immer", True, 3), "H4 Bollinger": ("H4", "Bollinger-Trend", "immer", True, 0),
       "H1 Ausbruch": ("H1", "Ausbruch 150", "immer", True, 1), "M30 Ausbruch": ("M30", "Ausbruch 100", "immer", True, 2), "M15 Ausbruch": ("M15", "Ausbruch 150", "NY", True, 3)}
def trades(r, ex):
    tf, nm, se, fl, i = r; b, R, atr, trend, hr = F.CTX[tf]; g0, st = R[nm]; c = b["c"]; g = np.where(F.gate(tf, se, fl, hr, trend, g0), g0, 0).astype(np.int8)
    x = F.run(g, c - g * F.STOPS[i] * atr if st is None else c - F.FRACS[i] * (c - st), b["end"], F.TF[tf], ex); y = x.copy()
    y[:, 2] -= F.COST[np.searchsorted(F.YS, x[:, 0], "right") - 1] * x[:, 6] / x[:, 5]; return y
def luck(seed):
    rng = np.random.default_rng(seed); G = [q for tf in F.TF for n in F.CTX[tf][1] for q in F.job((tf, n, int(rng.integers(.15 * len(F.CTX[tf][2]), .85 * len(F.CTX[tf][2])))))]
    s = [q for _, q in G if q["n"] >= 80 and q["t"] >= 1.5 and q["m1"] > 0 and q["m2"] > 0 and q["tu"] > 1.5 and q["c1"] > 0 and q["c2"] > 0]; return len(s), max([q["tu"] for q in s], default=0.)

if __name__ == "__main__":
    F.init(sys.argv[1])
    if "glueck" in sys.argv:
        with Pool(4) as p: z = p.map(luck, range(100, 124), 1)
        n = np.array([q[0] for q in z]); print("Wertlose Signale, bestehen Pruefung 1 und 2:", sorted(n.tolist()), f"Mittel {n.mean():.0f}. Echt: 44. Anteil der Glueckslaeufe mit 44 oder mehr: {np.mean(n >= 44):.0%}. Bestes t je Lauf im Mittel {np.mean([q[1] for q in z]):.1f}, echt 2.9"); sys.exit()
    G = gp.Gold(sys.argv[1]); X = {(k, e): trades(r, e) for k, r in REC.items() for e in (0., 3.)}
    print("Stop 2026 in $ je 0,01 Lot, Trades/Jahr, netto je Trade"); [print(f"  {k:13s} {np.median(x[x[:, 0] >= ts(2026), 5]):4.0f} $  {len(x) / 15.9:3.0f}/J  {x[:, 2].mean():+.2f}R") for (k, e), x in X.items() if e == 0]
    j = lambda ks, e: G.ev((lambda x: x[np.argsort(x[:, 0], kind="stable")])(np.concatenate([X[k, e] for k in ks]))); small = ["H1 Ausbruch", "M30 Ausbruch", "M15 Ausbruch"]; al = list(REC)
    old = G.ev(G.trades(["ICC50%k2"], 0.)); old11 = G.ev(G.trades(list(G.sig), 3.)); EC = {"bisher (ICC)": old, "Fabrik klein": j(small, 0.), "Fabrik alle": j(al, 0.), "M30 Ausbruch": j(["M30 Ausbruch"], 0.)}; EF = {"bisher (11, 3R)": old11, "Fabrik klein Trail": j(small, 0.), "Fabrik klein 3R": j(small, 3.), "Fabrik alle Trail": j(al, 0.), "Fabrik alle 3R": j(al, 3.)}
    f = lambda q: f"{np.mean(q[:, 1] >= 0):3.0%} {np.mean(q[:, 2] > 0):3.0%} {np.mean(q[:, 2] > 2):3.0%} {q[:, 3].mean():4.0f}$ {np.mean(q[:, 0] == 1):3.0%}"
    print("\n5K Thunderbolt, 1 Jahr: bestanden / mind. 1 Payout / mind. 3 / Schnitt / gerissen")
    for (a, x), (b, y) in [(p, q) for p in EC.items() for q in EF.items()]: print(f"  {a:14s} dann {b:19s}", "  ".join(f"[{n}] {f(G.odds(x, y, s, e, cap=.5))}" for n, s, e in PER))
