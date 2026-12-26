"""ICC, SMC und ICT mit echtem Orderflow, gleiche Regeln wie lab.py. Aufruf: python3 smc.py data"""
import sys, itertools, pickle
import numpy as np
from numba import njit
import lab
from lab import DAY, T0, T1, T2, T3, tstat, ema
MARKETS = {**lab.MARKETS, "ETH": ("eth", 0.0008, 0.20, 0.20)}

@njit(cache=True)
def structure(o, h, l, c, atr, k, mode, par, n_liq):
    """mode 0 ICC: Ausbruch, Korrektur (par = Tiefe), Fortsetzung. Einstieg am Schluss.
       mode 1 SMC: BOS, Limit am Order Block. mode 2 SMC: CHoCH, Limit am Order Block.
       mode 3 ICT: Sweep, MSS, Limit an der FVG (par = 0) oder am Fib-Level par (OTE).
       Liefert Richtung, Limitpreis (0 = Markt), Stop. Nur geschlossene Kerzen."""
    n = len(c); sig = np.zeros(n, np.int8); lim = np.zeros(n); stop = np.zeros(n)
    sh = sl = np.nan; ih = il = 0; trend = 0; d = 0; leg0 = leg1 = ext = 0.0; age = 0; corr = False
    for i in range(max(n_liq, 2 * k) + 12, n):
        m = i - k  # Swing erst k Kerzen spaeter bekannt
        if h[m] == h[m - k:i + 1].max(): sh = h[m]; ih = m
        if l[m] == l[m - k:i + 1].min(): sl = l[m]; il = m
        if mode == 0 and d != 0:
            age += 1
            if d > 0:
                if not corr and h[i] > leg1: leg1 = h[i]
                if not corr and l[i] <= leg1 - par * (leg1 - leg0): corr = True; ext = l[i]
                if corr: ext = min(ext, l[i])
                if c[i] < leg0 or age > 60: d = 0
                elif corr and c[i] > h[i - 1]: sig[i] = 1; stop[i] = ext - 0.1 * atr[i]; d = 0
            else:
                if not corr and l[i] < leg1: leg1 = l[i]
                if not corr and h[i] >= leg1 + par * (leg0 - leg1): corr = True; ext = h[i]
                if corr: ext = max(ext, h[i])
                if c[i] > leg0 or age > 60: d = 0
                elif corr and c[i] < l[i - 1]: sig[i] = -1; stop[i] = ext + 0.1 * atr[i]; d = 0
        if mode == 4:  # ICT Rejection Block: Sweep mit langem Docht, Limit im Docht (par = 0,5 ist die Mitte)
            rg = h[i] - l[i]; lo = min(o[i], c[i]) - l[i]; hi = h[i] - max(o[i], c[i])
            if rg < 0.5 * atr[i]: continue
            if l[i] < l[i - n_liq:i].min() and lo >= 0.5 * rg: sig[i] = 1; lim[i] = l[i] + par * lo; stop[i] = l[i] - 0.1 * atr[i]
            elif h[i] > h[i - n_liq:i].max() and hi >= 0.5 * rg: sig[i] = -1; lim[i] = h[i] - par * hi; stop[i] = h[i] + 0.1 * atr[i]
            continue
        up = c[i] > sh; dn = c[i] < sl
        if not (up or dn): continue
        s = 1 if up else -1; old = trend; trend = s
        a = il if up else ih  # Beginn der Bewegung
        if up: sh = np.nan
        else: sl = np.nan
        if a <= 0 or a >= i or i - a > 100: continue
        if up: a = a + int(np.argmin(l[a:i])); base = l[a]
        else: a = a + int(np.argmax(h[a:i])); base = h[a]
        if mode == 0: d = s; leg0 = base; leg1 = h[i] if up else l[i]; age = 0; corr = False; continue
        if mode == 1 and old != s: continue
        if mode == 2 and old != -s: continue
        if mode < 3:
            q = -1
            for j in range(i - 1, max(a - 2, 0), -1):  # letzte Gegenkerze vor dem Impuls
                if (c[j] < o[j]) if up else (c[j] > o[j]):
                    q = j
                    if (up and l[j] <= base + 0.35 * (c[i] - base)) or (not up and h[j] >= base - 0.35 * (base - c[i])): break
            if q < 0: continue
            p = h[q] if up else l[q]; st = min(l[q], base) - 0.1 * atr[i] if up else max(h[q], base) + 0.1 * atr[i]
        else:
            if a - n_liq < 0: continue
            if up and not base < l[a - n_liq:a].min(): continue  # kein Liquidity Sweep
            if not up and not base > h[a - n_liq:a].max(): continue
            st = base - 0.1 * atr[i] if up else base + 0.1 * atr[i]; p = 0.0
            if par > 0: p = c[i] - par * (c[i] - base)
            else:
                for j in range(i, a + 1, -1):
                    if up and l[j] > h[j - 2]: p = l[j]; break
                    if not up and h[j] < l[j - 2]: p = h[j]; break
            if p == 0.0: continue
        if (up and (p >= c[i] or st >= p)) or (not up and (p <= c[i] or st <= p)): continue
        sig[i] = s; lim[i] = p; stop[i] = st
    return sig, lim, stop

