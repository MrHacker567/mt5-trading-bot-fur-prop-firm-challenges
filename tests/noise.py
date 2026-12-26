"""Noise-Area-Strategie (Zarattini, Aziz, Barbon 2024) auf NAS100 mit den Originalregeln, nichts optimiert. python3 noise.py data
Band = max/min(Eroeffnung, Vortagesschluss) +/- mittlere Bewegung der letzten 14 Tage zur selben Minute. Pruefung alle 30 Minuten,
Stop = Band oder Tagesdurchschnitt (VWAP-Ersatz, da CFDs kein echtes Volumen haben), Schluss 16:00 New York."""
import sys, numpy as np, lab
from numba import njit
from lab import ts, DAY
COST = 2.0  # Punkte Hin+Rueck: Spread etwa 1,4 plus Slippage

def sessions(path, start=570, size=390, full=0.974):
    """Minutenkurse je Sitzung ab start (Minuten nach Mitternacht New York)"""
    a = np.loadtxt(path); t = a[:, 0].astype(np.int64); ny = t - lab.ny_offset(t) * 3600 - start * 60; mi = ny % DAY // 60; k = mi < size; d = ny // DAY
    days = np.unique(d[k]); O = np.full((len(days), size), np.nan); C = O.copy(); A = O.copy(); H = O.copy(); L = O.copy(); i = np.searchsorted(days, d[k]); m = mi[k]
    O[i, m] = a[k, 1]; H[i, m] = a[k, 2]; L[i, m] = a[k, 3]; C[i, m] = a[k, 4]; A[i, m] = a[k, 2:5].mean(1); ok = (np.isfinite(C).sum(1) >= size * full) & np.isfinite(C[:, 0]); days, O, H, L, C, A = days[ok], O[ok], H[ok], L[ok], C[ok], A[ok]
    for X in (C, A):
        for j in range(1, size): X[:, j] = np.where(np.isnan(X[:, j]), X[:, j - 1], X[:, j])
    O, H, L = (np.where(np.isnan(X), C, X) for X in (O, H, L)); return days, O, H, L, C, A

@njit(cache=True)
def play(O, H, Lo, C, A, sig, pc, cost, mult, sl):
    """Gewinn in Punkten je Minute (realisiert + offen) und Liste der Trades. sl: harter Stop in Punkten je Tag (0 = ohne)"""
    n, N = O.shape; path = np.zeros((n, N)); T = np.zeros((n * 60, 4)); k = 0
    for d in range(n):
        if np.isnan(sig[d, 0]) or np.isnan(pc[d]): continue
        op = O[d, 0]; hi, lo = max(op, pc[d]), min(op, pc[d]); pos = 0; e = 0.0; real = 0.0; vw = 0.0; m0 = 0
        for m in range(N):
            vw += (A[d, m] - vw) / (m + 1)
            if pos != 0 and sl[d] > 0 and ((Lo[d, m] <= e - sl[d]) if pos > 0 else (H[d, m] >= e + sl[d])):
                q = min(e - sl[d], O[d, m]) if pos > 0 else max(e + sl[d], O[d, m]); real += pos * (q - e) - cost / 2
                T[k, 0] = d; T[k, 1] = pos * (q - e) - cost; T[k, 2] = pos; T[k, 3] = e; k += 1; pos = 0
            path[d, m] = real + pos * (C[d, m] - e)
            last = m == N - 1
            if not last and (m + 1) % 30: continue
            U = hi * (1 + mult * sig[d, m]); L = lo * (1 - mult * sig[d, m]); c = C[d, m]; px = c if last else O[d, m + 1]; want = pos
            if pos == 1 and c < max(U, vw) or pos == -1 and c > min(L, vw): want = 0
            if want == 0 and c > U and c > vw: want = 1
            if want == 0 and c < L and c < vw: want = -1
            if last: want = 0
            if want != pos:
                if pos != 0: g = pos * (px - e) - cost; real += pos * (px - e) - cost / 2; T[k, 0] = d; T[k, 1] = g; T[k, 2] = pos; T[k, 3] = e; k += 1
                if want != 0: e = px; real -= cost / 2
                pos = want; path[d, m] = real + pos * (c - e)
    return path, T[:k]

@njit(cache=True)
def account(P, s, e, rc, rf, cap, bestday=0.2, split=0.8):
    """P: Tagesverlauf in Einheiten der Tagesschwankung. rc/rf: Risiko Challenge/Funded. cap: Tagesgewinn-Deckel Funded in % (0 = ohne)"""
    ph = 0; bal = peak = 100.0; gain = best = 0.0; n = 0; paid = 0.0; dd = -1
    for d in range(s, e):
        anchor = bal; risk = rf if ph else rc; r = P[d, -1] * risk
        for m in range(P.shape[1]):
            x = P[d, m] * risk; eq = bal + x; peak = max(peak, eq)
            if eq <= max(min(peak - 6, 100.0), anchor - 3): return (2 if ph else 1), n, paid, dd
            if ph and cap > 0 and x >= cap or not ph and eq >= 105.1: r = x; break  # Deckel bzw. Ziel: sofort schliessen
        bal += r; gain += r; best = max(best, r)
        if ph == 0 and bal >= 105.0: ph = 1; dd = d - s; bal = peak = 100.0; gain = best = 0.0
        elif ph and gain >= 1 and best <= bestday * gain:
            z = bal - max(100.0, min(peak - 6, 100.0) + 3)
            if z >= 1: n += 1; paid += z * split; bal -= z; gain = best = 0.0
    return (2 if ph else 0), n, paid, dd

