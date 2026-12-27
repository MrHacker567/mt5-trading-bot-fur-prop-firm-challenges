# PropGuardBot einrichten

## Installation (Windows-PC oder Windows-VPS)
**Schnell:** MT5 installieren und einmal starten. Dann PowerShell öffnen (Startmenü, "PowerShell" eintippen) und diese Zeile ausführen. Sie lädt den Bot in MT5 und kompiliert ihn, danach weiter bei Schritt 4:
```
irm https://raw.githubusercontent.com/MrHacker567/mt5-trading-bot-fur-prop-firm-challenges/main/setup.ps1 | iex
```

**Von Hand:**
1. MT5 öffnen und mit den Zugangsdaten der Prop-Firma einloggen. Das Passwort kommt nur dort hinein, nie in den Bot.
2. F4 drücken (MetaEditor). `PropGuardBot.mq5` in den Ordner `MQL5/Experts` legen.
3. Datei öffnen, F7 drücken. Unten muss "0 errors" stehen.
4. In MT5 den **XAUUSD-Chart auf M5** öffnen und den Bot daraufziehen. Danach einmal H4 und D1 öffnen und ganz nach links scrollen, damit MT5 genug Historie lädt, und zurück auf M5.
   Andere Möglichkeit: US100 (oder NAS100, USTEC) auf M5. Auf BTCUSD zeigt der Bot nur Signale.
5. Einstellungen ausfüllen (siehe "Pflicht-Einstellungen") und den Knopf "Algo Trading" einschalten.

Der PC oder VPS muss durchlaufen. Fürs Handy gibt es die App (siehe unten).

## Handy-App verbinden (optional)
Die offizielle MT5-Handy-App kann keine Bots ausführen. Der Bot läuft weiter auf PC oder VPS, die App zeigt und steuert ihn.
1. App-Server einmalig einrichten, siehe [app/README.md](app/README.md).
2. App-Adresse am Handy öffnen, Einrichtungscode eingeben, Bot-Schlüssel kopieren.
3. In MT5 unter Extras > Optionen > Expert Advisors "WebRequest erlauben" anhaken und die App-Adresse eintragen.
4. Beim Bot auf jedem Chart `InpAppUrl` und `InpAppKey` ausfüllen.
5. Am Handy "Zum Home-Bildschirm" wählen, dann startet sie wie eine normale App.

**Telegram (optional):** In Telegram bei @BotFather mit `/newbot` einen Bot anlegen und ihm einmal schreiben. Token in `InpTelegramToken` und deine Chat-ID in `InpTelegramChat` eintragen (die ID nennt z. B. @userinfobot). In MT5 bei WebRequest zusätzlich `https://api.telegram.org` erlauben. Es kommen Orders, geschlossene Trades und ein Tagesbericht. Das Token niemals weitergeben.

In der App: Equity und Abstand zu den Limits, Pause, Position schließen, höchstes Risiko 0,25 / 0,5 / 1 %, Verlauf.
Push-Nachrichten kommen über die offizielle MT5-Handy-App: deren MetaQuotes-ID in MT5 unter Extras > Optionen > Benachrichtigungen eintragen.

## Pflicht-Einstellungen
| Feld | Bedeutung |
|---|---|
| InpAccountLogin | Kontonummer. Auf jedem anderen Konto startet der Bot nicht. |
| InpInitialBalance | Startgröße, z. B. 5000 |
| InpKnownPeak | Höchste Equity bisher, falls auf dem Konto schon gehandelt wurde |
| InpRoomLeft | Nur zur Rettung: Restabstand zum Gesamtlimit laut Dashboard, z. B. 60. Sonst 0. |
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
- Challenge 0,95 % pro Trade, Funded 0,75 % (Gold 0,95 %). Näher am Gesamtlimit werden die Positionen automatisch kleiner.
- Schluss bei 2,5 % Tagesverlust, vor dem Gesamtlimit und beim Gewinnziel.
- Funded: Bei 0,5 % Tagesgewinn schließt er und macht Feierabend. Das hilft bei der Best-Day-Regel (bester Tag höchstens 20 %).
- Kein Grid, Martingale, Hedging oder Nachkaufen.
- **Zwei-Minuten-Regel:** Upcomers wertet jeden Trade unter 2 Minuten als Tick Scalping. Der Bot schließt deshalb frühestens nach 130 Sekunden selbst. Stop Loss und Limitschutz warten nie. In der App oder in MT5 bitte auch nicht früher von Hand schließen.
- **News:** 5 Minuten vor und nach wichtigen US-Terminen aus dem MT5-Wirtschaftskalender kein Einstieg (`InpNewsMinutes`). Im Strategietester ist der Kalender nicht verfügbar.