@njit(cache=True)
def trade(sig, lim, stop, end, wait, o, h, l, c, t, rr, trail, hold, cost, sl_y, ss_y):
    """Wie lab.trade, dazu Limit-Orders: gelten wait M5-Kerzen, Ausfuehrung nur wenn der Kurs durch das Limit geht."""
    n = len(t); out = np.empty((len(sig), 7)); k = 0; free = 0
    for i in range(210, len(sig)):
        d = sig[i]; j = end[i] + 1
        if d == 0 or j < free or j >= n - 1: continue
        e = o[j]
        if lim[i] > 0:
            z = min(j + wait, n - 1); f = False
            while j < z:
                if (d > 0 and l[j] < lim[i]) or (d < 0 and h[j] > lim[i]): f = True; break
                j += 1
            if not f: continue
            e = min(o[j], lim[i]) if d > 0 else max(o[j], lim[i])
        r = d * (e - stop[i])
        if r <= 0: continue
        r = max(r, e * 0.0008); st = e - d * r; tp = e + d * r * rr; best = e; worst = 0.0; x = j
        while True:
            if (l[x] <= st) if d > 0 else (h[x] >= st): px = min(st, o[x]) if d > 0 else max(st, o[x]); px = st if x == j else px; break
            if rr > 0 and (x > j or lim[i] == 0) and ((h[x] >= tp) if d > 0 else (l[x] <= tp)): px = tp; break
            worst = min(worst, d * ((l[x] if d > 0 else h[x]) - e) / r)
            if trail and x > j:
                best = max(best, h[x]) if d > 0 else min(best, l[x]); st = max(st, best - 2 * r) if d > 0 else min(st, best + 2 * r)
            if x >= n - 2 or x - j >= hold: px = c[x]; break
            x += 1
        R = d * (px - e) / r - e * (cost + (t[x] - t[j]) / 31536000.0 * (sl_y if d > 0 else ss_y)) / r
        out[k, 0] = t[j]; out[k, 1] = t[x] + 300; out[k, 2] = R; out[k, 3] = min(worst, R); out[k, 4] = d; out[k, 5] = r; out[k, 6] = e; k += 1; free = x + 1
    return out[:k]

def flow_filters(b, v, dl):
    """Orderflow am Signal: +1 spricht fuer Long, -1 fuer Short"""
    l, h, c = b["l"], b["h"], b["c"]; n = len(c); cvd = np.cumsum(dl)
    s3 = np.convolve(dl, np.ones(3))[:n] / np.maximum(np.convolve(v, np.ones(3))[:n], 1e-9)
    agree = np.where(np.abs(s3) > ema(np.abs(s3), 100), np.sign(s3), 0).astype(np.int8)
    return {"-": None, "Delta bestaetigt": agree, "CVD-Divergenz": diverge(h, l, cvd), "Absorption": absorb(o_=b["o"], h=h, l=l, c=c, v=v, dl=dl)}
