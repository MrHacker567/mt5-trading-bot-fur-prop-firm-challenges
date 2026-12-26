"""Gold-Trendbuendel: ICC auf H4 (Ausbruch, Korrektur, Fortsetzung) und Ausbruch auf H1, nur in Richtung des Tagestrends, Trailing Stop.
Ganze Familie statt einzelner Gewinner. Dieselben Regeln unveraendert auf anderen Maerkten. python3 gold_trend.py data"""
import sys, itertools, numpy as np, lab, smc, payouts
from numba import njit
from lab import ts, tstat, DAY
PER = [("2011-15", ts(2011), ts(2016)), ("2016-19", ts(2016), ts(2020)), ("2020-23", ts(2020), ts(2024)), ("2024-26", ts(2024), ts(2026, 12))]
MK = {"GOLD": ("xau", .00020, .06, .01, True), "US100": ("ndx", .00012, .06, .02, False), "BTC": ("btc", .0007, .20, .20, False), "ETH": ("eth", .0008, .20, .20, False)}

def family(folder, mk, delay=0):
    """Liefert {Name: Trades}. delay: Einstieg so viele M5-Kerzen spaeter (Robustheit)"""
    f, cost, sl, ss, gold = MK[mk]; t, ny, p = lab.load(f"{folder}/{f}/m5.csv", gold); o, h, l, c = p.T.copy(); R = {}
    b = lab.bars(t, ny, p, 14400); _, atr, trend, _ = lab.signals(b)
    for par, k in itertools.product((.382, .5, .618), (2, 5)):
        g, lm, st = smc.structure(b["o"], b["h"], b["l"], b["c"], atr, k, 0, par, 0); g = np.where(trend == g, g, 0).astype(np.int8)
        R[f"ICC H4 {par:.0%} k{k}"] = smc.trade(g, lm, st, b["end"] + delay, 0, o, h, l, c, t, 0., True, 200 * 48, cost, sl, ss)
    b = lab.bars(t, ny, p, 3600); S, atr, trend, hr = lab.signals(b)
    for n in (20, 55, 100):
        g = np.where((trend == S[f"Ausbruch{n}"]) & (hr >= 2) & (hr < 12), S[f"Ausbruch{n}"], 0).astype(np.int8)
        x = lab.trade(g, b["end"] + delay, atr, t, o, h, l, c, ny, 3., 0., True, 0, cost, sl, ss, False); R[f"Ausbruch H1 {n}"] = np.c_[x, np.zeros(len(x))]
    return R, (t, o, c)

if __name__ == "__main__":
    F = sys.argv[1]; res = {}
    for mk in MK:
        res[mk] = family(F, mk); print(f"\n{mk}: Mittel je Trade " + "  ".join(f"{n:>15s}" for n, *_ in PER) + "      gesamt")
        for fam in ("ICC", "Ausbruch"):
            for nm, x in res[mk][0].items():
                if nm.startswith(fam): print(f"  {nm:16s}" + "  ".join(f"{q.mean() if len(q) else 0:+.2f}R t{tstat(q):+.1f} n{len(q):3d}" for _, a, b in PER for q in (x[(x[:, 0] >= a) & (x[:, 0] < b), 2],)) + f"   {x[:, 2].mean():+.2f}R t{tstat(x[:, 2]):+.1f}")
        long_ = np.concatenate([x[x[:, 4] > 0, 2] for x in res[mk][0].values()]); short = np.concatenate([x[x[:, 4] < 0, 2] for x in res[mk][0].values()]); print(f"  Long {long_.mean():+.2f}R (n={len(long_)})  Short {short.mean():+.2f}R (n={len(short)})")
    d, _ = family(F, "GOLD", 6); print("\nGOLD, Einstieg 30 Minuten spaeter: ICC", f"{np.concatenate([x[:, 2] for k, x in d.items() if k[0] == 'I']).mean():+.2f}R  Ausbruch {np.concatenate([x[:, 2] for k, x in d.items() if k[0] == 'A']).mean():+.2f}R")
