#!/usr/bin/env bash
# Uebersetzt den Bot-Code samt nachgebauten MT5-Funktionen nach tests/build
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p build
sed -E 's/^#property.*//;s/^#include.*//;s/^input group.*//;s/^input //;s/const MqlRates &r\[\]/const Arr<MqlRates> \&r/;s/^( *)(char|string|MqlRates|MqlCalendarValue) +(\w+)\[\];/\1Arr<\2> \3;/;1i #include "../mt5_extra.h"' ../PropGuardBot.mq5 > build/ea.inc
# C++ braucht Vorabdeklarationen, MQL5 nicht
sed -i 's/^void ManagePosition(ulong ticket)/void TrailStop(ulong ticket);\n&/;s/^void UpdateState()/double FirmTotalFloor();\n&/;s/^void CheckTrend()/void OpenGold(int sig, double dist, bool target);\n&/;s/ArrayInitialize(g_factoryBar, 0)/ArrayInitialize(g_factoryBar, 0L)/' build/ea.inc
for f in harness combo us100; do g++ -std=c++20 -O2 -w -Ibuild "$f.cpp" -o "build/$f" & done; for j in $(jobs -p); do wait "$j"; done
