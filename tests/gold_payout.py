"""Mehr Payouts mit Gold: welche Setups und Ausstiege passen zur Funded-Phase (bester Tag hoechstens 20 %)?
Auswahl 2011-19, Pruefung 2020-23 und 2024-26. 5K, 0,01 Lot = 1 Unze. python3 gold_payout.py data"""
import sys, itertools, numpy as np, lab, smc
from numba import njit
from lab import ts, tstat, DAY
PER = [("11-19", ts(2011), ts(2020)), ("20-23", ts(2020), ts(2024)), ("24-26", ts(2024), ts(2026, 12))]
COST, SL, SS = .00020, .06, .01

@njit(cache=True)
def sim(t, c, EC, EF, s, e, rc, rf, div, maxpos, funded, cap, I=5000.0):
    """EC/EF: Signale Challenge/Funded (Start, Ende, Richtung, Stop $, Einstieg, R netto). Liefert Status, Tage bis bestanden, Payouts, Summe"""
    bal = peak = I; ph = funded; E = EF if ph else EC; J = np.searchsorted(E[:, 0], s); act = np.zeros((8, 5)); na = 0
    anchor = I; gain = best = today = 0.0; n = 0; paid = 0.0; dd = 0 if funded else -1; shut = False; stopd = False
    for i in range(s, e):
        if t[i] // DAY != t[i - 1] // DAY:
            op = 0.0
            for q in range(na): op += act[q, 1] * act[q, 3] * (c[i - 1] - act[q, 2])
            best = max(best, today); gain += today; today = 0.0; shut = False
            if ph and gain >= .01 * I and best <= .2 * gain:
                z = min(bal, bal + op) - max(I, min(peak - .06 * I, I) + .03 * I)
                if z >= .01 * I: n += 1; paid += .8 * z; bal -= z; gain = best = 0.0
            anchor = max(bal, bal + op)
        k = 0
        while k < na:
            if i >= act[k, 0]: bal += act[k, 4]; today += act[k, 4]; na -= 1; act[k] = act[na]
            else: k += 1
        eq = bal
        for q in range(na): eq += act[q, 1] * act[q, 3] * (c[i] - act[q, 2])
        peak = max(peak, eq); floor = min(peak - .06 * I, I)
        if eq <= max(floor, anchor - .03 * I): return 1, dd, n, paid
        lim = max(floor + .005 * I, anchor - .025 * I)
        if na and (eq <= lim or (ph and cap > 0 and eq - anchor >= cap / 100 * I)): today += eq - bal; bal = eq; na = 0; shut = True
        if not ph and eq >= 1.051 * I: ph = True; dd = (t[i] - t[s]) // DAY; bal = peak = anchor = I; na = 0; gain = best = today = 0.0; E = EF; J = np.searchsorted(E[:, 0], i + 1); continue
        while J < len(E) and E[J, 0] <= i:
            x = E[J]; J += 1
            if x[0] < i or na >= maxpos or shut: continue
            bad = False
            for q in range(na): bad = bad or act[q, 1] != x[2]  # kein Hedging
            if bad: continue
            risk = min((rf if ph else rc) / 100 * I, (eq - lim) / div); lots = np.floor(risk / x[3] + 1e-9)
            if lots <= 0: continue
            act[na, 0] = x[1]; act[na, 1] = x[2]; act[na, 2] = x[4]; act[na, 3] = lots; act[na, 4] = lots * x[3] * x[5]; na += 1
    return 0, dd, n, paid

class Gold:
    def __init__(s, folder):
        s.t, s.ny, p = lab.load(f"{folder}/xau/m5.csv", True); s.o, s.h, s.l, s.c = p.T.copy(); s.sig = {}
        b = lab.bars(s.t, s.ny, p, 14400); S, atr, tr, hr = lab.signals(b)
        for par, k in itertools.product((.382, .5, .618), (2, 5)):
            g, _, st = smc.structure(b["o"], b["h"], b["l"], b["c"], atr, k, 0, par, 0); s.sig[f"ICC{par:.0%}k{k}"] = (np.where(tr == g, g, 0).astype(np.int8), b["c"] - .6 * (b["c"] - st), b["end"])
        b = lab.bars(s.t, s.ny, p, 3600); S, atr, tr, hr = lab.signals(b); m = (hr >= 2) & (hr < 12)
        for nm in ("Ausbruch20", "Ausbruch55", "Ausbruch100", "EMA10/30", "PDH/PDL-Ausbruch"): g = np.where((tr == S[nm]) & m, S[nm], 0).astype(np.int8); s.sig[nm] = (g, b["c"] - g * 1.8 * atr, b["end"])
    def trades(s, names, tp):  # tp 0 = Trailing Stop 2R; jedes Setup hat hoechstens eine Position
        x = []
        for nm in names: g, st, end = s.sig[nm]; x.append(smc.trade(g, np.zeros(len(g)), st, end, 0, s.o, s.h, s.l, s.c, s.t, tp, tp == 0, 9600, COST, SL, SS))
        x = np.concatenate(x); return x[np.argsort(x[:, 0], kind="stable")]
    def ev(s, x): return np.c_[np.searchsorted(s.t, x[:, 0]), np.searchsorted(s.t, x[:, 1] - 300), x[:, 4], x[:, 5], x[:, 6], x[:, 2]].astype(float)
    def odds(s, EC, EF, a, b, rc=.95, rf=.95, div=2., mp=1, funded=False, cap=0., yrs=1):
        return np.array([sim(s.t, s.c, EC, EF, np.searchsorted(s.t, q), np.searchsorted(s.t, q + yrs * 365 * DAY), rc, rf, div, mp, funded, cap) for q in range(a + 2 * DAY, b - yrs * 365 * DAY + 1, 14 * DAY)])
