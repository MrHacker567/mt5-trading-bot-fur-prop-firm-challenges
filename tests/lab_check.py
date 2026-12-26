"""Prueft das Strategie-Labor selbst: Zufall ohne Kosten = etwa 0, Blick in die Zukunft = klarer Gewinn."""
import sys, numpy as np, lab
F = sys.argv[1]; rng = np.random.default_rng(3); bad = 0
def ck(ok, name): 
    global bad; bad += not ok; print("OK  " if ok else "FAIL", name)
for mk, (f, cost, sl, ss) in lab.MARKETS.items():
    t, ny, p = lab.load(f"{F}/{f}/m5.csv", mk == "GOLD"); o, h, l, c = p.T.copy()
    b = lab.bars(t, ny, p, 3600); S, atr, *_ = lab.signals(b); n = len(atr)
    ck((np.diff(t) > 0).all() and (h >= l).all(), f"{mk}: Daten sortiert und plausibel")
    go = lambda g, co, x: lab.trade(g.astype(np.int8), b["end"], atr, t, o, h, l, c, ny, *x, co, 0.0, 0.0, False)[:, 2]
    # Kuenstlicher Zufallskurs: das richtige Ergebnis ist genau 0
    N = 600_000; st = rng.standard_normal((N, 8)) * 0.0004; path = 2000 * np.exp(np.cumsum(st.ravel() - 0.00000008).reshape(N, 8))
    O = np.r_[2000, path[:-1, -1]]; H = np.maximum(O, path.max(1)); L = np.minimum(O, path.min(1)); C = path[:, -1]; tt = np.arange(N) * 300 + lab.T0
    end = np.arange(11, N, 12); at = lab.ema(np.maximum.reduceat(H, end - 11) - np.minimum.reduceat(L, end - 11), 27)
    for nm, x in {"1.5R": (1.5, 1.5, False, 576), "3R": (1.5, 3.0, False, 576), "Trailing": (3.0, 0.0, True, 0)}.items():
        r = lab.trade(rng.integers(-1, 2, len(end)).astype(np.int8), end, at, tt, O, H, L, C, tt, *x, 0.0, 0.0, 0.0, False)[:, 2]
        se = r.std() / np.sqrt(len(r)); ck(abs(r.mean()) < 3 * se + 0.01, f"{mk} {nm}: Kunstkurs {r.mean():+.4f}R (Zufallsbreite {2 * se:.3f}, n={len(r)})")
    fut = np.sign(np.r_[b["c"][12:] - b["c"][:-12], np.zeros(12)]); r = go(fut, cost, (1.5, 1.5, False, 576))
    ck(r.mean() > 0.3, f"{mk}: Hellseher gewinnt {r.mean():+.2f}R")
    cut = n // 2  # Kein Signal darf sich aendern, wenn die Zukunft fehlt
    m = b["end"][cut] + 1; S2, *_ = lab.signals(lab.bars(t[:m], ny[:m], p[:m], 3600))
    ck(all(np.array_equal(S[q][:cut - 1], S2[q][:cut - 1]) for q in S), f"{mk}: kein Signal nutzt die Zukunft")
sys.exit(bad > 0)
