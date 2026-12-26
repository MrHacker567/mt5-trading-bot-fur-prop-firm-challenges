"""Challenge, Payouts und Rettung eines angeschlagenen Kontos mit dem Gold-Trendbuendel. 5K, Mindestlot 0,01 (1 Unze), alle Positionen auf M5 bewertet.
python3 gold_account.py data"""
import sys, numpy as np, gold_trend as gt
from numba import njit
from lab import ts, DAY

@njit(cache=True)
def sim(t, c, E, s, e, rc, rf, div, bal, peak, target, minlot, maxpos, funded):
    """E: Trades (Start-Index, End-Index, Richtung, Stop in $, Einstieg, R netto). div: Risiko hoechstens Restabstand/div.
    Liefert Status (0 offen, 1 gerissen), Tage bis bestanden, Payouts, Summe, verpasste Trades"""
    J = 0
    while J < len(E) and E[J, 0] < s: J += 1
    act = np.zeros((8, 6)); na = 0; anchor = bal; gain = best = today = 0.0; n = 0; paid = 0.0; dd = 0 if funded else -1; miss = 0; ph = funded; I = 5000.0
    for i in range(s, e):
        if i > s and t[i] // DAY != t[i - 1] // DAY:
            op = 0.0
            for q in range(na): op += act[q, 1] * act[q, 3] * (c[i - 1] - act[q, 2])
            best = max(best, today); gain += today; today = 0.0
            if ph and gain >= .01 * I and best <= .2 * gain:
                z = min(bal, bal + op) - max(I, min(peak - .06 * I, I) + .03 * I)
                if z >= .01 * I: n += 1; paid += .8 * z; bal -= z; gain = best = 0.0
            anchor = max(bal, bal + op)
        k = 0
        while k < na:
            if i >= act[k, 0]: g = act[k, 4]; bal += g; today += g; na -= 1; act[k] = act[na]
            else: k += 1
        eq = bal
        for q in range(na): eq += act[q, 1] * act[q, 3] * (c[i] - act[q, 2])
        peak = max(peak, eq); floor = min(peak - .06 * I, I)
        if eq <= max(floor, anchor - .03 * I): return 1, dd, n, paid, miss
        if not ph and eq >= target: ph = True; dd = (t[i] - t[s]) // DAY; bal = peak = anchor = I; na = 0; gain = best = today = 0.0; continue
        while J < len(E) and E[J, 0] <= i:
            x = E[J]; J += 1
            if x[0] < i or na >= maxpos: continue
            hedge = False
            for q in range(na): hedge = hedge or act[q, 1] != x[2]
            if hedge: continue  # Hedging ist verboten
            risk = min((rf if ph else rc) / 100 * I, (eq - floor) / div); lots = np.floor(risk / x[3] / minlot + 1e-9) * minlot
            if lots <= 0: miss += 1; continue
            act[na, 0] = x[1]; act[na, 1] = x[2]; act[na, 2] = x[4]; act[na, 3] = lots; act[na, 4] = lots * x[3] * x[5]; na += 1
    return 0, dd, n, paid, miss

def events(R, names, t):
    x = np.concatenate([R[k] for k in names]); r = np.c_[np.searchsorted(t, x[:, 0]), np.searchsorted(t, x[:, 1] - 300), x[:, 4], x[:, 5], x[:, 6], x[:, 2]]; return r[np.argsort(r[:, 0], kind="stable")]

if __name__ == "__main__":
    R, (t, o, c) = gt.family(sys.argv[1], "GOLD")
    for k, x in R.items(): x[:, 6] = o[np.searchsorted(t, x[:, 0])]
    SETS = {"ICC H4 50%": ["ICC H4 50% k2"], "Ausbruch H1 55": ["Ausbruch H1 55"], "beide": ["ICC H4 50% k2", "Ausbruch H1 55"], "ICC 38+50+62 + Ausbruch 55+100": ["ICC H4 38% k2", "ICC H4 50% k2", "ICC H4 62% k2", "Ausbruch H1 55", "Ausbruch H1 100"]}
    print("Stop in $ je Unze (= Risiko bei 0,01 Lot), Median / 90 %")
    for k in ("ICC H4 50% k2", "Ausbruch H1 55"): print(f"  {k:16s}", "  ".join(f"{n}: {np.median(q):.0f} / {np.quantile(q, .9):.0f}" for n, a, b in gt.PER + [("2026", ts(2026), ts(2026, 12))] for q in (R[k][(R[k][:, 0] >= a) & (R[k][:, 0] < b), 5],)))
    def run(E, a, b, *z, yrs=1):
        q = [sim(t, c, E, np.searchsorted(t, s), np.searchsorted(t, s + yrs * 365 * DAY), *z) for s in range(a, b - yrs * 365 * DAY + 1, 14 * DAY)]; return np.array(q)
    for ml, title in ((1e-6, "OHNE Mindestlot (Theorie, oder grosses Konto)"), (1., "5K-Konto mit Mindestlot 0,01")):
        print(f"\n{title}. Start alle 2 Wochen, 1 Jahr. best. / gerissen / mind. 1 Payout / mind. 3 / Mittel $ / Tage")
        for nm, ks in SETS.items():
            E = events(R, ks, t)
            for rc, rf in ((.5, .5), (1., .75)):
                print(f"  {nm:32s} {rc:.2f}%", "  ".join(f"[{n}] {np.mean(q[:, 1] >= 0):3.0%} {np.mean(q[:, 0] == 1):3.0%} {np.mean(q[:, 2] > 0):3.0%} {np.mean(q[:, 2] > 2):3.0%} {q[:, 3].mean():4.0f} {np.median(q[q[:, 1] >= 0, 1]) if (q[:, 1] >= 0).any() else 0:3.0f}" for n, a, b in gt.PER for q in (run(E, a, b, rc, rf, 5., 5000., 5000., 5255., ml, 5, False),)))
    print("\nRettung: 5K-Konto, noch 60 $ bis zum Gesamtlimit (Kontostand 4760, Ziel 5250), 1 Jahr, alle Starts 2020-26")
    for nm in ("ICC H4 50%", "Ausbruch H1 55", "beide"):
        for div in (5., 3., 2., 1.):
            for ml in (1e-6, 1.):
                q = run(events(R, SETS[nm], t), ts(2020), ts(2026, 12), 1., .75, div, 4760., 5000., 5255., ml, 3, False); print(f"  {nm:16s} Risiko hoechstens 1/{div:.0f} vom Rest, {'mit Mindestlot ' if ml == 1 else 'ohne Mindestlot'}: bestanden {np.mean(q[:, 1] >= 0):3.0%}  verloren {np.mean((q[:, 0] == 1) & (q[:, 1] < 0)):3.0%}  verpasste Trades {q[:, 4].mean():.0f}")