def odds(unit, idx, *a):
    z = np.array([account(unit, s, s + 252, *a) for s in range(idx[0], idx[-1] - 252, 5)]); return np.mean(z[:, 3] >= 0), np.mean(z[:, 0] == 1), np.mean(z[:, 1] > 0), z[:, 2].mean() * 50, z[:, 1].mean()

if __name__ == "__main__":
    days, O, H, L, C, A = sessions(sys.argv[1] + "/ndx/m1.csv"); n = len(days); mv = np.abs(C / O[:, :1] - 1); sig = np.full_like(mv, np.nan)
    for d in range(14, n): sig[d] = mv[d - 14:d].mean(0)  # nur vergangene Tage
    pc = np.r_[np.nan, C[:-1, -1]]; ret = C[:, -1] / pc - 1; vol = np.full(n, np.nan)
    for d in range(16, n): vol[d] = ret[d - 14:d].std()
    y = np.array([np.datetime64(int(q), "D").astype(object).year for q in days]); Z0 = np.zeros(n); path, T = play(O, H, L, C, A, sig, pc, COST, 1.0, Z0)
    day = path[:, -1] / O[:, 0]; unit = np.nan_to_num(path / O[:, :1] / vol[:, None]); td = T[:, 0].astype(int); bp = T[:, 1] / T[:, 3] * 1e4
    print(f"{n} Handelstage, Kosten {COST} Punkte\nJahr   Trades  Treffer  je Trade   Jahr gesamt  Sharpe | NAS100")
    for q in range(2016, 2027):
        m, k = y == q, y[td] == q; u = unit[m, -1]; print(f"{q}   {k.sum():5d}   {(bp[k] > 0).mean():4.0%}   {bp[k].mean():+5.1f} bp   {day[m].sum():+7.1%}    {u.mean() / u.std() * 252 ** .5:+5.2f}  | {C[m][-1, -1] / O[m][0, 0] - 1:+.0%}")
    for nm, a, b in (("2016-19", 2016, 2020), ("2020-23", 2020, 2024), ("2024-26 (nach dem Paper)", 2024, 2027), ("alles", 2016, 2027)):
        m = (y >= a) & (y < b); u = unit[m, -1]; print(f"  {nm:25s} Sharpe {u.mean() / u.std() * 252 ** .5:+.2f}  t={u.mean() / u.std() * m.sum() ** .5:+.1f}")
    for co in (1., 3., 4.): u = np.nan_to_num(play(O, H, L, C, A, sig, pc, co, 1.0, Z0)[0][:, -1] / O[:, 0] / vol); print(f"  Kosten {co} Punkte: " + "  ".join(f"{a}-{b - 1}: {u[(y >= a) & (y < b)].mean() / u[(y >= a) & (y < b)].std() * 252 ** .5:+.2f}" for a, b in ((2016, 2020), (2020, 2024), (2024, 2027))))
    E = {nm: (lambda i: i[i >= 16])(np.flatnonzero((y >= a) & (y < b))) for nm, a, b in (("2016-19", 2016, 2020), ("2020-23", 2020, 2024), ("2024-26", 2024, 2027))}
    U = {}
    for sl in (0., .5, .75, 1.):
        p_, _ = play(O, H, L, C, A, sig, pc, COST, 1.0, np.nan_to_num(sl * vol * O[:, 0])); U[sl] = np.nan_to_num(p_ / O[:, :1] / vol[:, None])
        print(f"  harter Stop {sl or 'ohne'}: " + "  ".join(f"{k} Sharpe {U[sl][i, -1].mean() / U[sl][i, -1].std() * 252 ** .5:+.2f}" for k, i in E.items()))
    G = [(sl, rc, rf, cap) for sl in U for rc in (.75, 1., 1.25) for rf in (.5, .75, 1.) for cap in (0., .3, .5, .75, 1.)]
    show = lambda g, bd=.2: "  ".join(f"[{k}] best. {o[0]:3.0%} gerissen {o[1]:3.0%} Payout {o[2]:3.0%} {o[3]:4.0f}$" for k, i in E.items() for o in (odds(U[g[0]], i, *g[1:], bd),))
    score = {g: odds(U[g[0]], E["2020-23"], *g[1:])[3] for g in G}; top = sorted(G, key=lambda g: -score[g])
    print("\nThunderbolt 5K, 1 Jahr, Start jede Woche. Auswahl NUR mit 2020-23 (Stop, Risiko Challenge, Risiko Funded, Deckel)")
    for g in top[:6]: print(" ", g, show(g))
    print("  Mittel aller", len(G), "Einstellungen:", "  ".join(f"[{k}] Payout {np.mean([o[2] for o in q]):.0%} {np.mean([o[3] for o in q]):.0f}$" for k, i in E.items() for q in ([odds(U[g[0]], i, *g[1:]) for g in G],)))
    print("Zum Vergleich ein Konto OHNE Best-Day-Regel, sonst gleich:"); g = (top[0][0], top[0][1], top[0][2], 0.); print(" ", g, show(g, 9.))
    rng = np.random.default_rng(2); g = top[0]; q = [odds(U[g[0]] * rng.choice([-1, 1], n)[:, None], E["2020-23"], *g[1:]) for _ in range(20)]
    print("Zum Vergleich ohne Vorteil (Vorzeichen je Tag gewuerfelt):", f"best. {np.mean([o[0] for o in q]):.0%} Payout {np.mean([o[2] for o in q]):.0%} {np.mean([o[3] for o in q]):.0f}$")
