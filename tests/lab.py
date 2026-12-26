"""Strategie-Labor: testet viele Strategien ehrlich gegen Zufall.
Auswahl nur mit TRAIN, Pruefung mit VALID, HOLDOUT wird nur fuer Ueberlebende geoeffnet.
Aufruf: python3 lab.py data   (braucht numpy, numba)"""
import sys, itertools, pickle, os
import numpy as np
from numba import njit
from datetime import datetime, timezone

DAY = 86400
ts = lambda y, m=1: int(datetime(y, m, 1, tzinfo=timezone.utc).timestamp())
T0, T1, T2, T3 = ts(2021, 3), ts(2024), ts(2025, 7), ts(2026, 12)
# Kosten Hin+Rueck in % des Werts, Swap pro Jahr (Long, Short): Schaetzungen fuer CFDs
MARKETS = {"GOLD": ("paxg", 0.00012, 0.06, 0.01), "BTC": ("btc", 0.0007, 0.20, 0.20)}

def ny_offset(t):
    """Stunden UTC minus New York, US-Sommerzeit"""
    out = np.full(len(t), 5)
    for y in range(2021, 2027):
        a = datetime(y, 3, 1, tzinfo=timezone.utc); d = 1 + (6 - a.weekday()) % 7 + 7
        b = datetime(y, 11, 1, tzinfo=timezone.utc); e = 1 + (6 - b.weekday()) % 7
        out[(t >= ts(y, 3) + (d - 1) * DAY + 7 * 3600) & (t < ts(y, 11) + (e - 1) * DAY + 6 * 3600)] = 4
    return out

