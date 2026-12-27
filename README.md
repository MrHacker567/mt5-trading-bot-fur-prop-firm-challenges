# MT5 Trading Bot für Prop-Firm-Challenges

`PropGuardBot.mq5` ist ein Expert Advisor für MetaTrader 5 mit striktem Risikoschutz (Tageslimit, Trailing-Gesamtlimit, Gewinnziel, Tagesgewinn-Deckel). Er handelt den US100 mit der Noise-Area-Strategie oder Gold mit einem ICC-Trendmodell. Für BTCUSD zeigt er nur Signale.

> **Erst auf Demo testen.** Orders sind ab Werk aus. Keine Gewinngarantie.

- Einrichtung: [ANLEITUNG.md](ANLEITUNG.md)
- Handy-App: [app/README.md](app/README.md)
- Tests: `tests/run.sh` (braucht g++, python3, curl; lädt beim ersten Mal Kursdaten)
- Strategievergleich: `python3 tests/research.py tests/data` (braucht numpy)

## US100 Noise Area
`tests/noise.py` prüft die veröffentlichte Strategie mit Originalregeln, `tests/us100.cpp` den echten Bot-Code samt Risikoschutz (Kosten 2 Punkte).

| Zeitraum | Sharpe | Starts bestanden | Limit gerissen | mind. 1 Payout |
|---|---|---|---|---|
| 2016-19 | -0,08 | 55 % | 0 % | 34 % |
| 2020-23 (Einstellungen gewählt) | +1,20 | 73 % | 0 % | 51 % |
| 2024-26 (nur geprüft) | +0,78 | 56 % | 0 % | 48 % |