SETS = {"ICC50": ["ICC50%k2"], "ICC alle k2": ["ICC38%k2", "ICC50%k2", "ICC62%k2"], "Ausbruch": ["Ausbruch20", "Ausbruch55", "Ausbruch100"], "ICC50+Ausbruch55": ["ICC50%k2", "Ausbruch55"],
        "ICC k2 + Ausbruch": ["ICC38%k2", "ICC50%k2", "ICC62%k2", "Ausbruch20", "Ausbruch55", "Ausbruch100"], "alle 11": None}
if __name__ == "__main__":
    G = Gold(sys.argv[1]); SETS["alle 11"] = list(G.sig); X = {(s, tp): G.trades(n, tp) for s, n in SETS.items() for tp in (.5, 1., 1.5, 2., 3., 0.)}
    print("Vorteil je Trade nach Ausstieg (R, Trades pro Jahr)")
    for (s, tp), x in X.items(): print(f"  {s:20s} {'Trailing' if tp == 0 else f'Ziel {tp}R':9s}", "  ".join(f"[{n}] {q.mean():+.3f} t{tstat(q):+.1f} {(q > 0).mean():3.0%} {len(q) / ((b - a) / 365 / DAY):3.0f}/J" for n, a, b in PER for q in (x[(x[:, 0] >= a) & (x[:, 0] < b), 2],)))
    EC = G.ev(X["ICC50", 0.]); EV = {k: G.ev(x) for k, x in X.items()}; f = lambda q: f"{np.mean(q[:, 2] > 0):3.0%} {np.mean(q[:, 2] > 2):3.0%} {q[:, 3].mean():3.0f}$ weg {np.mean(q[:, 0] == 1):3.0%}"
    if "voll" in sys.argv:  # Challenge und Funded zusammen, Funded-Einstellung steht nach der Auswahl unten fest
        fk = ("alle 11", 3.); print("\nChallenge + Funded (alle 11, 3R, 1 Position, Deckel 0,5). Auswahl nach Payout-Summe 2011-19. best. / mind. 1 / mind. 3 / Mittel / gerissen")
        g = lambda q: f"{np.mean(q[:, 1] >= 0):3.0%} {np.mean(q[:, 2] > 0):3.0%} {np.mean(q[:, 2] > 2):3.0%} {q[:, 3].mean():3.0f}$ {np.mean(q[:, 0] == 1):3.0%}"
        V = [(G.odds(EV[k], EV[fk], *PER[0][1:], rc=rc, div=dv, mp=1, cap=.5), k, rc, dv) for k in X if k[1] in (2., 3., 0.) for rc in (.75, .95) for dv in (2., 3.)]; V.sort(key=lambda r: -r[0][:, 3].mean())
        for q, k, rc, dv in V[:8]: print(f"  {k[0]:20s} {'Trail' if k[1] == 0 else f'{k[1]}R':5s} {rc}% 1/{dv:.0f}", f"[11-19] {g(q)}", *(f"[{n}] {g(G.odds(EV[k], EV[fk], a, b, rc=rc, div=dv, mp=1, cap=.5))}" for n, a, b in PER[1:]))
        _, k, rc, dv = V[0]; print("  Gewinner ueber 2 Jahre:", *(f"[{n}] {g(G.odds(EV[k], EV[fk], a, b, rc=rc, div=dv, mp=1, cap=.5, yrs=2))}" for n, a, b in PER)); sys.exit()
    R = [(G.odds(EC, EV[k], *PER[0][1:], mp=mp, funded=True, cap=cap), k, mp, cap) for k in X for mp in (1, 3) for cap in (0., .3, .5, 1.)]
    R.sort(key=lambda r: -r[0][:, 3].mean()); print("\nNur Funded-Phase, 1 Jahr, Auswahl nach Payout-Summe 2011-19: mind. 1 Payout, mind. 3, Mittel, Konto weg")
    for q, k, mp, cap in R[:12]: print(f"  {k[0]:20s} {'Trail' if k[1] == 0 else f'{k[1]}R':5s} Pos {mp} Deckel {cap:.1f}", f"[11-19] {f(q)}", *(f"[{n}] {f(G.odds(EC, EV[k], a, b, mp=mp, funded=True, cap=cap))}" for n, a, b in PER[1:]))
