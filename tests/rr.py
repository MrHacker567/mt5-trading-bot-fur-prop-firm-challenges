"""Hilft ein negatives RR beim Bestehen? Zufallskurs, Thunderbolt-Regeln, 2 Trades pro Tag, 1 Jahr. python3 rr.py"""
import numpy as np
from numba import njit, prange

@njit(parallel=True, cache=True)
def sim(rr, risk, cost, edge, N, trail=True):
    """edge: Vorteil pro Trade in R vor Kosten. Kurs laeuft in Schritten von 0,05R bis Stop (-1) oder Ziel (rr).
    Liefert Anteile: bestanden, gerissen, mind. 1 Payout, Payout-Summe in %, Tage bis bestanden"""
    out = np.zeros((N, 5)); s = 0.05
    pw = (1 + edge) / (1 + rr)  # noetige Trefferquote; daraus die Drift des Random Walks
    lo, hi = 1e-6, 1 - 1e-6
    for _ in range(80):
        p = (lo + hi) / 2; q = (1 - p) / p; a = 1 / s; b = (1 + rr) / s
        w = a / b if abs(q - 1) < 1e-9 else (1 - q ** a) / (1 - q ** b)
        if w < pw: lo = p
        else: hi = p
    for n in prange(N):
        np.random.seed(n); ph = 0; bal = peak = 100.0; gain = best = 0.0
        for d in range(250):
            anchor = bal; dead = False; today = 0.0
            for k in range(2):
                x = 0.0
                while x > -1 + 1e-9 and x < rr - 1e-9:
                    x += s if np.random.random() < p else -s; eq = bal + (x - cost) * risk; peak = max(peak, eq)
                    if eq <= max(min(peak - 6, 100.0) if trail else 94.0, anchor - 3): dead = True; break
                if dead: break
                r = (x - cost) * risk; bal += r; today += r
                if ph == 0 and bal >= 105.0: ph = 1; out[n, 4] = d + 1; bal = peak = 100.0; gain = best = today = 0.0; break
                if today <= -2: break  # eigener Schutz vor dem Tageslimit
            if dead: out[n, 1] = ph == 0; break
            gain += today; best = max(best, today)
            if ph and gain >= 1 and best <= 0.2 * gain:
                z = bal - max(100.0, min(peak - 6, 100.0) + 3)
                if z >= 1: out[n, 2] = 1; out[n, 3] += z * .8; bal -= z; gain = best = 0.0
        out[n, 0] = ph
    return out

if __name__ == "__main__":
    N = 6000
    for title, cost, edge in (("KEIN Vorteil, ohne Kosten", 0., 0.), ("KEIN Vorteil, Kosten 0,05R pro Trade (Gold, Stop etwa 0,35 %)", .05, 0.), ("Echter Vorteil +0,10R nach Kosten", .05, .15)):
        print(f"\n{title}\n  Ziel:Stop  Trefferquote |" + "".join(f"  Risiko {r}%: best. Payout  $ " for r in (.25, .5, 1.)))
        for rr in (.25, .5, 1., 2., 4.):
            if (1 + edge) / (1 + rr) >= .999: continue
            print(f"  {rr:4.2f} : 1      {(1 + edge) / (1 + rr):4.0%}      |" + "".join(f"            {o[:, 0].mean():4.0%}   {o[:, 2].mean():4.0%} {o[:, 3].mean() * 50:4.0f} " for r in (.25, .5, 1.) for o in (sim(rr, r, cost, edge, N),)))
