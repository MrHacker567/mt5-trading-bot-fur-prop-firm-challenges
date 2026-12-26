#!/usr/bin/env bash
# Laedt oeffentliche M5-Kerzen (Binance) nach tests/data: BTCUSDT, PAXGUSDT (Ersatzkurs fuer Gold) und ETHUSDT (Kontrollmarkt)
set -euo pipefail
cd "$(dirname "$0")"
BASE=https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot/monthly/klines
for pair in btc:BTCUSDT paxg:PAXGUSDT eth:ETHUSDT; do
  dir=data/${pair%%:*}; sym=${pair##*:}; mkdir -p "$dir"
  for y in 2021 2022 2023 2024 2025 2026; do for m in 01 02 03 04 05 06 07 08 09 10 11 12; do echo "$y-$m"; done; done |
    xargs -P 16 -I{} sh -c "curl -s -f -m 60 -o $dir/{}.zip $BASE/$sym/5m/$sym-5m-{}.zip || rm -f $dir/{}.zip"
  python3 conv.py "$dir"
done
