"""Quality First: M15 gibt die Richtung, M5 bestaetigt, M1 sucht den Einstieg, Score 0-100. Gold und BTC getrennt.
Alle Indikatoren nur aus abgeschlossenen Kerzen. Kosten: Gold echter Spread je Minute + 0,10 $, BTC 0,07 % (Kommission 0,04, Spread, Slippage).
News: Es gibt keinen freien historischen Kalender, deshalb sind die ueblichen US-Zeiten taeglich gesperrt (08:25-08:45, 09:55-10:10, 13:55-14:45 New York).
python3 quality.py GOLD_ORDNER BTC_ZIP_ORDNER"""
import sys, os, glob, zipfile, io, itertools
from datetime import date, timedelta, datetime, timezone
import numpy as np, polars as pl, lab
from numba import njit
from lab import DAY, ts, ema

def load_gold(src):
    f = "data/xau/m1q.npz"
    if not os.path.exists(f):
        q = [pl.read_csv(x, infer_schema=False).select(pl.col("time_utc").str.to_datetime("%Y-%m-%d %H:%M:%S").dt.epoch("s").alias("t"), *(pl.col(c).cast(pl.Float64) for c in ("open", "high", "low", "close", "tick_volume", "spread_avg"))) for x in sorted(glob.glob(src + "/XAUUSDm_M1_20*.csv.gz")) if int(x[-11:-7]) >= 2015]
        a = pl.concat(q).drop_nulls().unique("t").sort("t").to_numpy(); s = a[:, 6] / 1000; a[:, 1:5] += s[:, None] / 2; np.savez(f, a=a[:, :6], s=s)
    z = np.load(f); a = z["a"]; return a[:, 0].astype(np.int64), a[:, 1:5], a[:, 5], z["s"] + .10

