"""NAS100-M1 (github.com/Darthh/Nasdaq-QQQ-Options-Data, Quelle HistData/Dukascopy) zu M1 und M5 in UTC. python3 ndx_data.py ORDNER data/ndx"""
import sys, glob, json, polars as pl
src, out = sys.argv[1:3]
d = pl.concat([pl.read_parquet(f).select("time", *(pl.col(c).cast(pl.Float64) for c in ("open", "high", "low", "close"))) for f in sorted(glob.glob(f"{src}/nas100-m1/*/*.parquet"))]).unique("time").sort("time")
d = d.with_columns(pl.col("time").dt.replace_time_zone("America/New_York", ambiguous="earliest", non_existent="null").dt.epoch("s").alias("t")).drop_nulls().unique("t").sort("t")
r = lambda c: pl.col(c).round(3)
d.select("t", r("open"), r("high"), r("low"), r("close")).write_csv(out + "/m1.csv", separator=" ", include_header=False)
m = d.group_by((pl.col("t") // 300 * 300).alias("g"), maintain_order=True).agg(r("open").first(), r("high").max(), r("low").min(), r("close").last(), pl.len().alias("n"))
m.select("g", "open", "high", "low", "close").write_csv(out + "/m5.csv", separator=" ", include_header=False); m.select("g", "n", pl.lit(0).alias("d")).write_csv(out + "/flow.csv", separator=" ", include_header=False)
print(d.height, d["time"].min(), d["time"].max(), d["close"].first(), d["close"].last())
s = json.load(open(src + "/spread_samples.json")); print({k: (type(v).__name__, str(v)[:160]) for k, v in list(s.items())[:8]})