@njit(cache=True)
def diverge(h, l, cvd):
    """Neues Tief im Kurs, aber nicht im CVD (Verkaeufer erschoepft), und umgekehrt"""
    out = np.zeros(len(h), np.int8)
    for i in range(40, len(h)):
        a = i - 9 + int(np.argmin(l[i - 9:i + 1])); q = i - 39 + int(np.argmin(l[i - 39:i - 9]))
        z = i - 9 + int(np.argmax(h[i - 9:i + 1])); w = i - 39 + int(np.argmax(h[i - 39:i - 9]))
        x = l[a] < l[q] and cvd[a] > cvd[q]; y = h[z] > h[w] and cvd[z] < cvd[w]
        out[i] = int(x) - int(y)
    return out
@njit(cache=True)
def absorb(o_, h, l, c, v, dl):
    """Am Extrem der letzten 10 Kerzen starker Verkaufsdruck, der den Kurs nicht mehr drueckt (und umgekehrt)"""
    out = np.zeros(len(c), np.int8); av = ema(v, 100)
    for i in range(110, len(c)):
        a = i - 9 + int(np.argmin(l[i - 9:i + 1])); z = i - 9 + int(np.argmax(h[i - 9:i + 1]))
        ra = max(h[a] - l[a], 1e-9); rz = max(h[z] - l[z], 1e-9)
        x = v[a] > 1.5 * av[a] and dl[a] < 0 and c[a] > l[a] + 0.4 * ra; y = v[z] > 1.5 * av[z] and dl[z] > 0 and c[z] < h[z] - 0.4 * rz
        out[i] = int(x) - int(y)
    return out

SETUPS = {"ICC 38%": (0, .382, 0), "ICC 50%": (0, .5, 0), "ICC 62%": (0, .618, 0), "SMC BOS+OB": (1, 0., 0), "SMC CHoCH+OB": (2, 0., 0),
          "ICT Sweep+MSS+FVG": (3, 0., 20), "ICT Sweep+MSS+OTE": (3, .705, 20)}
EXITS = {"2R": (2., False), "4R": (4., False), "Trailing": (0., True)}