**Gold (XAUUSD), ICC-Trend auf H4**
- Ausbruch über das letzte Swing-Hoch, Korrektur um mindestens die Hälfte, Einstieg bei Fortsetzung. Nur in Richtung des Tagestrends, Short umgekehrt.
- Der Stop sitzt bei 60 % des Abstands zum Korrekturtief und zieht nach (Abstand 2R), kein Take Profit. Trades laufen über Tage, auch über das Wochenende. Etwa 30 Trades im Jahr, also oft tagelang keiner.
- Ist schon 0,01 Lot zu riskant, handelt er nicht. Eine Position mit 0,01 Lot riskierte 2026 im Test meist etwa 36 $.
- **In der App das höchste Risiko auf 1 % stellen.** Mit 0,5 % (25 $ auf 5K) ist 0,01 Lot meist schon zu groß und der Bot handelt fast nie.
- **Nach dem Bestehen `InpPhase` auf Funded stellen.** Dann nutzt er elf Setups (ICC auf H4 in sechs Varianten, dazu Ausbrüche über 20/55/100 Kerzen, EMA 10/30 und Vortageshoch/-tief auf H1) mit festem Ziel von 3R. So kommen mehr kleine Gewinne zusammen, die zur Best-Day-Regel passen.

**Gold, Fabrik-Modus** (`InpStrategy` auf „Fabrik“): Drei Ausbruch-Strategien auf H1, M30 und M15, die alle Prüfungen der Strategie-Fabrik bestanden haben. Etwa 80 Trades im Jahr statt 30. Gut, um den Bot auf Demo schneller handeln zu sehen. Für die Challenge war der normale Modus im Test besser.

**Immer nur eine Position pro Konto.** Laufen US100 und Gold auf demselben Konto, wartet der eine auf den anderen. Getestet ist jeweils nur eine Strategie pro Konto.

**Rettungsmodus** (`InpRoomLeft`): Pro Trade höchstens ein Drittel vom Rest, danach immer weniger. Den Wert einmal aus dem Dashboard eintragen und stehen lassen.

**BTCUSD:** nur Signale, keine Orders. Dort haben alle getesteten Strategien verloren.

## Was du erwarten kannst
Der Bot-Code auf US100-Daten, Thunderbolt-Regeln, 5K-Konto, je 1 Jahr:

| Starts | Bestanden | Mind. 1 Payout | Payouts im Schnitt |
|---|---|---|---|
| 2016-19 | 55 % | 34 % | 52 $ |
| 2020-23 | 73 % | 51 % | 74 $ |
| 2024-26 | 56 % | 48 % | 74 $ |

Gold (XAUUSD), gleiche Rechnung:

| Starts | Bestanden | Mind. 1 Payout | Mind. 3 | Payouts im Schnitt |
|---|---|---|---|---|
| 2011-15 | 52 % | 25 % | 8 % | 88 $ |
| 2016-19 | 70 % | 10 % | 0 % | 25 $ |
| 2020-23 | 47 % | 8 % | 0 % | 9 $ |
| 2024-26 | 74 % | 44 % | 18 % | 121 $ |

Kein Limit gerissen, auch nicht nach dem Bestehen. Swap ist eingerechnet (geschätzt 6 % pro Jahr long, 1 % short). Die Payouts kommen vor allem, wenn Gold klare Trends hat. In ruhigen Jahren wie 2016 bis 2023 waren sie selten.
Wer nicht besteht, hat am Ende oft so wenig Abstand übrig, dass 0,01 Lot zu groß ist. Bei doppeltem Spread bestehen je nach Zeitraum nur 20 bis 68 %.
Rettung mit 60 $ Rest: Gold 6 %, US100 16 % bestanden (Starts 2024-26).

Bis zur bestandenen Challenge dauert es auf US100 meist 3 bis 6 Monate. 2025 lag die Strategie bei null. Das ist keine Garantie, und der Vorteil kann verschwinden.

## Vor dem ersten echten Trade
1. Strategietester (Strg+R): US100, M5, "Jeder Tick anhand realer Ticks", mindestens 1 Jahr. `InpTesterUtcOffset` an den Broker anpassen.
2. 2 bis 4 Wochen auf einem Demokonto laufen lassen.
3. Im Chart prüfen, ob die angezeigte New-York-Zeit und die beiden Limits zum Dashboard passen.

## Grenzen
- Manuelle Trades schließt der Bot nicht. Solange einer offen ist, eröffnet er selbst keinen.
- Kurslücken und Slippage können Stops überspringen.
- Nach einer Auszahlung Puffer auf dem Konto lassen: Das Trailing-Limit bleibt auf der Startgröße stehen.
