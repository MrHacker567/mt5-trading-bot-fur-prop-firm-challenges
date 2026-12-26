# PropGuardBot einrichten

## Installation (Windows-PC oder Windows-VPS)
1. MT5 öffnen und mit den Zugangsdaten der Prop-Firma einloggen. Das Passwort kommt nur dort hinein, nie in den Bot.
2. F4 drücken (MetaEditor). `PropGuardBot.mq5` in den Ordner `MQL5/Experts` legen.
3. Datei öffnen, F7 drücken. Unten muss "0 errors" stehen.
4. In MT5 zwei Charts auf M5 öffnen, XAUUSD und BTCUSD (heißt evtl. `BTCUSD.nx`), und den Bot auf beide ziehen.
5. Einstellungen ausfüllen (siehe "Pflicht-Einstellungen") und den Knopf "Algo Trading" einschalten.

Der PC oder VPS muss durchlaufen. Fürs Handy gibt es die App (siehe unten).

## Handy-App verbinden (optional)
Die offizielle MT5-Handy-App kann keine Bots ausführen. Der Bot läuft weiter auf PC oder VPS, die App zeigt und steuert ihn.
1. App-Server einmalig einrichten, siehe [app/README.md](app/README.md).
2. App-Adresse am Handy öffnen, Einrichtungscode eingeben, Bot-Schlüssel kopieren.
3. In MT5 unter Extras > Optionen > Expert Advisors "WebRequest erlauben" anhaken und die App-Adresse eintragen.
4. Beim Bot auf beiden Charts `InpAppUrl` und `InpAppKey` ausfüllen.
5. Am Handy "Zum Home-Bildschirm" wählen, dann startet sie wie eine normale App.

In der App: Equity und Abstand zu den Limits, Pause, Position schließen, Risiko 0,1 / 0,25 / 0,5 %, Verlauf.
Push-Nachrichten kommen über die offizielle MT5-Handy-App: deren MetaQuotes-ID in MT5 unter Extras > Optionen > Benachrichtigungen eintragen.

## Pflicht-Einstellungen
| Feld | Bedeutung |
|---|---|
| InpAccountLogin | Kontonummer. Auf jedem anderen Konto startet der Bot nicht. |
| InpInitialBalance | Startgröße, z. B. 5000 |
| InpKnownPeak | Höchste Equity bisher, falls auf dem Konto schon gehandelt wurde |
| InpAllowTrading | false = nur Signale anzeigen, true = echte Orders |
| InpPhase | Challenge oder Funded |

## Regeln der Firma
Voreingestellt ist Upcomers Thunderbolt (CFD, 1 Step): Ziel 5 %, Tagesverlust 3 %, Gesamtverlust 6 % trailing.
Für andere Programme die Werte aus dem Dashboard eintragen, bei festem Limit `InpTrailing = false`.
Bei mehreren Phasen für jede Phase das passende Ziel setzen.

## Was der Bot macht
- XAUUSD: Montag bis Freitag. BTCUSD: nur Samstag und Sonntag. Das erkennt er am Symbol (`InpDays`).
- Handelszeit: 9:30 bis 11:00 Uhr New York. Tageslimits gelten für beide Charts zusammen.
- Rechnet Kommission ein: 5 $ pro Lot bei Gold, 0,04 % bei BTC.
- Einstieg: Sweep von Vortageshoch/-tief oder Overnight-Range, danach CISD auf M5.
- 0,5 % Risiko pro Trade, immer mit Stop Loss, Take Profit bei 2R, höchstens 2 Trades pro Tag.
- Schließt bei 1 % Tagesverlust, vor dem Gesamtlimit, beim Gewinnziel und um 16:00 Uhr New York.
- Je näher am Gesamtlimit, desto kleiner die Position.
- Kein Grid, Martingale, Hedging oder Nachkaufen.

## Achtung: noch nicht für echte Orders
Im Backtest 2021 bis 2026 hat die Einstiegsstrategie mit Gold und Wochenend-BTC Verlust gemacht (4 % bestandene Challenges).
`InpAllowTrading` deshalb auf false lassen.

## Vor dem ersten echten Trade
1. Strategietester (Strg+R): M5, "Jeder Tick anhand realer Ticks", mindestens 1 Jahr. `InpTesterUtcOffset` an den Broker anpassen.
2. 2 bis 4 Wochen auf einem Demokonto laufen lassen.
3. Im Chart prüfen, ob die angezeigte New-York-Zeit und die beiden Limits zum Dashboard passen.

## Grenzen
- Manuelle Trades schließt der Bot nicht. Solange einer offen ist, eröffnet er selbst keinen.
- Kurslücken und Slippage können Stops überspringen.
- Nach einer Auszahlung Puffer auf dem Konto lassen: Das Trailing-Limit bleibt auf der Startgröße stehen.
