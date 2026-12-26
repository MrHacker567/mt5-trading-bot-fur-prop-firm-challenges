"""ICC, SMC, ICT und Rejection Block auf NAS100. Auswahl 2016-19, Pruefung 2020-22, Holdout 2023-26. python3 ndx_ict.py data"""
import sys, numpy as np, smc
from lab import ts, tstat
smc.MARKETS = {"NDX": ("ndx", .0001, .06, .02)}; smc.SETUPS |= {f"RB {int(p * 100)}% nach Sweep{n}": (4, p, n) for p in (.5, 1.) for n in (12, 50)}
smc.EXITS = {"0.5R": (.5, False), "1R": (1., False), "2R": (2., False), "4R": (4., False)}
rows, tr = smc.run(sys.argv[1], ("NDX",)); keep = [i for i, r in enumerate(rows) if r[5] == "-" and not r[2].startswith("nur") and r[3] != "Wochenende"]
P = [(ts(2016), ts(2020)), (ts(2020), ts(2023)), (ts(2023), ts(2026, 12))]; Z = {i: [tr[i][(tr[i][:, 0] >= a) & (tr[i][:, 0] < b), 2] for a, b in P] for i in keep}
ok = [i for i in keep if len(Z[i][0]) >= 60]; print(len(ok), f"Varianten. Im Plus 2016-19: {np.mean([Z[i][0].mean() > 0 for i in ok]):.0%}")
for con in ("ICC", "SMC", "ICT", "RB"):
    ix = [i for i in ok if rows[i][2].startswith(con)]; print(f"  {con:4s} ({len(ix):3d})  " + "  ".join(f"{np.mean([Z[i][k].mean() for i in ix if len(Z[i][k])]):+.3f}R" for k in range(3)))
s1 = [i for i in ok if tstat(Z[i][0]) > 1.65]; s2 = [i for i in s1 if tstat(Z[i][1]) > 1]; s3 = [i for i in s2 if tstat(Z[i][2]) > 1]
print(f"Runde 1: {len(s1)} (Zufall {len(ok) * .05:.0f}) -> Runde 2: {len(s2)} -> Holdout: {len(s3)}")
nyam = sorted((i for i in ok if rows[i][2].startswith("RB") and rows[i][3] == "NY AM" and rows[i][1] in ("M5", "M15") and "k2" in rows[i][2]), key=lambda i: -tstat(Z[i][0]))
print("Rejection Block in deiner NY-AM-Session, beste 6 aus 2016-19:")
for i in nyam[:6] + s2[:10]: print("  " + " ".join(rows[i][1:]).ljust(56), " | ".join(f"{q.mean() if len(q) else 0:+.2f}R t{tstat(q):+.1f} n{len(q)}" for q in Z[i]))
