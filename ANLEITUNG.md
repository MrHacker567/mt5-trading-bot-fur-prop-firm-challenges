# PropGuardBot einrichten

## Installation (Windows-PC oder Windows-VPS)
1. MT5 öffnen und mit den Zugangsdaten der Prop-Firma einloggen. Das Passwort kommt nur dort hinein, nie in den Bot.
2. F4 drücken (MetaEditor). `PropGuardBot.mq5` in den Ordner `MQL5/Experts` legen.
3. Datei öffnen, F7 drücken. Unten muss "0 errors" stehen.
4. In MT5 den **US100-Chart auf M5** öffnen (heißt je nach Broker US100, NAS100 oder USTEC) und den Bot daraufziehen. Auf XAUUSD und BTCUSD ist er möglich, zeigt dort aber nur Signale.
   Im Chart einmal ganz nach links scrollen, damit MT5 mindestens 6 Wochen M5-Kerzen lädt.
5. Einstellungen ausfüllen (siehe "Pflicht-Einstellungen") und den Knopf "Algo Trading" einschalten.

Der PC oder VPS muss durchlaufen. Fürs Handy gibt es die App (siehe unten).

## Handy-App verbinden (optional)
Die offizielle MT5-Handy-App kann keine Bots ausführen. Der Bot läuft weiter auf PC oder VPS, die App zeigt und steuert ihn.
1. App-Server einmalig einrichten, siehe [app/README.md](app/README.md).
2. App-Adresse am Handy öffnen, Einrichtungscode eingeben, Bot-Schlüssel kopieren.
3. In MT5 unter Extras > Optionen > Expert Advisors "WebRequest erlauben" anhaken und die App-Adresse eintragen.
4. Beim Bot auf jedem Chart `InpAppUrl` und `InpAppKey` ausfüllen.
5. Am Handy "Zum Home-Bildschirm" wählen, dann startet sie wie eine normale App.

In der App: Equity und Abstand zu den Limits, Pause, Position schließen, höchstes Risiko 0,25 / 0,5 / 1 %, Verlauf.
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
**US100, Noise Area** (veröffentlicht von Zarattini, Aziz und Barbon, 2024)
- Er misst, wie weit sich der Kurs in den letzten 14 Tagen bis zu jeder Uhrzeit üblicherweise bewegt hat.
- Verlässt der Kurs diesen Bereich, handelt er in diese Richtung. Geprüft wird alle 30 Minuten von 10:00 bis 15:30 Uhr New York (16:00 bis 21:30 Uhr deutscher Zeit).
- Er schließt, wenn der Kurs in den Bereich oder unter den Tagesdurchschnitt zurückfällt, spätestens um 16:00 Uhr New York. Keine Position über Nacht.
- Jeder Trade hat einen Stop Loss. Einen Take Profit gibt es nicht, weil die Strategie von wenigen großen Tagen lebt.

**Risiko**
- Challenge 0,95 % pro Trade, Funded 0,75 %. Näher am Gesamtlimit werden die Positionen automatisch kleiner.
- Schluss bei 2,5 % Tagesverlust, vor dem Gesamtlimit und beim Gewinnziel.
- Funded: Bei 0,5 % Tagesgewinn schließt er und macht Feierabend. Das hilft bei der Best-Day-Regel (bester Tag höchstens 20 %).
- Kein Grid, Martingale, Hedging oder Nachkaufen.

**XAUUSD und BTCUSD:** nur Signale, keine Orders. Alle getesteten Strategien haben dort verloren.

## Was du erwarten kannst
Der Bot-Code auf US100-Daten, Thunderbolt-Regeln, 5K-Konto, je 1 Jahr:

| Starts | Bestanden | Mind. 1 Payout | Payouts im Schnitt |
|---|---|---|---|
| 2016-19 | 55 % | 34 % | 52 $ |
| 2020-23 | 73 % | 51 % | 74 $ |
| 2024-26 | 56 % | 48 % | 74 $ |

Bis zur bestandenen Challenge dauert es meist 3 bis 6 Monate. 2025 lag die Strategie bei null. Das ist keine Garantie, und der Vorteil kann verschwinden.

## Vor dem ersten echten Trade
1. Strategietester (Strg+R): US100, M5, "Jeder Tick anhand realer Ticks", mindestens 1 Jahr. `InpTesterUtcOffset` an den Broker anpassen.
2. 2 bis 4 Wochen auf einem Demokonto laufen lassen.
3. Im Chart prüfen, ob die angezeigte New-York-Zeit und die beiden Limits zum Dashboard passen.

## Grenzen
- Manuelle Trades schließt der Bot nicht. Solange einer offen ist, eröffnet er selbst keinen.
- Kurslücken und Slippage können Stops überspringen.
- Nach einer Auszahlung Puffer auf dem Konto lassen: Das Trailing-Limit bleibt auf der Startgröße stehen.