Grenzen: statistisch nicht gesichert (t = 1,8 über alles), 2025 bei null, die Jahresfenster überlappen sich. Eine [unabhängige Prüfung auf SPY/ES](https://github.com/giovannibrusco/zarattini-2024-momentum-spy) sieht seit 2025 kaum noch einen Vorteil. Kontraktgröße, Spread und Regeln nach einem Payout sind Annahmen.

`tests/ndx_ict.py`: ICC, SMC, ICT und Rejection Block verlieren als feste Regeln auch auf dem US100.

Daten: `git clone https://github.com/Darthh/Nasdaq-QQQ-Options-Data`, dann `python3 tests/ndx_data.py Nasdaq-QQQ-Options-Data/nasdaq100 tests/data/ndx` (braucht polars).

## Gold ICC-Trend (H4)
`tests/gold_trend.py` (Regelfamilie, andere Märkte), `tests/gold_account.py` (Kontomodell mit Mindestlot), `tests/us100.cpp` mit `data/xau` (echter Bot-Code). Daten: [Exness-M1 2011-26](https://github.com/Best6626840/xauusd-m1-data), umgerechnet mit `tests/xau_data.py`.

- Bot-Code mit Stop 60 %: +0,23R je Trade bei 500 Trades, 13 von 16 Jahren im Plus (Minus 2013, 2015, 2021). Starts 2011-15 / 2016-19 / 2020-23 bestanden: 52 / 70 / 47 %, mind. 1 Payout: 25 / 10 / 8 % (mit Swap).
- Funded-Phase: elf Setups, eine Position, 3R-Ziel und 0,5 % Tagesdeckel (`tests/gold_payout.py`). Gewählt nach der Payout-Summe 2011-19. Payouts gibt es vor allem in Trendphasen.
- Stop, Risikoanteil und Deckel wurden mit 2011-19 gewählt (`tests/gold_tight.py`). Kleinere Zeitrahmen als H4 verlieren.
- Ohne Best-Day-Regel kämen deutlich mehr Payouts. Das Horizon-Programm ohne diese Regel ist trotzdem schlechter, weil 9 % Ziel und 3 % je Payout verlangt werden (`HORIZON=1`).
- Alle 9 Varianten der Familie sind über 2011-26 bei null oder im Plus. Einstieg 30 Minuten später ändert wenig.
- Vorsicht: Die Regel wurde nachträglich aus 3401 auswertbaren Kombinationen gefunden (t etwa 3). Auf US100 und BTC funktioniert sie nicht, auf ETH teilweise.

| Starts 2024-26, 1 Jahr | bestanden | gerissen | mind. 1 Payout |
|---|---|---|---|
| Gold 5K, Funded mit elf Setups und 3R-Ziel (ab 2.30) | 74 % | 0 % | 44 % |
| US100 5K | 56 % | 0 % | 48 % |
| US100 5K, 2 Jahre Zeit (nur 24 überlappende Starts) | 100 % | 0 % | 96 % |

Noise Area, Tageszeiten, Wochentage und Tagesmomentum bringen auf Gold keinen stabilen Vorteil (`tests/gold_ideas.py`).

## Strategie-Fabrik für Gold
`tests/factory.py` baut 25.080 Rezepte (Signal, Zeitrahmen, Sitzung, Trendfilter, Stop, Ausstieg), stellt nur mit 2016-21 ein und verwirft jedes, das an einer Prüfung scheitert:

| Stufe | übrig |
|---|---|
| gut in 2016-21 | 109 |
| 1. ungesehene Jahre (2011-15 und 2022-26) | 44 |
| 2. Kosten mal 1,5 | 44 |
| 3. besser als 95 % zufälliger Einstiege | 30 |
| 4. Nachbar-Einstellungen funktionieren auch | 30 |

- **Glückskontrolle** (`tests/factory_portfolio.py data glueck`): In 24 Durchläufen mit wertlosen Signalen bestanden im Mittel 8, höchstens 18 Rezepte die Prüfungen 1 und 2. Echt waren es 44.
- Die 30 sind eng verwandt (8 Familien): Trendfolge auf Gold, meist Ausbrüche, meist mit nachgezogenem Stop. Auch das ICC-Setup des Bots (H4, 50 %) ist dabei, mit etwas weiterem Stop.
- Fabrik-Modus im Bot (`InpStrategy` = Fabrik): Ausbrüche auf H1, M30 und M15. Bot-Code: etwa 80 Trades im Jahr, 12 von 16 Jahren im Plus. Starts 2024-26: 46 % bestanden, 36 % mit Payout, also schwächer als der Standard-Modus (74 % und 44 %).
- Alle Jahre sind jetzt zur Auswahl benutzt. Ein echter Beweis kann nur noch vom Demokonto kommen.

## Prüfbericht "Quality First" (M15 Richtung, M5 Bestätigung, M1 Einstieg, Score 0-100)
`tests/quality.py`. Indikatoren nur aus abgeschlossenen Kerzen. Kosten: Gold mit echtem Spread je Minute plus 0,10 $, BTC 0,07 %. Walk-Forward: Einstellung aus den Vorjahren wählen (72 Kombinationen aus Score, Ziel, Stop, Kostengrenze), dann ein Jahr handeln.

| | Gold, Montag bis Freitag | BTC, Wochenende und Feiertage |
|---|---|---|
| Zeitraum | 2015-26 | 2020-26 |
| Startwerte (Score 80, 2R) | 1492 Trades, -0,085R, Treffer 35 % | 186 Trades, -0,258R, Treffer 30 % |
| Startwerte ohne Kosten | +0,023R | -0,118R |
| Walk-Forward, nie gesehene Jahre | 626 Trades, -0,084R (t = -1,5) | 76 Trades, -0,431R (t = -3,4) |
| Trades unter 2 Minuten (Startwerte) | 0,9 % | 1,6 % |

- **Der Score sagt nichts voraus.** Gold netto: Score 80-84 -0,08R, 85-89 -0,08R, 90-100 -0,10R.
- **Nicht übernommen**, weil der Erwartungswert nach Kosten negativ ist. Dazu verletzen einzelne Trades die Zwei-Minuten-Regel von Upcomers.
- Übernommen wurden: Zwei-Minuten-Schutz, News-Filter (MT5-Kalender), Telegram-Berichte.
- Grenzen: News im Backtest nur über feste US-Uhrzeiten, Punkteverteilung im Score selbst festgelegt, bundesweite Feiertage.

## Scalping auf M1 mit Gold
`tests/scalp.py` prüft 707 M1-Varianten (ICT, SMC, ICC, Rejection Block, ORB, EMA, RSI, Bollinger, Tagesschnitt), `tests/scalp_htf.py` M1-Einstiege in Richtung eines H4-Setups. Kosten 0,35 $ je Unze.

- Ohne Kosten liegen alle Methoden bei etwa null. Mit Kosten im Plus: 2016-20 keine Variante, 2021-23 eine, 2024-26 57 von 707.
- Der H4-Filter ändert daran nichts.
- Nur beobachten: Ausbruch über Vortageshoch/-tief, 08:20-11:00 New York, in Tagestrendrichtung, mit Trailing Stop. Im Plus 2021, 2022, 2024-26, davor durchgehend im Minus.

## Sweep-Strategie auf Gold und BTC (nur Signale)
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

In MetaTrader 5 kompiliert der Bot ohne Fehler (Version 2.40). Der Live-Test auf einem Demokonto läuft noch nicht lange genug für eine Aussage. `InpTestTrade` öffnet auf dem MetaQuotes-Demokonto einen einzelnen Testtrade.

Zugangsdaten gehören nie in dieses Repository.