def load(path, gold):
    a = np.loadtxt(path); t = a[:, 0].astype(np.int64); ny = t - ny_offset(t) * 3600
    if gold:  # nur echte Gold-Handelszeiten
        wd = (ny // DAY + 4) % 7; h = ny % DAY / 3600
        k = ~((wd == 6) | ((wd == 5) & (h >= 17)) | ((wd == 0) & (h < 18)) | ((wd > 0) & (wd < 5) & (h >= 17) & (h < 18)))
        a, t, ny = a[k], t[k], ny[k]
    return t, ny, a[:, 1:5]

def bars(t, ny, p, sec):
    g = (ny - 17 * 3600) // sec  # Tag beginnt 17:00 New York
    s = np.flatnonzero(np.r_[True, g[1:] != g[:-1]]); e = np.r_[s[1:], len(t)] - 1
    return dict(end=e, t=t[e], ny=ny[e] + 300, o=p[s, 0], h=np.maximum.reduceat(p[:, 1], s), l=np.minimum.reduceat(p[:, 2], s), c=p[e, 3],
                day=(ny[e] - 17 * 3600) // DAY)

@njit(cache=True)
def ema(x, n):
    y = np.empty_like(x); y[0] = x[0]; k = 2 / (n + 1)
    for i in range(1, len(x)): y[i] = y[i - 1] + k * (x[i] - y[i - 1])
    return y
@njit(cache=True)
def roll(x, n, mx):
    """Hoch/Tief der n Kerzen VOR der aktuellen"""
    y = np.full(len(x), np.nan)
    for i in range(n, len(x)): y[i] = x[i - n:i].max() if mx else x[i - n:i].min()
    return y
@njit(cache=True)
def rsi(c, n):
    y = np.full(len(c), 50.0); u = d = 0.0
    for i in range(1, len(c)):
        x = c[i] - c[i - 1]; u += (max(x, 0) - u) / n; d += (max(-x, 0) - d) / n
        y[i] = 100 * u / (u + d) if u + d > 0 else 50
    return y
@njit(cache=True)
def sma_sd(c, n):
    m = np.full(len(c), np.nan); s = m.copy()
    for i in range(n - 1, len(c)): w = c[i - n + 1:i + 1]; m[i] = w.mean(); s[i] = w.std()
    return m, s
@njit(cache=True)
def fvg(o, h, l, c, atr, disp, need_sweep, n):
    """Fair Value Gap nach Displacement, Einstieg beim Ruecklauf in die Luecke; optional nur nach Liquidity Sweep"""
    sig = np.zeros(len(c), np.int8); top = bot = 0.0; d = 0; age = 0
    for i in range(n + 3, len(c)):
        if d != 0:
            age += 1
            if age > 12 or (d > 0 and c[i] < bot) or (d < 0 and c[i] > top): d = 0
            elif (d > 0 and l[i] <= top) or (d < 0 and h[i] >= bot): sig[i] = d; d = 0
        if abs(c[i - 1] - o[i - 1]) > disp * atr[i - 1]:
            up = l[i] > h[i - 2]; dn = h[i] < l[i - 2]
            if up or dn:
                ok = True
                if need_sweep:
                    ok = (l[i - 5:i].min() < l[i - n:i - 5].min()) if up else (h[i - 5:i].max() > h[i - n:i - 5].max())
                if ok:
                    age = 0; d = 1 if up else -1; top, bot = (l[i], h[i - 2]) if up else (l[i - 2], h[i])
    return sig

def signals(b):
    """Name -> Richtung am Kerzenschluss. Nutzt nur geschlossene Kerzen."""
    o, h, l, c = b["o"], b["h"], b["l"], b["c"]
    tr = np.maximum(h, np.r_[c[0], c[:-1]]) - np.minimum(l, np.r_[c[0], c[:-1]]); atr = ema(tr, 27)
    prev = np.r_[c[0], c[:-1]]; S = {}
    cross = lambda up, dn: (up.astype(np.int8) - dn.astype(np.int8))
    for n in (20, 55, 100):
        H, L = roll(h, n, True), roll(l, n, False)
        S[f"Ausbruch{n}"] = cross((c > H) & (prev <= np.r_[np.nan, H[:-1]]), (c < L) & (prev >= np.r_[np.nan, L[:-1]]))
        S[f"Sweep{n}"] = cross((l < L) & (c > L), (h > H) & (c < H))
    for a, z in ((10, 30), (20, 50), (50, 200)):
        x = ema(c, a) > ema(c, z); p = np.r_[x[0], x[:-1]]; S[f"EMA{a}/{z}"] = cross(x & ~p, ~x & p)
    e20, e50, e200 = ema(c, 20), ema(c, 50), ema(c, 200)
    S["Pullback"] = cross((e50 > e200) & (l < e20) & (c > e20) & (c > o), (e50 < e200) & (h > e20) & (c < e20) & (c < o))
    r2, r14 = rsi(c, 2), rsi(c, 14)
    S["RSI2"] = cross((r2 < 10) & (c > e200), (r2 > 90) & (c < e200))
    S["RSI14"] = cross((r14 < 30), (r14 > 70))
    m, s = sma_sd(c, 20)
    S["Bollinger"] = cross(c < m - 2 * s, c > m + 2 * s); S["Bollinger-Trend"] = -S["Bollinger"]
    for n in (12, 48, 120): S[f"Momentum{n}"] = np.r_[np.zeros(n, np.int8), np.sign(c[n:] - c[:-n]).astype(np.int8)]
    for dsp in (1.0, 1.5): S[f"FVG{dsp}"] = fvg(o, h, l, c, atr, dsp, False, 25); S[f"ICT-Sweep+FVG{dsp}"] = fvg(o, h, l, c, atr, dsp, True, 25)
    # Vortageshoch/-tief
    d = b["day"]; s0 = np.flatnonzero(np.r_[True, d[1:] != d[:-1]]); idx = np.cumsum(np.r_[True, d[1:] != d[:-1]]) - 1
    DH, DL, DC = np.maximum.reduceat(h, s0), np.minimum.reduceat(l, s0), c[np.r_[s0[1:], len(c)] - 1]
    pdh, pdl = np.r_[np.nan, DH[:-1]][idx], np.r_[np.nan, DL[:-1]][idx]
    S["PDH/PDL-Sweep"] = cross((l < pdl) & (c > pdl), (h > pdh) & (c < pdh))
    S["PDH/PDL-Ausbruch"] = cross((c > pdh) & (prev <= pdh), (c < pdl) & (prev >= pdl))
    hr = (b["ny"] % DAY) // 3600; first = np.r_[True, hr[1:] != hr[:-1]]
    for q in (18, 20, 0, 3, 8, 10, 12, 14): S[f"Uhrzeit{q}"] = ((hr == q) & first).astype(np.int8); S[f"Uhrzeit{q}-short"] = -S[f"Uhrzeit{q}"]
    dc = np.r_[np.nan, DC[:-1]]; e = ema(DC, 20); trend = np.sign(np.r_[0, DC[:-1] - e[:-1]])[idx]
    return S, atr, trend, hr

@njit(cache=True)
def trade(sig, end, atr, t, o, h, l, c, ny, kstop, rr, trail, hold, cost, sl_y, ss_y, flat):
    """Ein Trade gleichzeitig, Ausfuehrung auf M5: Einstieg zur naechsten Eroeffnung, Stop vor Ziel."""
    n = len(t); out = np.empty((len(sig), 6)); k = 0; free = 0
    for i in range(210, len(sig)):
        d = sig[i]; j = end[i] + 1
        if d == 0 or j < free or j >= n - 1: continue
        e = o[j]; r = max(kstop * atr[i], e * 0.0008); st = e - d * r; tp = e + d * r * rr if rr > 0 else 0.0
        best = e; worst = 0.0; x = j; px = 0.0
        while True:
            if d > 0:
                if l[x] <= st: px = min(st, o[x]); break
                if rr > 0 and h[x] >= tp: px = tp; break
            else:
                if h[x] >= st: px = max(st, o[x]); break
                if rr > 0 and l[x] <= tp: px = tp; break
            worst = min(worst, d * ((l[x] if d > 0 else h[x]) - e) / r)
            if trail:
                best = max(best, h[x]) if d > 0 else min(best, l[x])
                st = max(st, best - r) if d > 0 else min(st, best + r)
            if x >= n - 2 or (hold > 0 and x - j >= hold) or (flat and (ny[x] % 86400) >= 57000 and (ny[x] % 86400) < 61200): px = c[x]; break
            x += 1
        yrs = (t[x] - t[j]) / 31536000.0
        R = d * (px - e) / r - e * (cost + yrs * (sl_y if d > 0 else ss_y)) / r
        out[k, 0] = t[j]; out[k, 1] = t[x] + 300; out[k, 2] = R; out[k, 3] = min(worst, R); out[k, 4] = d; out[k, 5] = r; k += 1; free = x + 1
    return out[:k]

def tstat(r): return r.mean() / r.std() * np.sqrt(len(r)) if len(r) > 20 and r.std() > 0 else 0.0

def run(folder):
    rows, trades = [], []
    for mk, (f, cost, sl, ss) in MARKETS.items():
        t, ny, p = load(f"{folder}/{f}/m5.csv", mk == "GOLD"); o, h, l, c = p.T.copy()
        for tf, sec in (("M15", 900), ("H1", 3600), ("H4", 14400), ("D1", DAY)):
            b = bars(t, ny, p, sec); S, atr, trend, hr = signals(b); wd = (b["ny"] // DAY + 4) % 7; we = (wd == 0) | (wd == 6)
            sess = {"immer": np.ones(len(wd), bool)}
            if tf in ("M15", "H1"): sess["London+NY"] = (hr >= 2) & (hr < 12)
            if mk == "BTC": sess = {**{k: v for k, v in sess.items()}, "Wochenende": we}
            for (sn, s), (se, sm), tr in itertools.product(S.items(), sess.items(), (False, True)):
                if sn.startswith("Uhrzeit") and (tf != "H1" or se == "London+NY"): continue
                if tf == "D1" and sn in ("PDH/PDL-Sweep", "PDH/PDL-Ausbruch"): continue
                g = np.where(sm & ((trend == s) | (not tr)), s, 0).astype(np.int8)
                H = {"M15": 288, "H1": 576, "H4": 288 * 7, "D1": 288 * 20}[tf]
                for ex, (ks, rr, tl, hd, fl) in {"1.5R": (1.5, 1.5, False, H, False), "3R": (1.5, 3.0, False, H, False),
                                                "Trailing": (3.0, 0.0, True, 0, False), "Tagesende": (2.0, 0.0, False, 0, True)}.items():
                    if ex == "Tagesende" and tf in ("H4", "D1"): continue
                    x = trade(g, b["end"], atr, t, o, h, l, c, ny, ks, rr, tl, hd, cost, sl, ss, fl)
                    rows.append((mk, tf, sn, se, "Trendfilter" if tr else "-", ex)); trades.append(x)
    return rows, trades

if __name__ == "__main__":
    rows, trades = run(sys.argv[1]); os.makedirs("build", exist_ok=True)
    pickle.dump((rows, trades), open("build/lab.pkl", "wb"))
    part = lambda x, a, b: x[(x[:, 0] >= a) & (x[:, 0] < b), 2]
    tr = [part(x, T0, T1) for x in trades]; ok = [i for i, r in enumerate(tr) if len(r) >= 60]
    print(f"{len(rows)} Kombinationen, {len(ok)} mit mindestens 60 Trades in 2021-23")
    ts_ = np.array([tstat(tr[i]) for i in ok]); print(f"im Plus 2021-23: {np.mean([tr[i].mean() > 0 for i in ok]):.0%}, bester t-Wert {ts_.max():.2f}")
    # Reality Check: wie gut waere die beste Strategie, wenn KEINE einen Vorteil haette? Bootstrap ueber Wochen
    wk = [((trades[i][(trades[i][:, 0] >= T0) & (trades[i][:, 0] < T1), 0] - T0) // (7 * DAY)).astype(int) for i in ok]; W = (T1 - T0) // (7 * DAY) + 1
    M = np.array([np.bincount(w, tr[i] - tr[i].mean(), W) for w, i in zip(wk, ok)]); sd = np.sqrt((M ** 2).sum(1))
    rng = np.random.default_rng(1); mx = [((M @ np.bincount(rng.integers(0, W, W), minlength=W)) / sd).max() for _ in range(1000)]
    print(f"bester t-Wert durch reinen Zufall: Median {np.median(mx):.2f}, 95 % unter {np.quantile(mx, .95):.2f}; p = {np.mean(np.array(mx) >= ts_.max()):.2f}")
    sel = [i for i in ok if tstat(tr[i]) > 1.65]; va = {i: part(trades[i], T1, T2) for i in sel}
    good = [i for i in sel if len(va[i]) >= 20 and tstat(va[i]) > 1.0]
    print(f"Runde 1 (2021-23, t > 1,65): {len(sel)}, bei Zufall erwartet etwa {len(ok) * .05:.0f}\nRunde 2 (2024 bis Mitte 2025, t > 1): {len(good)}")
    print("Runde 2, Mittel aller aus Runde 1:", round(float(np.mean([va[i].mean() for i in sel if len(va[i])])), 3), "R")
    pickle.dump(good, open("build/good.pkl", "wb"))
    for i in sorted(good, key=lambda i: -tstat(tr[i]))[:40]:
        print(f"  {' '.join(rows[i]):58s} 21-23 n={len(tr[i]):4d} {tr[i].mean():+.3f}R t={tstat(tr[i]):.1f} | 24-25H1 n={len(va[i]):4d} {va[i].mean():+.3f}R t={tstat(va[i]):.1f}")