def run(folder, markets):
    rows, trades = [], []
    for mk in markets:
        f, cost, sl, ss = MARKETS[mk]; gold = mk == "GOLD"; t, ny, p = lab.load(f"{folder}/{f}/m5.csv", gold); o, h, l, c = p.T.copy()
        fl = np.loadtxt(f"{folder}/{f}/flow.csv"); fl = fl[np.searchsorted(fl[:, 0], t)]
        for tf, sec in (("M5", 300), ("M15", 900), ("H1", 3600), ("H4", 14400)):
            b = lab.bars(t, ny, p, sec); st = np.r_[0, b["end"][:-1] + 1]; v, dl = np.add.reduceat(fl[:, 1], st), np.add.reduceat(fl[:, 2], st)
            _, atr, trend, _ = lab.signals(b); F = flow_filters(b, v, dl); mi = b["ny"] % DAY // 60; wd = (b["ny"] // DAY + 4) % 7; we = (wd == 0) | (wd == 6)
            sess = {"immer": np.ones(len(mi), bool)}
            if tf != "H4": sess |= {"London+NY": (mi >= 120) & (mi < 720), "NY AM": (mi >= 570) & (mi <= 660)}
            if not gold: sess["Wochenende"] = we
            base = {}
            for (sn, (mo, par, nl)), k in itertools.product(SETUPS.items(), (2, 5)): base[f"{sn} k{k}"] = structure(b["o"], b["h"], b["l"], b["c"], atr, k, mo, par, nl)
            for nm in ("Delta bestaetigt", "CVD-Divergenz", "Absorption"):  # Orderflow allein
                g = F[nm]; g = np.where(np.r_[0, g[:-1]] != g, g, 0).astype(np.int8); base["nur " + nm] = (g, np.zeros(len(g)), b["c"] - g * 1.5 * atr)
            for (sn, (g, lm, sp)), (se, sm), tr, (fn, ff) in itertools.product(base.items(), sess.items(), (False, True), F.items()):
                if sn.startswith("nur") and fn != "-": continue
                m = sm & ((trend == g) | (not tr)); m = m if ff is None else m & (ff == g); q = np.where(m, g, 0).astype(np.int8)
                for ex, (rr, tl) in EXITS.items():
                    rows.append((mk, tf, sn, se, "Bias" if tr else "-", fn, ex)); trades.append(trade(q, lm, sp, b["end"], 20 * sec // 300, o, h, l, c, t, rr, tl, 200 * sec // 300, cost, sl, ss))
    return rows, trades

if __name__ == "__main__":
    rows, trades = run(sys.argv[1], ("GOLD", "BTC")); part = lambda x, a, b: x[(x[:, 0] >= a) & (x[:, 0] < b), 2]
    tr = [part(x, T0, T1) for x in trades]; ok = [i for i, r in enumerate(tr) if len(r) >= 60]
    T = {i: tstat(tr[i]) for i in ok}; top = max(T.values())
    print(f"{len(rows)} Kombinationen, {len(ok)} mit mindestens 60 Trades. Im Plus 2021-23: {np.mean([tr[i].mean() > 0 for i in ok]):.0%}, bester t-Wert {top:.2f}")
    W = (T1 - T0) // (7 * DAY) + 1; M = np.array([np.bincount(((x[(x[:, 0] >= T0) & (x[:, 0] < T1), 0] - T0) // (7 * DAY)).astype(int), tr[i] - tr[i].mean(), W) for i in ok for x in (trades[i],)]); sd = np.sqrt((M ** 2).sum(1))
    rng = np.random.default_rng(1); mx = np.array([((M @ np.bincount(rng.integers(0, W, W), minlength=W)) / sd).max() for _ in range(500)])
    print(f"bester t-Wert durch reinen Zufall: Median {np.median(mx):.2f}, 95 % unter {np.quantile(mx, .95):.2f}, p = {np.mean(mx >= top):.2f}")
    print("\nMittel je Konzept (2021-23 | 2024-25H1), alle Varianten:")
    for mk in ("GOLD", "BTC"):
        for con in ("ICC", "SMC", "ICT", "nur"):
            for fn in ("-", "Delta bestaetigt", "CVD-Divergenz", "Absorption"):
                ix = [i for i in ok if rows[i][0] == mk and rows[i][2].startswith(con) and rows[i][5] == fn]
                if ix: print(f"  {mk:4s} {'Orderflow allein' if con == 'nur' else con + ' + ' + fn:24s} {len(ix):4d} Varianten  {np.mean([tr[i].mean() for i in ix]):+.3f}R | {np.mean([part(trades[i], T1, T2).mean() for i in ix if len(part(trades[i], T1, T2))]):+.3f}R")
    sel = [i for i in ok if T[i] > 1.65]; va = {i: part(trades[i], T1, T2) for i in sel}; good = [i for i in sel if len(va[i]) >= 20 and tstat(va[i]) > 1]
    print(f"\nRunde 1 (t > 1,65): {len(sel)}, durch Zufall erwartet etwa {len(ok) * .05:.0f}. Runde 2 (2024 bis Mitte 2025, t > 1): {len(good)}, durch Zufall erwartet etwa {len(sel) * .16:.0f}")
    if sel: print("Runde 2, Mittel aller aus Runde 1:", round(float(np.mean([va[i].mean() for i in sel if len(va[i])])), 3), "R")
    re, te = run(sys.argv[1], ("ETH",)); E = {r[1:]: x for r, x in zip(re, te)}
    for i in sorted(good, key=lambda i: -T[i])[:25]:
        ho = part(trades[i], T2, T3); et = E.get(rows[i][1:]) if rows[i][0] == "BTC" else None
        print(f"  {' '.join(rows[i]):66s} {tr[i].mean():+.2f}R t{T[i]:.1f} n{len(tr[i])} | {va[i].mean():+.2f}R n{len(va[i])} | Holdout {ho.mean() if len(ho) else 0:+.2f}R t{tstat(ho):.1f} n{len(ho)}" + (f" | ETH {et[:, 2].mean():+.2f}R t{tstat(et[:, 2]):.1f}" if et is not None and len(et) else ""))
    pickle.dump((rows, trades, good, sorted(ok, key=lambda i: -T[i])[:10]), open("build/smc.pkl", "wb"))
