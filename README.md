# MT5 Trading Bot für Prop-Firm-Challenges

`PropGuardBot.mq5` ist ein Expert Advisor für MetaTrader 5 mit striktem Risikoschutz (Tageslimit, Trailing-Gesamtlimit, Gewinnziel). Er handelt XAUUSD von Montag bis Freitag und BTCUSD am Wochenende.

> **Noch nicht für echte Orders geeignet.** Der Risikoschutz funktioniert in der Simulation, die Einstiegsstrategie macht dort aber Verlust. Keine Gewinngarantie.

- Einrichtung: [ANLEITUNG.md](ANLEITUNG.md)
- Handy-App: [app/README.md](app/README.md)
- Tests: `tests/run.sh` (braucht g++, python3, curl; lädt beim ersten Mal Kursdaten)
- Strategievergleich: `python3 tests/research.py tests/data` (braucht numpy)

## Stand der Tests
Simulation 2021 bis 2026, 5K-Konto, 0,5 % Risiko pro Trade, Limits 3 % / 6 % trailing, Ziel 5 %. Gold über den Ersatzkurs PAXG, Spreads geschätzt.

| Gehandelt | Challenge bestanden | Limit gerissen |
|---|---|---|
| Nur Gold | 11 % | 0 % |
| Nur BTC am Wochenende | 0 % | 0 % |
| Beides | 4 % | 0 % |

## Strategie-Labor
`tests/lab.py` vergleicht 3016 Kombinationen (Ausbruch, Sweep, FVG, ICT-Modell, EMA, Momentum, RSI, Bollinger, Uhrzeiten) auf Gold und BTC, inklusive Kosten.

- Auswahl mit 2021-23: Das beste Ergebnis (t = 1,97) ist schlechter als das, was reiner Zufall bei so vielen Versuchen liefert (t = 3,29).
- Prüfung mit 2024 bis Mitte 2025: keine Strategie bestätigt.
- Trendfolge auf Gold: Plus seit 2024, aber Minus 2021-23. Kein verlässlicher Vorteil.
- Payout-Simulation, Starts ab 2024: mit keinem der 7 geprüften Kandidaten ein Payout.

Ausführen (braucht numpy und numba): `cd tests && python3 lab_check.py data && python3 lab.py data && python3 payouts.py data`

Annahmen: Gold über PAXG, Spreads und Swaps geschätzt, Mindestlot nicht berücksichtigt, Kontoregeln nach einem Payout angenommen.

## ICC, SMC, ICT und Orderflow auf echtem Gold
`tests/gold_real.py` testet 4668 Kombinationen auf echtem XAUUSD (Dukascopy-Ticks mit Geld/Brief, 2023-26 und 2015-18), dazu alle Konzepte aus dem Strategie-Labor.

- 14 % im Plus, bester t-Wert 1,67 (reiner Zufall: 3,29). Keine Strategie übersteht die Prüfung.
- Orderflow-Filter (Delta, CVD-Divergenz, Absorption) verbessern das Ergebnis nicht. Auf Gold ist der Orderflow aus Auf- und Abticks geschätzt, auf BTC (`tests/smc.py`) stammt er aus echten Käufer-/Verkäufer-Volumen.

**Wichtig:** PAXG ist vor 2025 kein guter Goldersatz für schnelle Strategien, weil es kaum gehandelt wurde (Autokorrelation M5 etwa -0,2, echtes Gold 0). `tests/smc_check.py` zeigt das: Ein ICT-Setup gewinnt dort +0,36R und verliert auf echtem Gold. Die PAXG-Ergebnisse weiter oben sind deshalb nur grobe Anhaltspunkte.

Golddaten: `python3 tests/gold_ticks.py ZIEL ORDNER` (braucht polars), Quellen stehen in der Datei.

## Negatives RR
`tests/rr.py` und `tests/gold_real.py data negativ`: Mit echtem Vorteil helfen kleine Ziele beim Bestehen und bei der Best-Day-Regel deutlich. Ohne Vorteil machen die Kosten es schlechter als ein positives RR. Auf Gold waren 5 % von 2800 Varianten im Plus. Übrig blieb nur Gold-Momentum über 120 Tage: stark in der Rally 2023-26, Verlust 2015-18 (`tests/momentum_check.py`).

In MetaTrader 5 selbst wurde der Bot noch nicht kompiliert oder getestet.

Zugangsdaten gehören nie in dieses Repository.
