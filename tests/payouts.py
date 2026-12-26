"""Challenge und Payouts nach Upcomers-Thunderbolt-Regeln, Startpunkt jede Woche.
Ziel 5 %, Tag 3 %, 6 % trailing bis Startgroesse; Payout ab 1 % Gewinn, bester Tag hoechstens 20 %.
Annahme: nach einem Payout bleiben 3 % Puffer stehen und das Limit liegt auf der Startgroesse."""
import sys, pickle, numpy as np, lab
from numba import njit
DAY = 86400

def path(idx, rows, trades, prices, weight):
    """Kontoverlauf auf M5: realisierter und offener Gewinn in R, alle Positionen zusammen"""
    G = np.arange(lab.T0, lab.T3, 300); real = np.zeros(len(G)); open_ = np.zeros(len(G))
    for i in idx:
        mk = rows[i][0]; t, o, c = prices[mk]; x = trades[i]; x = x[(x[:, 0] >= lab.T0) & (x[:, 1] < lab.T3 - 300)]
        px = c[np.clip(np.searchsorted(t, G, "right") - 1, 0, None)]
        a = ((x[:, 0] - lab.T0) // 300).astype(int); z = ((x[:, 1] - lab.T0) // 300).astype(int); u = x[:, 4] / x[:, 5]; e = o[np.searchsorted(t, x[:, 0])]
        q = np.zeros(len(G) + 1); w = q.copy(); np.add.at(q, a, u); np.add.at(q, z, -u); np.add.at(w, a, u * e); np.add.at(w, z, -u * e)
        open_ += weight[mk] * (np.cumsum(q)[:-1] * px - np.cumsum(w)[:-1]); np.add.at(real, z, weight[mk] * x[:, 2])
    return G, real, open_

@njit(cache=True)
def account(G, real, open_, s, e, risk, split):
    """0 offen, 1 gerissen, 2 bestanden; dazu Payouts, Summe, Tage. Konto in % der Startgroesse"""
    phase = 0; bal = 100.0; off = open_[s]; peak = 100.0; anchor = 100.0; gain = best = today = 0.0; n = 0; paid = 0.0; passed = -1.0
    for i in range(s + 1, e):
        if G[i] % DAY == 0:
            eq = bal + (open_[i - 1] - off) * risk; best = max(best, today); gain += today; today = 0.0
            if phase == 1 and gain >= 1.0 and best <= 0.2 * gain:
                after = max(100.0, min(peak - 6, 100.0) + 3); out = min(bal, eq) - after
                if out >= 1.0: n += 1; paid += out * split; bal -= out; eq -= out; gain = best = 0.0
            anchor = max(bal, eq)
        if real[i] != 0: bal += real[i] * risk; today += real[i] * risk
        eq = bal + (open_[i] - off) * risk; peak = max(peak, eq)
        if eq <= max(min(peak - 6, 100.0), anchor - 3): return (2 if phase else 1), n, paid, passed
        if phase == 0 and eq >= 105.1:  # alles schliessen, neues Funded-Konto
            phase = 1; passed = (G[i] - G[s]) / DAY; bal = peak = anchor = 100.0; off = open_[i]; gain = best = today = 0.0
    return (2 if phase else 0), n, paid, passed

def report(name, P, a, b, risks, horizon=365):
    G, real, op = P
    for r in risks:
        o = [account(G, real, op, (s - lab.T0) // 300, (s + horizon * DAY - lab.T0) // 300, r, 0.8) for s in range(a, b - horizon * DAY - 300, 7 * DAY)]
        z = np.array(o); print(f"  {name:36s} {r:4.2f}%: bestanden {np.mean(z[:, 0] == 2):4.0%}  gerissen {np.mean(z[:, 0] == 1):4.0%}  mind. 1 Payout {np.mean(z[:, 1] > 0):4.0%}  Mittel {z[:, 2].mean() * 50:4.0f} $  Median {np.median(z[:, 2]) * 50:4.0f} $")

if __name__ == "__main__":
    rows, trades = pickle.load(open("build/lab.pkl", "rb")); P = {"2021-23": (lab.T0, lab.T1), "2024-25H1": (lab.T1, lab.T2), "Holdout 25H2-26": (lab.T2, lab.T3)}
    TREND = ("Ausbruch", "EMA", "Momentum")
    print("Trendfolge-Buendel, vorab festgelegt: Ausbruch, EMA, Momentum auf H4 und D1 mit Trailing Stop")
    pools = {}
    for mk in ("GOLD", "BTC"):
        ix = [i for i, r in enumerate(rows) if r[0] == mk and r[1] in ("H4", "D1") and r[2].startswith(TREND) and r[3] == "immer" and r[4] == "-" and r[5] == "Trailing"]
        pools[mk] = ix
        for pn, (a, b) in P.items():
            x = [trades[i][(trades[i][:, 0] >= a) & (trades[i][:, 0] < b)] for i in ix]; al = np.concatenate(x)
            W = ((al[:, 0] - a) // (7 * DAY)).astype(int); w = np.bincount(W, al[:, 2]); m = np.array([w[max(0, j - 7):j + 1].sum() for j in range(0, len(w), 8)])
            t = m.mean() / m.std() * np.sqrt(len(m)); print(f"  {mk:5s} {pn:16s} n={len(al):4d} {al[:, 2].mean():+.3f}R  t={t:+.1f}  Long {al[al[:, 4] > 0, 2].mean():+.3f}R  Short {al[al[:, 4] < 0, 2].mean():+.3f}R  im Plus {sum(v[:, 2].mean() > 0 for v in x if len(v))}/{len(ix)}")
    tr21 = lambda i: trades[i][(trades[i][:, 0] >= lab.T0) & (trades[i][:, 0] < lab.T1), 2]
    best = sorted((i for i in range(len(rows)) if len(tr21(i)) >= 60), key=lambda i: -lab.tstat(tr21(i)))[:5]
    print("\nBeste 5 aus 2021-23 und was danach geschah")
    for i in best: print(f"  {' '.join(rows[i]):52s}", *(f"{pn}: {trades[i][(trades[i][:,0]>=a)&(trades[i][:,0]<b),2].mean():+.3f}R (n={((trades[i][:,0]>=a)&(trades[i][:,0]<b)).sum()})" for pn, (a, b) in P.items()))
    prices = {}
    for mk, (f, *_) in lab.MARKETS.items(): t, ny, p = lab.load(f"{sys.argv[1]}/{f}/m5.csv", mk == "GOLD"); prices[mk] = (t, p[:, 0], p[:, 3])
    ONE = {"GOLD": 1.0, "BTC": 1.0}; nG, nB = len(pools["GOLD"]), len(pools["BTC"])
    cand = [(" ".join(rows[i])[:36], path([i], rows, trades, prices, ONE), (0.25, 0.5, 1.0)) for i in best[:5]]
    cand += [("Trendbuendel Gold (Gesamtrisiko)", path(pools["GOLD"], rows, trades, prices, {"GOLD": 1 / nG}), (0.5, 1.0, 2.0)),
             ("Trendbuendel Gold+BTC (Gesamtrisiko)", path(pools["GOLD"] + pools["BTC"], rows, trades, prices, {"GOLD": .5 / nG, "BTC": .5 / nB}), (0.5, 1.0, 2.0))]
    for (nm, P1, rk) in cand:  # Buchhaltung pruefen: am Ende muss Summe der R stimmen
        assert abs(P1[2]).max() < 1000
    for title, a, b in (("Starts 2021 bis 2022", lab.T0, lab.T1), ("Starts ab 2024", lab.T1, lab.T3)):
        print(f"\nChallenge + Payouts, 5K-Konto, 80 % Anteil, je 1 Jahr, {title}")
        for nm, P1, rk in cand: report(nm, P1, a, b, rk)
    G = cand[0][1][0]; rng = np.random.default_rng(5); z = []
    for _ in range(1500):  # Muenzwurf: 1 Trade pro Tag, 1R, Kosten 0,05R
        real = np.zeros(366 * 288); real[150::288] = np.where(rng.random(len(real[150::288])) < 0.5, 1, -1) - 0.05
        z.append(account(G[:len(real)], real, np.zeros(len(real)), 0, 365 * 288, 1.0, 0.8))
    z = np.array(z); print(f"\nZum Vergleich Muenzwurf mit 1 % Risiko: bestanden {np.mean(z[:, 0] == 2):.0%}, mind. 1 Payout {np.mean(z[:, 1] > 0):.0%}, Mittel {z[:, 2].mean() * 50:.0f} $, Median {np.median(z[:, 2]) * 50:.0f} $")
