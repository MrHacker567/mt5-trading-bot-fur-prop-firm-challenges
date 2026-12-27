"""Strategie-Fabrik fuer Gold: viele Rezepte, vier Pruefungen, ein Durchfaller genuegt zum Verwerfen.
Rezept = Signal + Zeitrahmen + Sitzung + Trendfilter + Stop + Ausstieg. Eingestellt wird nur mit 2016-21.
 1 Ungesehene Jahre: 2011-15 und 2022-26 beide im Plus, zusammen t > 1,5
 2 Kosten mal 1,5: beide ungesehenen Zeitraeume weiter im Plus
 3 Zufall: besser als 95 % von 200 Laeufen mit zufaelligen Einstiegen (gleiche Zeiten, Richtung, Stop, Ausstieg)
 4 Nachbarn: Stop und Ausstieg eine Stufe verschoben, alle Nachbarn in den ungesehenen Jahren im Plus
Kontrolle: dieselbe Fabrik mit zeitlich verschobenen, also wertlosen Signalen. Zeigt, wie viele durch Glueck bestehen.
python3 factory.py data"""
import sys, os, json, itertools, numpy as np, lab, smc
from multiprocessing import Pool
from lab import ts, tstat, DAY, ema
A, B, C, D = ts(2011), ts(2016), ts(2022), ts(2026, 12)
# Spread in Basispunkten je Jahr (Exness-Daten) plus 0,5 fuer Kommission und Slippage
BP = {2011: 4.62, 2012: 3.35, 2013: 3.75, 2014: 3.64, 2015: 4.07, 2016: 3.92, 2017: 2.01, 2018: 1.77, 2019: 1.77, 2020: 1.73, 2021: 1.36, 2022: 1.12, 2023: 1.03, 2024: .84, 2025: .48, 2026: .60}
YS = np.array([ts(y) for y in range(2011, 2028)]); COST = np.array([BP[y] + .5 for y in range(2011, 2027)] + [1.1]) / 1e4
TF = {"M15": 900, "M30": 1800, "H1": 3600, "H4": 14400, "D1": 86400}; STOPS = (1., 1.5, 2., 3.); FRACS = (.4, .6, .8, 1.); EXITS = (1., 2., 3., 5., 0.)

def recipes(b):
    """Name -> (Richtung am Kerzenschluss, Struktur-Stop oder None)"""
    S, atr, trend, hr = lab.signals(b); o, h, l, c = b["o"], b["h"], b["l"], b["c"]; prev = np.r_[c[0], c[:-1]]; R = {}
    cross = lambda u, d: u.astype(np.int8) - d.astype(np.int8)
    for f, s in itertools.product((5, 8, 12, 20, 30), (50, 100, 150, 200)): x = ema(c, f) > ema(c, s); p = np.r_[x[0], x[:-1]]; R[f"MA {f}/{s}"] = (cross(x & ~p, ~x & p), None)
    for n in (10, 20, 40, 55, 80, 100, 150):
        H, L = lab.roll(h, n, True), lab.roll(l, n, False); R[f"Ausbruch {n}"] = (cross((c > H) & (prev <= np.r_[np.nan, H[:-1]]), (c < L) & (prev >= np.r_[np.nan, L[:-1]])), None); R[f"Sweep {n}"] = (cross((l < L) & (c > L), (h > H) & (c < H)), None)
    for n in (6, 12, 24, 48, 96): m = np.r_[np.zeros(n), np.sign(c[n:] / c[:-n] - 1)]; R[f"Momentum {n}"] = (np.where(m != np.r_[0, m[:-1]], m, 0).astype(np.int8), None)
    for k in ("Pullback", "RSI2", "RSI14", "Bollinger", "Bollinger-Trend", "PDH/PDL-Sweep", "PDH/PDL-Ausbruch", "FVG1.0", "ICT-Sweep+FVG1.0"): R[k] = (S[k], None)
    for d, k in itertools.product((.382, .5, .618), (2, 3, 5)): g, _, st = smc.structure(o, h, l, c, atr, k, 0, d, 0); R[f"ICC {d:.0%} k{k}"] = (g, st)
    return R, atr, trend, hr

def init(folder):
    global CTX, P
    t, ny, p = lab.load(f"{folder}/xau/m5.csv", True); P = (t, *p.T.copy()); CTX = {}
    for tf, sec in TF.items(): b = lab.bars(t, ny, p, sec); CTX[tf] = (b, *recipes(b))

