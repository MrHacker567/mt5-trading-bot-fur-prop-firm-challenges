"""XAUUSD M1 von Exness (github.com/Best6626840/xauusd-m1-data, 2011 bis August 2015 aus Dukascopy nachgebildet) zu Mittelkurs-M1/M5 in UTC.
python3 xau_data.py ORDNER data/xau   (ORDNER enthaelt data/XAUUSDm_M1_JAHR.csv.gz)"""
import sys, glob, polars as pl
src, out = sys.argv[1:3]
d = pl.concat([pl.read_csv(f, infer_schema=False).select(pl.col("time_utc").str.to_datetime("%Y-%m-%d %H:%M:%S").dt.epoch("s").alias("t"), *(pl.col(c).cast(pl.Float64) for c in ("open", "high", "low", "close", "tick_volume", "spread_avg"))) for f in sorted(glob.glob(src + "/data/XAUUSDm_M1_2*.csv.gz"))]).drop_nulls().unique("t").sort("t")
h = pl.col("spread_avg") / 2000  # Punkte zu 0,001 $; halber Spread zum Geldkurs
d = d.with_columns(*((pl.col(c) + h).round(3) for c in ("open", "high", "low", "close")), (pl.col("spread_avg") / 1000).alias("sp"))
d.select("t", "open", "high", "low", "close").write_csv(out + "/m1.csv", separator=" ", include_header=False)
m = d.group_by((pl.col("t") // 300 * 300).alias("g"), maintain_order=True).agg(pl.col("open").first(), pl.col("high").max(), pl.col("low").min(), pl.col("close").last(), pl.col("tick_volume").sum().alias("v"), pl.col("sp").mean())
m.select("g", "open", "high", "low", "close").write_csv(out + "/m5.csv", separator=" ", include_header=False)
m.select("g", "v", pl.lit(0).alias("d")).write_csv(out + "/flow.csv", separator=" ", include_header=False)
y = d.with_columns(pl.from_epoch("t").dt.year().alias("y")).group_by("y").agg(pl.len().alias("n"), pl.col("sp").median().round(3), (pl.col("sp") / pl.col("close") * 1e4).median().round(2).alias("spread_bp"), pl.col("close").first().alias("start"), pl.col("close").last().alias("ende")).sort("y")
with pl.Config(tbl_rows=30): print(y)