def load_btc(src):
    f = "data/btc/m1_quality.npz"
    if not os.path.exists(f):
        q = []
        for x in sorted(glob.glob(src + "/*.zip")):
            z = zipfile.ZipFile(x); d = pl.read_csv(io.BytesIO(z.read(z.namelist()[0])), has_header=False, infer_schema=False).select([pl.nth(i) for i in range(6)]).cast(pl.Float64, strict=False).drop_nulls().to_numpy(); d[:, 0] = np.where(d[:, 0] > 1e14, d[:, 0] // 1e6, d[:, 0] // 1e3); q.append(d)
        a = np.concatenate(q); a = a[np.unique(a[:, 0], return_index=True)[1]]; np.savez(f, a=a)
    a = np.load(f)["a"]; return a[:, 0].astype(np.int64), a[:, 1:5], a[:, 5], a[:, 4] * .0007

def easter(y):
    a, b, c = y % 19, y // 100, y % 100; d = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30; e = (32 + 2 * (b % 4) + 2 * (c // 4) - d - c % 4) % 7
    m = (a + 11 * d + 22 * e) // 451; n = d + e - 7 * m + 114; return date(y, n // 31, n % 31 + 1)
def btc_days(y0=2015, y1=2027):
    """Tage in Berlin, an denen BTC statt Gold gehandelt wird: Wochenende und bundesweite Feiertage"""
    H = set()
    for y in range(y0, y1):
        o = easter(y); H |= {date(y, 1, 1), date(y, 5, 1), date(y, 10, 3), date(y, 12, 25), date(y, 12, 26)} | {o + timedelta(k) for k in (-2, 1, 39, 50)}
    return H
def berlin(t):
    off = np.full(len(t), 3600)
    for y in range(2015, 2028):  # letzter Sonntag Maerz bis letzter Sonntag Oktober, 01:00 UTC
        a, b = (int(datetime(y, m, 31 - (date(y, m, 31).weekday() + 1) % 7, 1, tzinfo=timezone.utc).timestamp()) for m in (3, 10)); off[(t >= a) & (t < b)] = 7200
    return t + off

def macd(c): x = ema(c, 12) - ema(c, 26); return x - ema(x, 9)
def up(b, x, n):
    """Wert der letzten ABGESCHLOSSENEN hoeheren Kerze fuer jede M1-Kerze"""
    k = np.searchsorted(b["end"], np.arange(n), "right") - 1; return np.where(k >= 0, x[np.maximum(k, 0)], 0)
def rmin(x, n): return pl.Series(x).rolling_min(n).to_numpy()
def rmax(x, n): return pl.Series(x).rolling_max(n).to_numpy()
def mean(x, n): return pl.Series(x).rolling_mean(n).to_numpy()

def features(t, p, v):
    """Fuer Long (s=1) und Short (s=-1): Pflichtbedingungen, Punkte ohne Widerstand, Abstand zum Struktur-Stop, Abstand zum naechsten Widerstand"""
    ny = t - lab.ny_offset(t) * 3600; n = len(t); o, h, l, c = p.T.copy(); R = {}; b5, b15 = lab.bars(t, ny, p, 300), lab.bars(t, ny, p, 900)
    d = (ny - 17 * 3600) // DAY; s0 = np.flatnonzero(np.r_[True, d[1:] != d[:-1]]); ix = np.cumsum(np.r_[True, d[1:] != d[:-1]]) - 1; tp = (h + l + c) / 3
    cv, cp = np.r_[0, np.cumsum(v)], np.r_[0, np.cumsum(v * tp)]; vwap = (cp[1:] - cp[s0][ix]) / np.maximum(cv[1:] - cv[s0][ix], 1e-9)
    prev = np.r_[c[0], c[:-1]]; tr = np.maximum(h, prev) - np.minimum(l, prev); atr = ema(tr, 27); base = ema(tr, 1440); va = np.r_[1e18, mean(v, 20)[:-1]]
    e9, e20, e50, e200 = (ema(c, k) for k in (9, 20, 50, 200)); rs = lab.rsi(c, 14); mh = macd(c); mh1 = np.r_[0, mh[:-1]]
    for s in (1, -1):
        z = lambda x: s * x; C15 = b15["c"]; q = {k: ema(C15, k) for k in (9, 20, 50, 200)}; m15 = (z(C15 - q[50]) > 0) & (z(q[20] - q[50]) > 0) & (z(q[50] - q[200]) > 0) & (z(q[50] - np.r_[q[50][:4], q[50][:-4]]) > 0)
        C5 = b5["c"]; w = {k: ema(C5, k) for k in (9, 20, 50)}; m5 = (z(w[9] - w[20]) > 0) & (z(w[20] - w[50]) > 0)
        lo, hi = (l, h) if s > 0 else (-h, -l); low10 = rmin(lo, 10); older = np.r_[np.full(10, np.nan), rmin(lo, 20)[:-10]]; brk = np.r_[np.full(1, np.nan), rmax(hi, 5)[:-1]]; res = np.r_[np.full(1, np.nan), rmax(hi, 240)[:-1]]
        pull = z(rmin(z(e20) * 0 + (lo - z(e20)), 10)) if False else rmin(lo - z(e20), 10) <= 0  # Ruecklauf an den EMA 20 in den letzten 10 Kerzen
        need = up(b15, m15, n).astype(bool) & up(b5, m5, n).astype(bool) & pull & (z(c - e9) > 0) & (z(prev - np.r_[e9[0], e9[:-1]]) <= 0) & (z(c - o) > 0) & (z(e20 - e50) > 0) & (v > va) & (z(mh) > 0)
        P = 15 + 5 * (up(b15, z(q[9] - q[20]) > 0, n)) + 5 * (z(c - vwap) > 0) + 10 + 5 * up(b5, z(macd(C5)) > 0, n) + 5 * up(b5, z(lab.rsi(C5, 14) - 50) > 0, n)
        r1 = z(rs - 50); P = P + 5 * ((r1 > 0) & (r1 < 20)) + 5 * (z(mh - mh1) > 0) + 5 * (np.abs(c - o) >= .5 * (h - l)) + np.where(v > 1.2 * va, 10, 5) + 10 * (low10 > older) + 5 * (z(c) > brk) + 5 * ((atr > .7 * base) & (atr < 2.5 * base)) + 0 * z(e200)
        R[s] = (need & (atr < 3 * base), P.astype(np.float64), z(c) - low10 + .25 * atr, np.where(z(c) >= res, np.inf, res - z(c)))
    return ny, atr, R

@njit(cache=True)
def simulate(t, o, h, l, c, cost, allow, late, atr, nl, pl_, sl_, rl, ns, ps, ss_, rs, thr, rr, k, ccap):
    """Ein Trade gleichzeitig, 5 Minuten Abstand, 15 Minuten Pause nach Verlust, 60 nach zwei in Folge, Tagesstopp -7,5R (0,75 % bei 0,1 % Risiko)"""
    n = len(t); out = np.empty((400000, 6)); m = 0; free = 0; streak = 0; day = -1; dr = 0.0
    for i in range(3000, n - 2):
        if t[i] < free or not allow[i] or late[i]: continue
        d = 1 if nl[i] else (-1 if ns[i] else 0)
        if d == 0 or t[i + 1] - t[i] > 120: continue
        if t[i] // 86400 != day: day = t[i] // 86400; dr = 0.0
        if dr <= -7.5: continue
        dist = max(sl_[i] if d > 0 else ss_[i], k * atr[i]); room = rl[i] if d > 0 else rs[i]; sc = (pl_[i] if d > 0 else ps[i]) + (10 if room >= 1.5 * dist else 0)
        if sc < thr or dist <= 0 or cost[i] > ccap * dist: continue
        e = o[i + 1]; st = e - d * dist; tp = e + d * dist * rr; x = i + 1
        while True:
            if (l[x] <= st) if d > 0 else (h[x] >= st): px = min(st, o[x]) if d > 0 else max(st, o[x]); break
            if (h[x] >= tp) if d > 0 else (l[x] <= tp): px = tp; break
            if x >= n - 2 or late[x] or t[x] - t[i] > 21600: px = c[x]; break
            x += 1
        g = d * (px - e) / dist; r = g - cost[i] / dist; out[m, 0] = t[i]; out[m, 1] = r; out[m, 2] = g; out[m, 3] = sc; out[m, 4] = x - i; out[m, 5] = dist; m += 1; dr += r
        streak = streak + 1 if r < 0 else 0; free = max(t[i] + 300, t[x] + 60)
        if r < 0: free = max(free, t[x] + (3600 if streak >= 2 else 900))
        if streak >= 2: streak = 0
        if m >= len(out): break
    return out[:m]

GRID = list(itertools.product((80, 85, 90), (1., 1.5, 2., 3.), (1.5, 3., 5.), (.10, .20)))
def tst(r): return r.mean() / r.std() * len(r) ** .5 if len(r) > 20 and r.std() > 0 else 0.
def line(nm, x): print(f"  {nm:34s} n={len(x):5d}" + (f"  netto {x[:, 1].mean():+.3f}R t{tst(x[:, 1]):+.1f}  ohne Kosten {x[:, 2].mean():+.3f}R  Treffer {np.mean(x[:, 1] > 0):.0%}  unter 2 Min. {np.mean(x[:, 4] <= 2):.1%}" if len(x) else ""))

def study(name, t, p, v, cost, gold, train_years):
    ny, atr, F = features(t, p, v); loc = berlin(t); ld = loc // DAY; H = {(x - date(1970, 1, 1)).days for x in btc_days()}; wd = (ld + 4) % 7; is_btc = (wd == 0) | (wd == 6) | np.isin(ld, list(H)); mi = ny % DAY // 60
    news = ((mi >= 505) & (mi < 525)) | ((mi >= 595) & (mi < 610)) | ((mi >= 835) & (mi < 885)); wn = (ny // DAY + 4) % 7
    late = ((mi >= 990) & (mi < 1085)) if gold else np.zeros(len(t), bool)  # Gold vor der taeglichen Pause und dem Wochenende flach
    o, h, l, c = p.T.copy(); run = lambda al, g: simulate(t, o, h, l, c, cost, al & ~news, late, atr, *F[1], *F[-1], *map(float, g)); al = ~is_btc if gold else is_btc
    print(f"\n===== {name}: {datetime.fromtimestamp(t[0], timezone.utc):%Y-%m} bis {datetime.fromtimestamp(t[-1], timezone.utc):%Y-%m}")
    x = run(al, (0, 2., 3., .20)); print("Taugt der Score? Ziel 2R, alle Setups mit erfuellten Pflichtbedingungen:"); [line(f"Score {a}-{b - 1}", x[(x[:, 3] >= a) & (x[:, 3] < b)]) for a, b in ((0, 70), (70, 80), (80, 85), (85, 90), (90, 101))]
    X = {g: run(al, g) for g in GRID}; yrs = range(datetime.fromtimestamp(t[0], timezone.utc).year + train_years, 2027); cut = lambda x, a, b: x[(x[:, 0] >= a) & (x[:, 0] < b)]
    full = [y for y in X.values() if len(y) > 100]; print(f"Startwerte (Score 80, 2R):"); line("gesamter Zeitraum", X[(80, 2., 3., .20)]); print(f"  {np.mean([y[:, 1].mean() > 0 for y in full]):.0%} von {len(full)} Einstellungen netto im Plus, {np.mean([y[:, 2].mean() > 0 for y in full]):.0%} ohne Kosten")
    print(f"Walk-Forward: Einstellung aus den {train_years} Jahren davor, dann ein Jahr handeln"); W = []; Q = []
    for y in yrs:
        s = {g: tst(cut(q, ts(y - train_years), ts(y))[:, 1]) for g, q in X.items() if len(cut(q, ts(y - train_years), ts(y))) >= 40}
        if not s: continue
        g = max(s, key=s.get); r = cut(X[g], ts(y), ts(y + 1)); W.append(r); Q.append(r if s[g] > 1 else r[:0]); line(f"{y} {g} t{s[g]:+.1f}", r)
    if W: line("Out-of-Sample gesamt", np.concatenate(W)); line("nur wenn vorher t > 1 (Vorgabe L)", np.concatenate(Q))
    if not gold: line("zum Vergleich: BTC an allen Tagen", run(np.ones(len(t), bool), (80, 2., 3., .20)))

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    study("GOLD Mo-Fr", *load_gold(sys.argv[1]), True, 3); study("BTC Wochenende und Feiertage", *load_btc(sys.argv[2]), False, 2)