def run(sig, stop, end, sec, ex): return smc.trade(sig, np.zeros(len(sig)), stop, end, 0, P[1], P[2], P[3], P[4], P[0], ex, ex == 0, 200 * sec // 300, 0., .06, .01)
def net(x, a, b, k=1.):
    q = x[(x[:, 0] >= a) & (x[:, 0] < b)]; return q[:, 2] - k * COST[np.searchsorted(YS, q[:, 0], "right") - 1] * q[:, 6] / q[:, 5]
def stats(x):
    d, u, v = net(x, B, C), net(x, A, B), net(x, C, D); m = lambda r: float(r.mean()) if len(r) else -9.; w = np.r_[u, v]
    return dict(n=len(d), t=float(tstat(d)), m=m(d), n1=len(u), m1=m(u), n2=len(v), m2=m(v), tu=float(tstat(w)), mu=m(w), c1=m(net(x, A, B, 1.5)), c2=m(net(x, C, D, 1.5)))

def gate(tf, se, fl, hr, trend, g):
    m = np.ones(len(g), bool) if se == "immer" else (hr >= 2) & (hr < 12) if se == "London+NY" else (hr >= 8) & (hr < 12); return m & ((trend == g) | (not fl))
def job(a):
    tf, nm, shift = a; b, R, atr, trend, hr = CTX[tf]; g0, st = R[nm]; c = b["c"]; out = []
    if shift: g0 = np.roll(g0, shift); st = None if st is None else c - np.roll(b["c"] - st, shift)
    for se, fl in itertools.product(("immer", "London+NY", "NY") if TF[tf] <= 3600 else ("immer",), (False, True)):
        g = np.where(gate(tf, se, fl, hr, trend, g0), g0, 0).astype(np.int8)
        for i, j in itertools.product(range(4), range(5)):
            s = c - g * STOPS[i] * atr if st is None else c - FRACS[i] * (c - st); out.append(((tf, nm, se, fl, i, j), stats(run(g, s, b["end"], TF[tf], EXITS[j]))))
    return out
def rnd(a):
    """200 Laeufe mit zufaelligen Einstiegen: gleiche Sitzung, gleicher Trendfilter, gleicher Long-Anteil, gleicher Stop in ATR"""
    (tf, nm, se, fl, i, j), seed = a; b, R, atr, trend, hr = CTX[tf]; g0, st = R[nm]; c = b["c"]; rng = np.random.default_rng(seed); g = np.where(gate(tf, se, fl, hr, trend, g0), g0, 0); k = np.flatnonzero(g)
    q = STOPS[i] if st is None else float(np.median(FRACS[i] * np.abs(c[k] - st[k]) / atr[k])); lng = np.mean(g[k] > 0); al = np.flatnonzero(gate(tf, se, fl, hr, trend, trend if fl else np.ones(len(g))) & (trend != 0)); M = []
    for _ in range(50):
        r = np.zeros(len(g), np.int8); w = rng.choice(al, min(len(k), len(al)), replace=False); r[w] = trend[w] if fl else np.where(rng.random(len(w)) < lng, 1, -1); x = run(r, c - r * q * atr, b["end"], TF[tf], EXITS[j]); M.append(np.r_[net(x, A, B), net(x, C, D)].mean())
    return M

name = lambda r: f"{r[0]} {r[1]}, {r[2]}, {'Trendfilter' if r[3] else 'ohne Filter'}, Stop {r[4] + 1}/4, " + ("Trailing 2R" if EXITS[r[5]] == 0 else f"Ziel {EXITS[r[5]]:.0f}R")
def filter_(res, pool, label):
    G = dict(res); s0 = [r for r, q in res if q["n"] >= 80 and q["t"] >= 1.5]; s1 = [r for r in s0 if G[r]["m1"] > 0 and G[r]["m2"] > 0 and G[r]["tu"] > 1.5]; s2 = [r for r in s1 if G[r]["c1"] > 0 and G[r]["c2"] > 0]
    s3 = s2
    if label == "ECHT":
        z = pool.map(rnd, [(r, 97 * k + e) for k, r in enumerate(s2) for e in range(4)]); s3 = []
        for k, r in enumerate(s2): G[r]["rand"] = float(np.mean(np.concatenate(z[4 * k:4 * k + 4]) < G[r]["mu"])); s3 += [r] if G[r]["rand"] >= .95 else []
    near = lambda r: [n for n in ((*r[:4], r[4] + a, r[5] + b) for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))) if n in G]; s4 = [r for r in s3 if all(G[n]["mu"] > 0 for n in near(r))]
    print(f"{label:9s} {len(res)} Rezepte -> gut 2016-21: {len(s0)} -> ungesehene Jahre: {len(s1)} -> Kosten x1,5: {len(s2)}" + (f" -> besser als Zufall: {len(s3)}" if label == "ECHT" else "") + f" -> Nachbarn: {len(s4)}", flush=True); return G, s2, s4

if __name__ == "__main__":
    init(sys.argv[1]); keys = [(tf, n) for tf in TF for n in CTX[tf][1]]; rng = np.random.default_rng(7)
    with Pool(4) as pool:
        real = [q for o in pool.imap(job, [(*k, 0) for k in keys], 4) for q in o]; G, _, ok = filter_(real, pool, "ECHT")
        null = [q for o in pool.imap(job, [(tf, n, int(rng.integers(.2 * len(CTX[tf][2]), .8 * len(CTX[tf][2])))) for tf, n in keys], 4) for q in o]; filter_(null, pool, "WERTLOS")
    ok.sort(key=lambda r: -G[r]["tu"]); fam = {}
    for r in ok: fam.setdefault((r[0], r[1].split()[0], r[3]), []).append(r)
    print(f"\n{len(ok)} Ueberlebende in {len(fam)} Familien. Je Familie der beste, netto je Trade: 2011-15 | 2016-21 | 2022-26")
    for k, v in list(fam.items())[:25]: q = G[v[0]]; print(f"  {len(v):3d}x {name(v[0]):74s} {q['m1']:+.2f}R n{q['n1']} | {q['m']:+.2f}R n{q['n']} | {q['m2']:+.2f}R n{q['n2']} | t{q['tu']:+.1f} | besser als {q['rand']:.0%} Zufall")
    json.dump([dict(rezept=name(r), key=r, **G[r]) for r in ok], open("build/factory.json", "w"), indent=1)
