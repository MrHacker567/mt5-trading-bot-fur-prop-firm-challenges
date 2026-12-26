"""Scalping auf M1 mit Gold (Exness 2016-26). Auswahl 2016-20, Pruefung 2021-23, Holdout 2024-26. python3 scalp.py data
Kosten in $ je Unze Hin+Rueck: Spread etwa 0,20 bis 0,26, Kommission 0,05, Slippage 0,05"""
import sys, os, pickle, itertools, numpy as np, lab, smc
from multiprocessing import Pool
from lab import ts, tstat, DAY, ema
PER = [("2016-20", ts(2016), ts(2021)), ("2021-23", ts(2021), ts(2024)), ("2024-26", ts(2024), ts(2026, 12))]; COST = .35

def prepare(folder):
    f = f"{folder}/xau/m1.npz"
    if not os.path.exists(f): t, ny, p = lab.load(f"{folder}/xau/m1.csv", True); k = t >= ts(2015, 11); np.savez(f, t=t[k], ny=ny[k], p=p[k])
    z = np.load(f); return z["t"], z["ny"], z["p"]

def build(folder):
    t, ny, p = prepare(folder); o, h, l, c = p.T.copy(); b = lab.bars(t, ny, p, 60); S, atr, day, hr = lab.signals(b); mi = ny % DAY // 60; G = {}; Z = np.zeros(len(c))
    slow = np.maximum(atr, ema(atr, 240))  # ruhigerer Massstab fuer den Stop
    for n in ("Ausbruch20", "Ausbruch100", "Sweep20", "Sweep100", "EMA10/30", "EMA50/200", "Pullback", "RSI2", "RSI14", "Bollinger", "Bollinger-Trend", "PDH/PDL-Sweep", "PDH/PDL-Ausbruch"): G[n] = (S[n], Z, c - S[n] * 3 * slow)
    for n, (mo, par, nl) in {"ICC": (0, .5, 0), "SMC BOS+OB": (1, 0., 0), "ICT Sweep+MSS+FVG": (3, 0., 30), "ICT Sweep+MSS+OTE": (3, .705, 30), "Rejection Block": (4, .5, 30)}.items(): G[n] = smc.structure(o, h, l, c, atr, 3, mo, par, nl)
    d = b["day"]; s0 = np.flatnonzero(np.r_[True, d[1:] != d[:-1]]); idx = np.cumsum(np.r_[True, d[1:] != d[:-1]]) - 1; cs = np.r_[0, np.cumsum((h + l + c) / 3)]; vw = (cs[1:] - cs[s0][idx]) / (np.arange(len(c)) - s0[idx] + 1)
    dev = np.sqrt(np.maximum(ema((c - vw) ** 2, 390), 1e-9)); x = (c - vw) / dev; px = np.r_[0, x[:-1]]; G["Rueckkehr zum Tagesschnitt"] = (((x > -2) & (px <= -2)).astype(np.int8) - ((x < 2) & (px >= 2)).astype(np.int8), Z, c - np.sign(-x) * 3 * slow)
    for nm, a in (("ORB London 03:00", 180), ("ORB COMEX 08:20", 500), ("ORB NY 09:30", 570)):  # Ausbruch aus den ersten 15 Minuten
        g = np.zeros(len(c), np.int8); st = Z.copy(); m = (mi >= a) & (mi < a + 15); day0 = ny // DAY; ds = np.unique(day0[m]); q = np.searchsorted(ds, day0); ok = (q < len(ds)); q = np.minimum(q, len(ds) - 1); ok &= ds[q] == day0
        hi = np.full(len(ds), -np.inf); lo = np.full(len(ds), np.inf); np.maximum.at(hi, q[m], h[m]); np.minimum.at(lo, q[m], l[m]); w = ok & (mi >= a + 15) & (mi < a + 120); pc = np.r_[c[0], c[:-1]]
        up = w & (c > hi[q]) & (pc <= hi[q]); dn = w & (c < lo[q]) & (pc >= lo[q]); g[up] = 1; g[dn] = -1; G[nm] = (g, Z, (hi[q] + lo[q]) / 2)
    sess = {"02-12 Uhr": (mi >= 120) & (mi < 720), "London 03-05": (mi >= 180) & (mi < 300), "NY 08:20-11": (mi >= 500) & (mi < 660)}
    trend = {"-": None, "Tagestrend": day, "Trend 50 Std.": np.sign(c - ema(c, 3000))}
    return t, o, h, l, c, b["end"], G, sess, trend

