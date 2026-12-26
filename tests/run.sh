#!/usr/bin/env bash
# Kompiliert den Bot-Code gegen nachgebaute MT5-Funktionen und startet Pruefungen und Backtests.
# Ersetzt weder den MetaEditor noch den MT5-Strategietester.
set -euo pipefail
cd "$(dirname "$0")"
[ -f data/btc/m5.csv ] && [ -f data/paxg/m5.csv ] || ./download.sh
mkdir -p build
sed -E 's/^#property.*//;s/^#include.*//;s/^input group.*//;s/^input //;s/const MqlRates &r\[\]/const Arr<MqlRates> \&r/;s/^( *)(char|string|MqlRates) +(\w+)\[\];/\1Arr<\2> \3;/' ../PropGuardBot.mq5 > build/ea.inc
for f in harness combo us100; do g++ -std=c++20 -O2 -w -Ibuild "$f.cpp" -o "build/$f"; done
echo "== Risiko-Waechter"
./build/harness data/btc/m5.csv check 0.0003 2 0 1 0.5
echo "== Backtest: 1=nur Gold, 2=nur BTC am Wochenende, 3=beides (Spread 0,01 % / 0,03 %)"
for use in 1 2 3; do ./build/combo data/paxg/m5.csv data/btc/m5.csv C 0.0001 0.0003 2 0 1 0.5 "$use" & done; wait
if [ -f data/ndx/m5.csv ]; then echo "== US100 Noise Area mit echtem Bot-Code (Spread 2 Punkte)"; ./build/us100 data/ndx/m5.csv 2.0 edge & ./build/us100 data/ndx/m5.csv 2.0 firm & wait; fi
