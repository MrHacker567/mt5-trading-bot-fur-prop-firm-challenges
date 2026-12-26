"""Echte XAUUSD-Ticks (Dukascopy, Geld/Brief) zu M5: m5.csv aus Mittelkurs, flow.csv aus Ticks (Volumen = Tickzahl, Delta = Auf- minus Abticks).
python3 gold_ticks.py ZIEL ORDNER...   Quellen: github.com/Touhid-HZ/xauusd-tick-data-JAHR und github.com/FX-Data/FX-Data-XAUUSD-DS"""
import sys, os, glob, polars as pl
out = sys.argv[1]; files = sorted(f for d in sys.argv[2:] for q in ("XAUUSD_*.csv.gz", "*_ticks.csv") for f in glob.glob(f"{d}/**/{q}", recursive=True) if os.path.getsize(f)); os.makedirs(out, exist_ok=True); new = files[0].endswith(".gz"); parts = []; bad = 0
step = 1 if new else 200
for i in range(0, len(files), step):
    if new: d = pl.read_csv(files[i], infer_schema=False).select("timestamp", pl.col("ask", "bid").cast(pl.Float64, strict=False)); bad += d.null_count().sum_horizontal().item(); d = d.drop_nulls(); fmt = "%Y-%m-%d %H:%M:%S%.f"
    else: d = pl.concat([pl.read_csv(f, has_header=False, new_columns=["timestamp", "bid", "ask", "a", "b"], schema_overrides=[pl.String] + [pl.Float64] * 4).select("timestamp", pl.col("ask") * 100, pl.col("bid") * 100) for f in files[i:i + step]]); fmt = "%Y.%m.%d %H:%M:%S%.f"
    d = d.with_columns(pl.col("timestamp").str.to_datetime(fmt, time_unit="ms")).sort("timestamp").filter((pl.col("bid") > 500) & (pl.col("ask") >= pl.col("bid")))
    d = d.with_columns(((pl.col("ask") + pl.col("bid")) / 2).alias("m"), (pl.col("ask") - pl.col("bid")).alias("s"))
    parts.append(d.with_columns(pl.col("m").diff().sign().fill_null(0).alias("u")).group_by((pl.col("timestamp").dt.epoch("s") // 300 * 300).alias("t")).agg(
        pl.col("m").first().alias("o"), pl.col("m").max().alias("h"), pl.col("m").min().alias("l"), pl.col("m").last().alias("c"), pl.len().alias("n"), pl.col("u").sum().alias("d"), pl.col("s").median().alias("sp")))
x = pl.concat(parts).sort("t").group_by("t", maintain_order=True).agg(pl.col("o").first(), pl.col("h").max(), pl.col("l").min(), pl.col("c").last(), pl.col("n").sum(), pl.col("d").sum(), pl.col("sp").median())
r = lambda c: pl.col(c).round(3)
x.select("t", r("o"), r("h"), r("l"), r("c")).write_csv(out + "/m5.csv", separator=" ", include_header=False)
x.select("t", "n", "d").write_csv(out + "/flow.csv", separator=" ", include_header=False)
y = x.with_columns(pl.from_epoch("t").dt.year().alias("y")).group_by("y").agg(pl.len(), pl.col("sp").median(), (pl.col("sp") / pl.col("c") * 100).median().alias("spread_pct"), pl.col("l").min(), pl.col("h").max()).sort("y"); print(out, "unlesbare Werte:", bad, y)