def job(a):
    n, se, tr, (en, rr) = a; t, o, h, l, c, end, G, sess, trend = CTX; g, lim, st = G[n]; m = sess[se] if trend[tr] is None else sess[se] & (trend[tr] == g)
    x = smc.trade(np.where(m, g, 0).astype(np.int8), lim, st, end, 15, o, h, l, c, t, rr, rr == 0, 180, 0., 0., 0.); return " ".join((n, "|", se, "|", tr, "|", en)), x[:, [0, 1, 2, 4, 5, 6]]

if __name__ == "__main__":
    CTX = build(sys.argv[1]); jobs = [(n, se, tr, e) for n in CTX[6] for se in CTX[7] for tr in CTX[8] for e in (("0,5R", .5), ("1R", 1.), ("2R", 2.), ("Trailing", 0.)) if not (n.startswith("ORB") and se != "02-12 Uhr")]
    with Pool(4) as P: R = P.map(job, jobs, chunksize=8)
    net = lambda x, a, b, k=COST: (lambda q: q[:, 2] - k / q[:, 4])(x[(x[:, 0] >= a) & (x[:, 0] < b)])
    N = [[net(x, a, b) for _, a, b in PER] for _, x in R]; B = [[net(x, a, b, 0.) for _, a, b in PER] for _, x in R]; ok = [i for i in range(len(R)) if len(N[i][0]) >= 100]
    print(f"{len(ok)} M1-Varianten. Mittlerer Stop: " + ", ".join(f"{n} {np.median(np.concatenate([x[(x[:, 0] >= a) & (x[:, 0] < b), 4] for _, x in R])):.2f} $" for n, a, b in PER))
    for w, Q in (("ohne Kosten", B), (f"mit {COST} $", N)): print(f"  im Plus {w}: " + "  ".join(f"{n} {np.mean([Q[i][k].mean() > 0 for i in ok if len(Q[i][k])]):.0%}" for k, (n, *_) in enumerate(PER)))
    print("Mittel je Methode, netto (ohne Kosten)")
    for n in CTX[6]: ix = [i for i in ok if R[i][0].startswith(n + " |")]; print(f"  {n:28s}" + "   ".join(f"{np.mean([N[i][k].mean() for i in ix]):+.2f}R ({np.mean([B[i][k].mean() for i in ix]):+.2f})" for k in range(3))) if ix else None
    s1 = [i for i in ok if tstat(N[i][0]) > 1.65]; s2 = [i for i in s1 if tstat(N[i][1]) > 1]; s3 = [i for i in s2 if tstat(N[i][2]) > 1]; print(f"Runde 1: {len(s1)} (Zufall {len(ok) * .05:.0f}) -> Runde 2: {len(s2)} -> Holdout: {len(s3)}")
    show = lambda i: "  " + R[i][0].ljust(62) + " | ".join(f"{q.mean():+.2f}R t{tstat(q):+.1f} n{len(q)}" for q in N[i])
    print("Beste nach 2016-20:"); [print(show(i)) for i in sorted(ok, key=lambda i: -tstat(N[i][0]))[:6]]
    print("Beste nach 2024-26 (nachtraeglich gesehen):"); [print(show(i)) for i in sorted(ok, key=lambda i: -tstat(N[i][2]))[:10]]
    pickle.dump([(n, x) for n, x in R], open("build/scalp.pkl", "wb"))
