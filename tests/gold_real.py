"""Alle Konzepte auf echtem XAUUSD (Dukascopy-Ticks, echter Spread). python3 gold_real.py data [negativ]
Auswahl 2023 bis Mitte 2024, Pruefung bis Mitte 2025, danach Holdout und der nie benutzte Zeitraum 2015-18."""
import sys, pickle, numpy as np, lab, smc
from lab import ts, tstat, DAY
A, B, C, D = ts(2023, 2), ts(2024, 7), ts(2025, 7), ts(2026, 12)
def grid(folder, cost):
    lab.MARKETS = {"GOLD": (folder, cost, .06, .01)}; smc.MARKETS = {"GOLD": (folder, cost, .06, .01)}
    r1, t1 = lab.run(sys.argv[1]); r2, t2 = smc.run(sys.argv[1], ("GOLD",)); return [" ".join(r[1:]) for r in r1 + r2], t1 + t2
part = lambda x, a, b: x[(x[:, 0] >= a) & (x[:, 0] < b), 2]
if __name__ == "__main__":
    if "negativ" in sys.argv:  # Ziel kleiner als Stop
        smc.EXITS = {f"{q}R": (q, False) for q in (.25, .5, .75)}; lab.EXITS = lambda H: {f"{q}R": (1.5, q, False, H, False) for q in (.25, .5, .75)} | {f"{q}R weit": (3., q, False, H, False) for q in (.25, .5)}
    rows, tr = grid("gold", .00018); r2, old = grid("gold_alt", .00025); assert rows == r2
    X = [part(x, A, B) for x in tr]; V = [part(x, B, C) for x in tr]; H = [part(x, C, D) for x in tr]; O = [x[:, 2] for x in old]
    ok = [i for i in range(len(rows)) if len(X[i]) >= 40]; T = {i: tstat(X[i]) for i in ok}; top = max(T.values())
    print(f"{len(rows)} Kombinationen, {len(ok)} mit mindestens 40 Trades. Im Plus: {np.mean([X[i].mean() > 0 for i in ok]):.0%}. Bester t-Wert {top:.2f}")
    W = (B - A) // (7 * DAY) + 1; M = np.array([np.bincount(((tr[i][(tr[i][:, 0] >= A) & (tr[i][:, 0] < B), 0] - A) // (7 * DAY)).astype(int), X[i] - X[i].mean(), W) for i in ok]); sd = np.sqrt((M ** 2).sum(1)); rng = np.random.default_rng(1)
    mx = np.array([((M @ np.bincount(rng.integers(0, W, W), minlength=W)) / sd).max() for _ in range(500)]); print(f"Bester t-Wert durch reinen Zufall: Median {np.median(mx):.2f}, 95 % unter {np.quantile(mx, .95):.2f}, p = {np.mean(mx >= top):.2f}\n")
    m = lambda Z, ix: f"{np.mean([Z[i].mean() for i in ix if len(Z[i])]):+.3f}R"
    print("Mittel je Konzept               Auswahl    Pruefung   Holdout    2015-18")
    for con in ("ICC", "SMC", "ICT Sweep+MSS", "nur Delta", "nur CVD", "nur Absorption"):
        for fl in (("ohne", " - "), ("mit Orderflow", None)):
            ix = [i for i in ok if f" {con}" in rows[i] and " k" in rows[i] or con.startswith("nur") and con in rows[i]]
            of = lambda i: any(q in rows[i] for q in ("Delta bestaetigt", "CVD-Div", "Absorption"))
            ix = [i for i in ix if con.startswith("nur") or of(i) == (fl[0] != "ohne")]
            if con.startswith("nur") and fl[0] == "ohne": continue
            if ix: print(f"  {con:16s} {fl[0]:13s} {m(X, ix)}   {m(V, ix)}   {m(H, ix)}   {m(O, ix)}   ({len(ix)})")
    sel = [i for i in ok if T[i] > 1.65]; good = [i for i in sel if len(V[i]) >= 15 and tstat(V[i]) > 1]; hold = [i for i in good if tstat(H[i]) > 1]; fin = [i for i in hold if tstat(O[i]) > 1]
    print(f"\nRunde 1: {len(sel)} (Zufall etwa {len(ok) * .05:.0f}) -> Runde 2: {len(good)} (Zufall etwa {len(sel) * .16:.0f}) -> Holdout: {len(hold)} -> auch 2015-18: {len(fin)}")
    for i in sorted(good, key=lambda i: -(min(tstat(H[i]), tstat(O[i])) if len(O[i]) else -9))[:22]:
        print(f"  {rows[i]:62s} " + " | ".join(f"{Z[i].mean() if len(Z[i]) else 0:+.2f}R t{tstat(Z[i]):+.1f} n{len(Z[i])}" for Z in (X, V, H, O)))
    for q in sorted({r.split()[-1] for r in rows}):
        ix = [i for i in ok if rows[i].split()[-1] == q]; print(f"  Ausstieg {q:10s} Trefferquote {np.mean([(X[i] > 0).mean() for i in ix]):.0%}  Auswahl {m(X, ix)}  Pruefung {m(V, ix)}  Holdout {m(H, ix)}  2015-18 {m(O, ix)}")
    pickle.dump((rows, tr, old, good, hold, fin), open("build/gold_real.pkl", "wb"))
