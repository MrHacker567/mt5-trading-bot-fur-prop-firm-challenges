"""Veroeffentlichte Gold-Ideen auf XAUUSD 2011-26 (Exness). Regeln vorab festgelegt. python3 gold_ideas.py data"""
import sys, numpy as np, lab, noise
from datetime import date, timedelta
COST = 0.40  # $ je Unze Hin+Rueck: Spread, 5 $ Kommission je Lot, Slippage
ER = (("2011-15", 2011, 2016), ("2016-19", 2016, 2020), ("2020-23", 2020, 2024), ("2024-26", 2024, 2027)); sh = lambda u: u.mean() / u.std() * 252 ** .5 if len(u) > 30 and u.std() > 0 else 0
def line(nm, y, u): print(f"  {nm:44s}" + "".join(f"  {sh(u[(y >= a) & (y < b)]):+5.2f}" for _, a, b in ER) + f"   alles {sh(u):+.2f} (t {u.mean() / u.std() * len(u) ** .5:+.1f})")
yr = lambda days: np.array([(date(1970, 1, 1) + timedelta(int(q))).year for q in days])
if __name__ == "__main__":
    f = sys.argv[1] + "/xau/m1.csv"; print("Sharpe nach Kosten                              " + "  ".join(n for n, *_ in ER))
    print("Noise Area, Originalregeln, verschiedene Sitzungen (New York)")
    for nm, st, sz in (("09:30-16:00 (US-Aktien)", 570, 390), ("08:20-13:30 (COMEX)", 500, 310), ("08:00-17:00", 480, 540), ("03:00-12:00 (London)", 180, 540), ("03:00-17:00", 180, 840), ("18:00-17:00 (ganzer Tag)", 1080, 1380)):
        days, O, H, L, C, A = noise.sessions(f, st, sz, .93); n = len(days); mv = np.abs(C / O[:, :1] - 1); sig = np.full_like(mv, np.nan)
        for d in range(14, n): sig[d] = mv[d - 14:d].mean(0)
        pc = np.r_[np.nan, C[:-1, -1]]; r = C[:, -1] / pc - 1; vol = np.full(n, np.nan)
        for d in range(16, n): vol[d] = r[d - 14:d].std()
        for mult in (1., 1.5):
            P, T = noise.play(O, H, L, C, A, sig, pc, COST, mult, np.zeros(n)); u = np.nan_to_num(P[:, -1] / O[:, 0] / vol); line(f"{nm} x{mult} ({len(T) / n:.1f} Trades/Tag)", yr(days), u)
    days, O, H, L, C, A = noise.sessions(f, 1086, 1373, .85); y = yr(days + 1); wd = (days + 1 + 4) % 7; W = {"Mo": 1, "Di": 2, "Mi": 3, "Do": 4, "Fr": 5}; v = np.abs(C[:, -1] / O[:, 0] - 1).mean()
    print("Tage je Zeitraum", [int(((y >= a) & (y < b)).sum()) for _, a, b in ER])
    print("Wochentag long, 18:00 bis 17:00")
    for k, w in W.items(): m = wd == w; line(k, y[m], C[m, -1] / O[m, 0] - 1 - COST / O[m, 0])
    print("Tageszeit long (umgekehrtes Vorzeichen ohne Kosten = short)")
    for nm, a, b in (("Asien 18:00-03:00", 0, 540), ("Asien 20:00-02:00", 120, 480), ("London 03:00-08:00", 540, 840), ("NY 08:00-12:00", 840, 1080), ("nach London-Fix 10:00-13:00", 960, 1140), ("NY Nachmittag 13:00-17:00", 1140, 1379)):
        b = min(b, C.shape[1]); g = C[:, b - 1] / O[:, a] - 1; line(nm + " long", y, g - COST / O[:, 0]); line(nm + " short", y, -g - COST / O[:, 0])
    print("Intraday-Momentum: Richtung der ersten Haelfte, gehandelt bis Tagesende")
    for nm, a, b in (("bis 08:00, dann bis 17:00", 840, 1379), ("bis 10:00, dann bis 17:00", 960, 1379), ("bis 12:00, dann bis 17:00", 1080, 1379)): s = np.sign(C[:, a - 1] / O[:, 0] - 1); line(nm, y, s * (C[:, min(b, C.shape[1] - 1)] / O[:, a] - 1) - COST / O[:, 0])
    c = C[:, -1]; r = np.r_[0, c[1:] / c[:-1] - 1]; vol = np.array([r[max(0, i - 30):i].std() if i > 30 else np.nan for i in range(len(r))])
    print("Trendfolge taeglich (Position am Schluss, Swap 6 %/Jahr long, 1 % short)")
    ens = np.zeros(len(c))
    for k in (20, 60, 120, 250):
        s = np.r_[np.zeros(k), np.sign(c[k:] / c[:-k] - 1)]; p = np.r_[0, s[:-1]]; ens += s / 4
        line(f"Momentum {k} Tage", y, np.nan_to_num((p * r - np.where(p > 0, .06, .01) / 252 * np.abs(p) - np.abs(np.diff(p, prepend=0)) * COST / 2 / c) / vol))
    p = np.r_[0, ens[:-1]]; line("Momentum-Buendel", y, np.nan_to_num((p * r - np.where(p > 0, .06, .01) / 252 * np.abs(p) - np.abs(np.diff(p, prepend=0)) * COST / 2 / c) / vol)); line("immer long (zum Vergleich)", y, np.nan_to_num((r - .06 / 252) / vol))
