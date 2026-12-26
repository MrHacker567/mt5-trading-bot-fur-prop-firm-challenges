"""Macht aus den Binance-ZIPs m5.csv (Zeit O H L C) und flow.csv (Zeit Volumen Delta).
Delta = Volumen aktiver Kaeufer minus Volumen aktiver Verkaeufer."""
import sys, glob, zipfile, io, csv
d = sys.argv[1]; n = prev = gaps = 0
with open(d + "/m5.csv", "w") as out, open(d + "/flow.csv", "w") as flow:
    for f in sorted(glob.glob(d + "/*.zip")):
        z = zipfile.ZipFile(f)
        for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
            if not r[0].isdigit(): continue
            t = int(r[0]); t = t // 1000000 if t > 10**14 else t // 1000
            if t <= prev: continue
            gaps += bool(prev and t - prev > 300); prev = t; n += 1
            out.write(f"{t} {r[1]} {r[2]} {r[3]} {r[4]}\n"); flow.write(f"{t} {r[5]} {2 * float(r[9]) - float(r[5]):.6f}\n")
print(n, "Kerzen, Luecken:", gaps)
