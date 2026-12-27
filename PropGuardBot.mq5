//+------------------------------------------------------------------+
//| PropGuardBot.mq5                                                 |
//| US100: Noise-Area-Strategie (Zarattini, Aziz, Barbon 2024).      |
//| Gold: ICC auf H4 in Trendrichtung mit Trailing Stop.             |
//| Andere: Sweep + CISD, live nur als Signal (im Test Verlust).     |
//| Mit Risiko-Waechter fuer Prop-Konten. Keine Gewinngarantie.      |
//|                                                                  |
//| Der Bot braucht KEIN Passwort: Er laeuft im MT5-Terminal, in     |
//| dem du bereits eingeloggt bist.                                  |
//+------------------------------------------------------------------+
#property copyright "Privater Bot"
#property version   "2.50"

#include <Trade/Trade.mqh>

enum ENUM_PHASE
  {
   PHASE_CHALLENGE = 0, // Challenge: stoppt beim Gewinnziel
   PHASE_FUNDED    = 1  // Funded: Tagesgewinn wird begrenzt
  };

enum ENUM_STRATEGY
  {
   STRAT_AUTO  = 0, // Automatisch: US100 = Noise Area, Gold = ICC-Trend, sonst Sweep-Signale
   STRAT_NOISE = 1, // Noise Area (nur fuer US100 getestet)
   STRAT_SWEEP = 2, // Sweep + CISD (live nur Signale)
   STRAT_TREND = 3, // ICC-Trend auf H4 (nur fuer Gold getestet)
   STRAT_FACTORY = 4 // Fabrik: Gold-Ausbrueche auf H1, M30 und M15 (zum Testen auf Demo)
  };

enum ENUM_DAYS
  {
   DAYS_AUTO    = 0, // Automatisch: BTC nur Wochenende, sonst Mo-Fr
   DAYS_WEEK    = 1, // Montag bis Freitag
   DAYS_WEEKEND = 2, // Samstag und Sonntag
   DAYS_ALL     = 3  // Jeden Tag
  };

input group "1) Konto und Sicherheit"
input long       InpAccountLogin    = 0;       // Erlaubte Kontonummer (Pflicht im Live-Betrieb)
input bool       InpAllowTrading    = false;   // Orders wirklich senden? (false = nur Signale loggen)
input bool       InpTestTrade       = false;   // Testtrade: sofort 1 kleiner Trade, schliesst nach 3 Min. (nur MetaQuotes-Demo)
input ENUM_PHASE InpPhase           = PHASE_CHALLENGE; // Kontophase
input double     InpInitialBalance  = 0;       // Startgroesse des Kontos, z.B. 5000 (Pflicht)
input double     InpKnownPeak       = 0;       // Bisher hoechste Equity (0 = Konto ist neu)
input double     InpRoomLeft        = 0;       // Rettung: Restabstand zum Gesamtlimit in Kontowaehrung, z.B. 60 (0 = aus)
input long       InpMagic           = 26122601; // Magic Number

input group "2) Regeln der Prop-Firma (im Dashboard pruefen!)"
input double     InpTargetPct       = 5.0;     // Gewinnziel %
input double     InpFirmDailyPct    = 3.0;     // Max. Tagesverlust %
input double     InpFirmMaxPct      = 6.0;     // Max. Gesamtverlust %
input bool       InpTrailing        = true;    // Gesamtverlust zieht nach (trailing)

input group "3) Eigenes Risiko"
input double     InpRiskPct         = 0.95;    // Challenge: Risiko pro Trade % der Startgroesse
input double     InpRiskFundedPct   = 0;       // Funded: Risiko pro Trade % (0 = automatisch: Gold 0,95, sonst 0,75)
input int        InpMaxTradesDay    = 4;       // Max. Trades pro Tag
input int        InpMaxLossesDay    = 3;       // Schluss nach x Verlusten am Tag
input double     InpDayStopPct      = 2.5;     // Eigener Tagesstopp %
input double     InpTotalBufferPct  = 0;       // Abstand zum Gesamtlimit % (0 = automatisch: Gold 0,5, sonst 1)
input double     InpRoomShare       = 0;       // Ein Trade riskiert hoechstens 1/x vom Restabstand (0 = automatisch: Gold 2, sonst 5)
input double     InpDayProfitCapPct = 0.5;     // Funded: Tagesgewinn-Deckel %, danach Schluss (Best-Day-Regel)
input int        InpNewsMinutes     = 5;       // Kein Einstieg x Minuten vor und nach wichtigen US-News (0 = aus)
input double     InpCommissionLot   = 5.0;    // Kommission pro Lot (Gold/Forex, Kontowaehrung)
input double     InpCommissionPct   = 0.04;    // Kommission in % des Werts (nur BTC)

input group "4) Strategie"
input ENUM_STRATEGY InpStrategy     = STRAT_AUTO; // Strategie
input double     InpNoiseStop       = 0.75;    // US100: Stop als Teil einer normalen Tagesbewegung
input double     InpTrendStop       = 0.6;     // Gold: Stop als Teil des Abstands zum Korrekturtief

input group "4b) Nur Sweep-Signale (Zeiten in New York)"
input ENUM_DAYS  InpDays            = DAYS_AUTO; // Handelstage
input bool       InpUseLondon       = false;   // London 02:00-05:00 handeln
input bool       InpUseNewYork      = true;    // New York 09:30-11:00 handeln
input double     InpRR              = 2.0;     // Take Profit als Vielfaches des Risikos
input int        InpSweepBars       = 6;       // Sweep darf max. x M5-Kerzen alt sein
input double     InpMinStopAtr      = 1.0;     // Min. Stop in ATR
input double     InpMaxStopAtr      = 4.0;     // Max. Stop in ATR
input double     InpMaxSpreadPct    = 15.0;    // Max. Spread in % des Stops
input int        InpFlatHour        = 16;      // Position schliessen um (New York)

input group "5) Zeit im Strategietester"
input int        InpTesterUtcOffset = 2;       // Serverzeit minus UTC im Winter (nur Tester)
input bool       InpTesterUsDst     = true;    // Server stellt mit US-Sommerzeit um (nur Tester)

input group "6) Handy-App (optional)"
input string     InpAppUrl          = "";      // Adresse der App, z.B. https://propguard-app....workers.dev
input string     InpAppKey          = "";      // Bot-Schluessel aus der App (niemals weitergeben)
input bool       InpPush            = true;    // Push ueber die MT5-Handy-App (MetaQuotes-ID noetig)
input string     InpTelegramToken   = "";      // Telegram: Bot-Token von @BotFather (niemals weitergeben)
input string     InpTelegramChat    = "";      // Telegram: deine Chat-ID

CTrade   trade;
datetime g_lastBar   = 0;
double   g_peak      = 0;   // hoechste Equity seit Kontostart
double   g_dayAnchor = 0;   // max(Balance, Equity) um 00:00 UTC
long     g_dayKey    = 0;   // UTC-Tag
string   g_status    = "";
string   g_events[];          // noch nicht an die App gesendete Meldungen
datetime g_nextSync  = 0;
bool     g_closeWanted = false; // Schliessen aus der App angefordert
string   g_telegram  = "";    // noch nicht an Telegram gesendeter Text
datetime g_nextTelegram = 0;

//+------------------------------------------------------------------+
//| Zeit                                                             |
//+------------------------------------------------------------------+
datetime MakeDate(int year, int mon, int day, int hour)
  {
   MqlDateTime d;
   ZeroMemory(d);
   d.year = year;
   d.mon  = mon;
   d.day  = day;
   d.hour = hour;
   return StructToTime(d);
  }

// US-Sommerzeit: 2. Sonntag im Maerz 07:00 UTC bis 1. Sonntag im November 06:00 UTC
bool IsUsDst(datetime utc)
  {
   MqlDateTime n;
   TimeToStruct(utc, n);
   MqlDateTime m;
   TimeToStruct(MakeDate(n.year, 3, 1, 0), m);
   int marchDay = 1 + (7 - m.day_of_week) % 7 + 7;
   TimeToStruct(MakeDate(n.year, 11, 1, 0), m);
   int novDay = 1 + (7 - m.day_of_week) % 7;
   return (utc >= MakeDate(n.year, 3, marchDay, 7) && utc < MakeDate(n.year, 11, novDay, 6));
  }

int ServerOffsetSec()
  {
   if(MQLInfoInteger(MQL_TESTER))
     {
      int off = InpTesterUtcOffset * 3600;
      if(InpTesterUsDst && IsUsDst(TimeCurrent() - off))
         off += 3600;
      return off;
     }
   // Live: auf halbe Stunden runden, damit kleine PC-Uhrfehler nicht stoeren
   return (int)MathRound((double)(TimeTradeServer() - TimeGMT()) / 1800.0) * 1800;
  }

datetime ServerNow()
  {
   if(MQLInfoInteger(MQL_TESTER))
      return TimeCurrent();
   return TimeTradeServer();
  }

datetime ServerToUtc(datetime t) { return t - ServerOffsetSec(); }
datetime UtcToNy(datetime utc)   { return utc - (IsUsDst(utc) ? 4 : 5) * 3600; }

bool IsBtc() { return (StringFind(_Symbol, "BTC") == 0); }

bool IsTrend()
  {
   if(InpStrategy != STRAT_AUTO)
      return (InpStrategy == STRAT_TREND || InpStrategy == STRAT_FACTORY);
   return (StringFind(_Symbol, "XAU") >= 0 || StringFind(_Symbol, "GOLD") >= 0);
  }

bool IsNoise()
  {
   if(InpStrategy != STRAT_AUTO)
      return (InpStrategy == STRAT_NOISE);
   return (StringFind(_Symbol, "US100") >= 0 || StringFind(_Symbol, "NAS100") >= 0 || StringFind(_Symbol, "USTEC") >= 0
           || StringFind(_Symbol, "NDX") >= 0 || StringFind(_Symbol, "NQ") == 0);
  }

// Automatische Werte aus dem Test. Gold braucht mehr Spielraum, weil 0,01 Lot dort schon viel riskiert.
double BufferPct() { return InpTotalBufferPct > 0 ? InpTotalBufferPct : (IsTrend() ? 0.5 : 1.0); }
double RoomShare() { return InpRoomShare > 0 ? InpRoomShare : (IsTrend() ? 2.0 : 5.0); }
double FundedRiskPct() { return InpRiskFundedPct > 0 ? InpRiskFundedPct : (IsTrend() ? 0.95 : 0.75); }

// Echte Orders gibt es nur fuer die Strategie, die den Test bestanden hat
bool MaySend() { return (MQLInfoInteger(MQL_TESTER) || (InpAllowTrading && (IsNoise() || IsTrend()))); }

//+------------------------------------------------------------------+
//| Gespeicherter Zustand (ueberlebt Neustarts)                      |
//+------------------------------------------------------------------+
string Key(string name)
  {
   return "PGB_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + name;
  }

double LoadState(string name, double def)
  {
   string k = Key(name);
   return GlobalVariableCheck(k) ? GlobalVariableGet(k) : def;
  }

void SaveState()
  {
   GlobalVariableSet(Key("peak"), g_peak);
   GlobalVariableSet(Key("anchor"), g_dayAnchor);
   GlobalVariableSet(Key("day"), (double)g_dayKey);
   GlobalVariablesFlush();
  }

//+------------------------------------------------------------------+
//| Handy-App                                                        |
//+------------------------------------------------------------------+
bool AppOn() { return (InpAppUrl != "" && InpAppKey != "" && !MQLInfoInteger(MQL_TESTER)); }

// Pause und Risiko aus der App gelten auch weiter, wenn der Server nicht erreichbar ist
bool AppPaused() { return (AppOn() && LoadState("paused", 0) > 0); }

double RiskPct()
  {
   double own = InpPhase == PHASE_FUNDED ? FundedRiskPct() : InpRiskPct;
   return AppOn() ? MathMin(own, LoadState("risk", own)) : own;
  }

void Notify(string text)
  {
   Print("PropGuard: ", text);
   if(MQLInfoInteger(MQL_TESTER))
      return;
   if(InpPush && TerminalInfoInteger(TERMINAL_NOTIFICATIONS_ENABLED))
      SendNotification(StringSubstr(_Symbol + ": " + text, 0, 250));
   if(InpTelegramToken != "" && InpTelegramChat != "" && StringLen(g_telegram) < 3000)
      g_telegram += _Symbol + ": " + text + " | ";
   int n = ArraySize(g_events);
   if(AppOn() && n < 10)
     {
      ArrayResize(g_events, n + 1);
      g_events[n] = text;
     }
  }

string JsonText(string v)
  {
   StringReplace(v, "\\", "\\\\");
   StringReplace(v, "\"", "\\\"");
   StringReplace(v, "\n", " ");
   return "\"" + v + "\"";
  }

// Wird vom Timer aufgerufen, damit eine langsame Verbindung keine Order verzoegert
void SendTelegram()
  {
   if(g_telegram == "" || TimeLocal() < g_nextTelegram)
      return;
   string body = "{\"chat_id\":" + JsonText(InpTelegramChat) + ",\"text\":" + JsonText(g_telegram) + "}";
   char data[];
   char result[];
   string resultHeaders;
   int size = StringToCharArray(body, data, 0, WHOLE_ARRAY, CP_UTF8);
   ArrayResize(data, size - 1);
   int code = WebRequest("POST", "https://api.telegram.org/bot" + InpTelegramToken + "/sendMessage", "Content-Type: application/json\r\n", 3000, data, result, resultHeaders);
   if(code == 200)
     {
      g_telegram = "";
      return;
     }
   g_nextTelegram = TimeLocal() + 60;
   Print("PropGuard: Telegram nicht erreichbar (Code ", code, "). Ist https://api.telegram.org in MT5 erlaubt?");
  }

string JsonNum(string name, double v, int digits)
  {
   return "\"" + name + "\":" + DoubleToString(v, digits) + ",";
  }

//+------------------------------------------------------------------+
//| Tageswerte aus der Kontohistorie                                 |
//+------------------------------------------------------------------+
double DealNet(ulong ticket)
  {
   return HistoryDealGetDouble(ticket, DEAL_PROFIT) + HistoryDealGetDouble(ticket, DEAL_SWAP)
          + HistoryDealGetDouble(ticket, DEAL_COMMISSION);
  }

// Liefert false, wenn die Historie nicht lesbar ist. Dann wird nicht gehandelt.
bool TodayStats(int &entries, int &losses, double &netAll)
  {
   entries = 0;
   losses  = 0;
   netAll  = 0;
   datetime from = (datetime)(g_dayKey * 86400) + ServerOffsetSec();
   if(!HistorySelect(from, ServerNow() + 86400))
      return false;
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong t = HistoryDealGetTicket(i);
      if(t == 0)
         return false;
      long type = HistoryDealGetInteger(t, DEAL_TYPE);
      if(type != DEAL_TYPE_BUY && type != DEAL_TYPE_SELL)
         continue; // Ein- und Auszahlungen sind kein Gewinn
      double net = DealNet(t);
      netAll += net;
      if(HistoryDealGetInteger(t, DEAL_MAGIC) != InpMagic)
         continue;
      if(HistoryDealGetInteger(t, DEAL_ENTRY) == DEAL_ENTRY_IN)
         entries++;
      else
         if(net < 0)
            losses++;
     }
   return true;
  }

//+------------------------------------------------------------------+
//| Risiko-Waechter                                                  |
//+------------------------------------------------------------------+
void UpdateState()
  {
   double equity  = AccountInfoDouble(ACCOUNT_EQUITY);
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   if(equity <= 0)
      return;
   bool changed = false;
   long key = (long)(ServerToUtc(ServerNow()) / 86400);
   if(key > g_dayKey)
     {
      if(g_dayAnchor > 0)
         Notify("Tagesbericht: Equity " + DoubleToString(equity, 2) + ", Tag " + DoubleToString(equity - g_dayAnchor, 2)
                + ", Abstand zum Gesamtlimit " + DoubleToString(equity - FirmTotalFloor(), 2));
      g_dayKey    = key;
      g_dayAnchor = MathMax(equity, balance);
      changed     = true;
     }
   // Gold- und BTC-Chart teilen sich den Hoechststand
   double peak = MathMax(LoadState("peak", 0), MathMax(g_peak, equity));
   if(equity >= peak && equity > g_peak)
      changed = true;
   g_peak = peak;
   if(changed)
      SaveState();
  }

// Limits der Firma. Bei unklarer Formel zaehlt die strengere.
double FirmDayFloor()
  {
   return MathMax(g_dayAnchor * (1.0 - InpFirmDailyPct / 100.0),
                  g_dayAnchor - InpInitialBalance * InpFirmDailyPct / 100.0);
  }

double FirmTotalFloor()
  {
   double dist = InpInitialBalance * InpFirmMaxPct / 100.0;
   if(!InpTrailing)
      return InpInitialBalance - dist;
   return MathMin(MathMax(g_peak, InpInitialBalance) - dist, InpInitialBalance);
  }

// Eigene, engere Grenzen: hier wird sofort geschlossen
double MyDayFloor()
  {
   return MathMax(g_dayAnchor - InpInitialBalance * InpDayStopPct / 100.0, FirmDayFloor());
  }

double MyTotalFloor()
  {
   double buffer = InpInitialBalance * BufferPct() / 100.0;
   if(InpRoomLeft > 0) // Rettung: kleiner Puffer, sonst bliebe nichts zum Handeln
      buffer = MathMin(buffer, InpRoomLeft * 0.1);
   return FirmTotalFloor() + buffer;
  }

double TargetEquity()
  {
   return InpInitialBalance * (1.0 + (InpTargetPct + 0.1) / 100.0);
  }

// Funded: Tagesgewinn-Deckel erreicht? Gilt dann bis zum naechsten UTC-Tag
bool DayCapReached()
  {
   if(InpPhase != PHASE_FUNDED)
      return false;
   if((long)LoadState("capday", 0) == g_dayKey)
      return true;
   if(AccountInfoDouble(ACCOUNT_EQUITY) - g_dayAnchor < InpInitialBalance * InpDayProfitCapPct / 100.0)
      return false;
   GlobalVariableSet(Key("capday"), (double)g_dayKey);
   return true;
  }

bool FindOwnPosition(ulong &ticket)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t > 0 && PositionGetInteger(POSITION_MAGIC) == InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol)
        {
         ticket = t;
         return true;
        }
     }
   return false;
  }

void CloseOwn(ulong ticket, string why)
  {
   Print("PropGuard: schliesse Position. Grund: ", why);
   g_status = "Position geschlossen: " + why;
   if(trade.PositionClose(ticket))
      g_closeWanted = false;
   else
      Print("PropGuard: Schliessen fehlgeschlagen (", trade.ResultRetcodeDescription(), "), neuer Versuch folgt.");
  }

// Upcomers wertet jeden Trade unter 2 Minuten als Tick Scalping. Freiwillige Ausstiege warten deshalb.
// Stop Loss und Limitschutz warten nie.
bool HeldLongEnough()
  {
   return (ServerNow() - (datetime)PositionGetInteger(POSITION_TIME) >= 130);
  }

// Prueft eine offene Position bei jedem Tick
void ManagePosition(ulong ticket)
  {
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   if(!PositionSelectByTicket(ticket))
      return;
   if(PositionGetDouble(POSITION_SL) <= 0)
     {
      CloseOwn(ticket, "Position ohne Stop Loss");
      return;
     }
   if(equity <= MyDayFloor())
     {
      CloseOwn(ticket, "eigener Tagesstopp erreicht");
      return;
     }
   if(equity <= MyTotalFloor())
     {
      CloseOwn(ticket, "Abstand zum Gesamtlimit unterschritten");
      return;
     }
   if(!HeldLongEnough())
      return;
   if(g_closeWanted)
     {
      CloseOwn(ticket, "in der App geschlossen");
      return;
     }
   if(LoadState("test_" + _Symbol, 0) > 0)
     {
      if(ServerNow() - (datetime)PositionGetInteger(POSITION_TIME) >= 180)
         CloseOwn(ticket, "Testtrade beendet, alles funktioniert");
      return;
     }
   if(InpPhase == PHASE_CHALLENGE && equity >= TargetEquity())
     {
      CloseOwn(ticket, "Gewinnziel erreicht");
      return;
     }
   if(DayCapReached())
     {
      CloseOwn(ticket, "Tagesgewinn-Deckel erreicht");
      return;
     }
   if(IsTrend())
     {
      TrailStop(ticket); // haelt ueber Nacht, Ausstieg nur ueber den nachgezogenen Stop
      return;
     }
   datetime opened = UtcToNy(ServerToUtc((datetime)PositionGetInteger(POSITION_TIME)));
   datetime now    = UtcToNy(ServerToUtc(ServerNow()));
   datetime flat   = opened - (opened % 86400) + InpFlatHour * 3600;
   if(now >= flat)
      CloseOwn(ticket, "Handelstag beendet");
  }

// Wichtige US-Termine (Fed, Inflation, Arbeitsmarkt) aus dem MT5-Wirtschaftskalender
bool NewsNear()
  {
   if(InpNewsMinutes <= 0)
      return false;
   MqlCalendarValue values[];
   datetime now = ServerNow();
   if(!CalendarValueHistory(values, now - InpNewsMinutes * 60, now + InpNewsMinutes * 60, NULL, "USD"))
      return false; // z.B. im Strategietester nicht verfuegbar
   for(int i = 0; i < ArraySize(values); i++)
     {
      MqlCalendarEvent info;
      if(CalendarEventById(values[i].event_id, info) && info.importance == CALENDAR_IMPORTANCE_HIGH)
         return true;
     }
   return false;
  }

// Leerer Text = neue Trades erlaubt
string BlockReason()
  {
   double equity  = AccountInfoDouble(ACCOUNT_EQUITY);
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   if(InpPhase == PHASE_CHALLENGE && balance >= TargetEquity())
      return "Gewinnziel erreicht, Bot handelt nicht mehr";
   if(equity <= MyTotalFloor())
      return "zu nah am Gesamtlimit";
   if(equity <= MyDayFloor())
      return "Tagesstopp erreicht";
   if(AppPaused())
      return "in der App pausiert";
   if(PositionsTotal() > 0 || OrdersTotal() > 0)
      return "Position oder Order offen";
   int entries = 0;
   int losses  = 0;
   double net  = 0;
   if(!TodayStats(entries, losses, net))
      return "Historie nicht lesbar";
   if(entries >= InpMaxTradesDay)
      return "max. Trades fuer heute erreicht";
   if(losses >= InpMaxLossesDay)
      return "max. Verluste fuer heute erreicht";
   if(DayCapReached())
      return "Tagesgewinn-Deckel erreicht (Best-Day-Regel)";
   if(NewsNear())
      return "wichtige US-News, kein Einstieg";
   return "";
  }

//+------------------------------------------------------------------+
//| Positionsgroesse                                                 |
//+------------------------------------------------------------------+
// Je naeher am Limit, desto kleiner: max. 1/RoomShare() des Restabstands, im Rettungsmodus 1/3
double RiskMoney()
  {
   double equity  = AccountInfoDouble(ACCOUNT_EQUITY);
   double risk    = InpInitialBalance * RiskPct() / 100.0;
   double total   = (equity - MyTotalFloor()) / (InpRoomLeft > 0 ? 3.0 : RoomShare());
   double dayRoom = (equity - MyDayFloor()) * 0.8;
   return MathMax(0.0, MathMin(risk, MathMin(total, dayRoom)));
  }

double CalcLots(bool isBuy, double entry, double sl, double riskMoney)
  {
   ENUM_ORDER_TYPE type = isBuy ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double pnl = 0;
   if(!OrderCalcProfit(type, _Symbol, 1.0, entry, sl, pnl) || pnl >= 0)
      return 0;
   double notional = 0; // Wert von 1 Lot in Kontowaehrung, aus einer Kursbewegung von 1 % berechnet
   if(!OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, 1.0, entry, entry * 1.01, notional))
      return 0;
   notional *= 100.0;
   double commission = IsNoise() ? 0.0 : IsBtc() ? notional * InpCommissionPct / 100.0 : InpCommissionLot;
   double lossPerLot = -pnl + commission;
   double step   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0 || lossPerLot <= 0)
      return 0;
   double lots = MathMin(MathFloor(riskMoney / lossPerLot / step + 1e-9) * step, maxLot);
   if(lots < minLot - 1e-9)
      return 0; // nie aufrunden: sonst waere das Risiko zu hoch
   double margin = 0;
   if(!OrderCalcMargin(type, _Symbol, lots, entry, margin) || margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE) * 0.8)
      return 0;
   return NormalizeDouble(lots, 8);
  }

//+------------------------------------------------------------------+
//| Strategie                                                        |
//+------------------------------------------------------------------+
bool IsTradingDay(int dayOfWeek)
  {
   bool weekend = (dayOfWeek == 0 || dayOfWeek == 6);
   if(InpDays == DAYS_ALL)
      return true;
   if(InpDays == DAYS_WEEK)
      return !weekend;
   if(InpDays == DAYS_WEEKEND)
      return weekend;
   return IsBtc() ? weekend : !weekend;
  }

// Beginn der aktiven Session in New-York-Zeit, 0 = keine Session
datetime SessionStart(datetime ny)
  {
   MqlDateTime d;
   TimeToStruct(ny, d);
   if(!IsTradingDay(d.day_of_week))
      return 0;
   int      minute   = d.hour * 60 + d.min;
   datetime midnight = ny - (ny % 86400);
   if(InpUseLondon && minute >= 120 && minute < 300)
      return midnight + 120 * 60;
   if(InpUseNewYork && minute >= 570 && minute < 660)
      return midnight + 570 * 60;
   return 0;
  }

// Sweep ueber (dir=-1) bzw. unter (dir=+1) ein Level, danach CISD zurueck.
// r[0] ist die letzte geschlossene Kerze.
bool SweepSignal(const MqlRates &r[], int count, int dir, double level, double &extreme)
  {
   if(level <= 0 || count < InpSweepBars + 12)
      return false;
   int idx = 0;
   for(int i = 1; i < InpSweepBars; i++)
     {
      if(dir < 0 ? r[i].high > r[idx].high : r[i].low < r[idx].low)
         idx = i;
     }
   extreme = dir < 0 ? r[idx].high : r[idx].low;
   if(dir < 0 ? extreme <= level : extreme >= level)
      return false; // kein Sweep
   if(dir < 0 ? r[0].close >= level : r[0].close <= level)
      return false; // nicht zurueck in der Range
   // CISD: Eroeffnung der Kerzenserie, die in das Extrem gelaufen ist
   int k = idx;
   if(dir < 0 ? r[k].close <= r[k].open : r[k].close >= r[k].open)
      k++;
   double cisd = dir < 0 ? r[idx].low : r[idx].high;
   for(int j = k; j < k + 8 && j < count; j++)
     {
      if(dir < 0 ? r[j].close <= r[j].open : r[j].close >= r[j].open)
         break;
      cisd = r[j].open;
     }
   if(dir < 0)
      return (r[0].close < cisd && r[1].close >= MathMin(cisd, level));
   return (r[0].close > cisd && r[1].close <= MathMax(cisd, level));
  }

// tp = 0: ohne Take Profit, die Strategie schliesst selbst
void SendOrder(bool isBuy, double entry, double sl, double tp)
  {
   double risk = RiskMoney();
   double lots = CalcLots(isBuy, entry, sl, risk);
   string info = StringFormat("%s %s Lots, Entry %s, SL %s, TP %s, Risiko max. %s",
                              isBuy ? "BUY" : "SELL", DoubleToString(lots, 2), DoubleToString(entry, _Digits),
                              DoubleToString(sl, _Digits), tp > 0 ? DoubleToString(tp, _Digits) : "keins", DoubleToString(risk, 2));
   if(lots <= 0)
     {
      g_status = "Signal verworfen: Mindestlot waere zu riskant oder Margin fehlt";
      Print("PropGuard: ", g_status, " | ", info);
      return;
     }
   if(!MaySend())
     {
      g_status = "TESTMODUS-Signal: " + info;
      Notify(g_status);
      return;
     }
   bool sent = isBuy ? trade.Buy(lots, _Symbol, 0, sl, tp, "PropGuard") : trade.Sell(lots, _Symbol, 0, sl, tp, "PropGuard");
   uint rc = trade.ResultRetcode();
   if(sent && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL || rc == TRADE_RETCODE_PLACED))
     {
      g_status = "Position offen";
      Notify("Order ausgefuehrt: " + info);
     }
   else
     {
      g_status = "Order abgelehnt: " + trade.ResultRetcodeDescription();
      Notify(g_status + " | " + info);
     }
  }

void EnterTrade(bool isBuy, double extreme, double atr)
  {
   double ask    = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid    = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double spread = ask - bid;
   double tick   = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(ask <= 0 || bid <= 0 || spread < 0 || tick <= 0 || atr <= 0)
      return;
   double entry = isBuy ? ask : bid;
   double sl    = isBuy ? extreme - 0.1 * atr : extreme + 0.1 * atr + spread;
   if(isBuy ? sl >= entry : sl <= entry)
      return;
   double dist = MathAbs(entry - sl);
   if(dist < InpMinStopAtr * atr)
     {
      dist = InpMinStopAtr * atr;
      sl   = isBuy ? entry - dist : entry + dist;
     }
   if(dist > InpMaxStopAtr * atr)
     {
      g_status = "Signal verworfen: Stop zu gross";
      return;
     }
   if(spread > dist * InpMaxSpreadPct / 100.0)
     {
      g_status = "Signal verworfen: Spread zu hoch";
      return;
     }
   double minDist = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   if(dist <= minDist)
     {
      g_status = "Signal verworfen: Stop zu eng fuer den Broker";
      return;
     }
   double tp = isBuy ? entry + dist * InpRR : entry - dist * InpRR;
   sl = NormalizeDouble(MathRound(sl / tick) * tick, _Digits);
   tp = NormalizeDouble(MathRound(tp / tick) * tick, _Digits);

   SendOrder(isBuy, entry, sl, tp);
  }

void CheckEntry()
  {
   datetime ny    = UtcToNy(ServerToUtc(ServerNow()));
   datetime start = SessionStart(ny);
   if(start == 0)
     {
      g_status = "wartet auf Session";
      return;
     }
   string block = BlockReason();
   if(block != "")
     {
      g_status = block;
      return;
     }
   MqlRates r[];
   ArraySetAsSeries(r, true);
   int count = CopyRates(_Symbol, PERIOD_M5, 1, 300, r);
   if(count < 60)
     {
      g_status = "zu wenig Kursdaten";
      return;
     }
   double atr = 0;
   for(int i = 0; i < 14; i++)
      atr += MathMax(r[i].high, r[i + 1].close) - MathMin(r[i].low, r[i + 1].close);
   atr /= 14.0;

   // Range vor der Session: 18:00 Uhr Vortag bis Sessionbeginn (New York)
   long     shift    = (long)(ServerNow() - ny); // Server minus New York
   datetime rangeEnd = (datetime)(start + shift);
   datetime rangeBeg = (datetime)(start - (start % 86400) - 6 * 3600 + shift);
   double hi = 0;
   double lo = 0;
   for(int i = 0; i < count; i++)
     {
      if(r[i].time < rangeBeg || r[i].time >= rangeEnd)
         continue;
      if(hi == 0 || r[i].high > hi)
         hi = r[i].high;
      if(lo == 0 || r[i].low < lo)
         lo = r[i].low;
     }
   double pdh = iHigh(_Symbol, PERIOD_D1, 1);
   double pdl = iLow(_Symbol, PERIOD_D1, 1);

   g_status = "Session aktiv, wartet auf Sweep + CISD";
   double ext = 0;
   if(SweepSignal(r, count, -1, hi, ext) || SweepSignal(r, count, -1, pdh, ext))
      EnterTrade(false, ext, atr);
   else
      if(SweepSignal(r, count, 1, lo, ext) || SweepSignal(r, count, 1, pdl, ext))
         EnterTrade(true, ext, atr);
  }

//+------------------------------------------------------------------+
//| Noise Area: Ausbruch aus der ueblichen Tagesschwankung           |
//+------------------------------------------------------------------+
long   g_noiseDay = 0;    // Tag, fuer den das Profil gilt
double g_noise[13];       // mittlere Bewegung seit 9:30 je halbe Stunde (14 Tage)
double g_noiseVol = 0;    // normale Tagesbewegung (Standardabweichung, 14 Tage)
double g_noisePrev = 0;   // Schlusskurs 16:00 des Vortags

// shift: Serverzeit minus New York. Annahme: Server stellt mit der US-Sommerzeit um (ueblich)
bool LoadNoiseProfile(long today, long shift)
  {
   if(g_noiseDay == today)
      return (g_noiseVol > 0);
   MqlRates r[];
   ArraySetAsSeries(r, true);
   int count = CopyRates(_Symbol, PERIOD_M5, 1, 7000, r);
   double sessOpen[60];
   double step[60][13];
   int    bars[60];
   int    n    = -1;
   long   last = 0;
   for(int i = count - 1; i >= 0; i--) // alt nach neu
     {
      long ny  = (long)r[i].time - shift;
      long day = ny / 86400;
      int  m   = (int)(ny % 86400 / 60) - 570;
      if(day >= today || m < 0 || m >= 390)
         continue;
      if(day != last)
        {
         // unvollstaendige Tage (Feiertage, halbe Tage) ueberschreiben
         if(n < 0 || (bars[n] >= 76 && n < 59))
            n++;
         last = day;
         bars[n] = 0;
         sessOpen[n] = r[i].open;
        }
      bars[n]++;
      for(int k = m / 30; k < 13; k++)
         step[n][k] = r[i].close;
     }
   if(n >= 0 && bars[n] < 76)
      n--;
   g_noiseVol = 0;
   if(n < 14)
     {
      if(count >= 7000)
         g_noiseDay = today;
      return false; // zu wenig Historie
     }
   g_noiseDay = today;
   double sum = 0;
   double sq  = 0;
   for(int k = 0; k < 13; k++)
      g_noise[k] = 0;
   for(int d = n - 13; d <= n; d++)
     {
      for(int k = 0; k < 13; k++)
         g_noise[k] += MathAbs(step[d][k] / sessOpen[d] - 1.0) / 14.0;
      double ret = step[d][12] / step[d - 1][12] - 1.0;
      sum += ret;
      sq  += ret * ret;
     }
   g_noiseVol  = MathSqrt(MathMax(0.0, sq / 14.0 - sum * sum / 196.0));
   g_noisePrev = step[n][12];
   return (g_noiseVol > 0);
  }

// Entscheidung alle 30 Minuten von 10:00 bis 15:30 New York. Schluss um 16:00 macht ManagePosition.
void CheckNoise()
  {
   long shift = (long)(ServerNow() - UtcToNy(ServerToUtc(ServerNow())));
   long ny    = (long)g_lastBar - shift;
   long today = ny / 86400;
   int  since = (int)(ny % 86400 / 60) - 570;
   if(since < 30 || since >= 390 || since % 30 != 0)
     {
      if(since < 0 || since >= 390)
         g_status = "wartet auf New York 9:30";
      return;
     }
   MqlRates r[];
   ArraySetAsSeries(r, true);
   int count = CopyRates(_Symbol, PERIOD_M5, 1, since / 5, r);
   double open  = 0;
   double price = 0;
   double avg   = 0;
   int    used  = 0;
   for(int i = count - 1; i >= 0; i--)
     {
      long t = (long)r[i].time - shift;
      if(t / 86400 != today || t % 86400 < 570 * 60)
         continue;
      if(used == 0)
         open = r[i].open;
      price = r[i].close;
      avg  += (r[i].high + r[i].low + r[i].close) / 3.0;
      used++;
     }
   if(used < since / 5 - 2 || !LoadNoiseProfile(today, shift))
     {
      g_status = "zu wenig Kursdaten";
      return;
     }
   avg /= used;
   double band  = g_noise[since / 30 - 1];
   double upper = MathMax(open, g_noisePrev) * (1.0 + band);
   double lower = MathMin(open, g_noisePrev) * (1.0 - band);
   bool goLong  = (price > upper && price > avg);
   bool goShort = (price < lower && price < avg);

   ulong ticket = 0;
   if(FindOwnPosition(ticket) && PositionSelectByTicket(ticket))
     {
      bool isLong = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      if(isLong ? price >= MathMax(upper, avg) : price <= MathMin(lower, avg))
         return; // Trend haelt
      CloseOwn(ticket, "zurueck in der Noise Area");
     }
   if(!goLong && !goShort)
     {
      g_status = "Kurs in der Noise Area, kein Trade";
      return;
     }
   string block = BlockReason();
   if(block != "")
     {
      g_status = block;
      return;
     }
   double entry = SymbolInfoDouble(_Symbol, goLong ? SYMBOL_ASK : SYMBOL_BID);
   double dist  = InpNoiseStop * g_noiseVol * open;
   double tick  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double cost  = SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(entry <= 0 || dist <= 0 || tick <= 0 || cost > dist * 0.05)
     {
      g_status = "Signal verworfen: Spread zu hoch";
      return;
     }
   double sl = goLong ? entry - dist : entry + dist;
   SendOrder(goLong, entry, NormalizeDouble(MathRound(sl / tick) * tick, _Digits), 0);
  }

//+------------------------------------------------------------------+
//| Gold: ICC auf H4 (Indication, Correction, Continuation)          |
//+------------------------------------------------------------------+
datetime g_lastH4 = 0;

// Stop folgt dem besten Kurs im Abstand von 2R
void TrailStop(ulong ticket)
  {
   double r = LoadState("trail_" + _Symbol, 0);
   if(r <= 0)
      return;
   bool   isLong = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
   double entry  = PositionGetDouble(POSITION_PRICE_OPEN);
   double now    = SymbolInfoDouble(_Symbol, isLong ? SYMBOL_BID : SYMBOL_ASK);
   double tick   = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double sl     = PositionGetDouble(POSITION_SL);
   if(now <= 0 || tick <= 0)
      return;
   double best = LoadState("best_" + _Symbol, entry);
   if(isLong ? now > best : now < best)
     {
      best = now;
      GlobalVariableSet(Key("best_" + _Symbol), best);
     }
   double want = isLong ? best - 2.0 * r : best + 2.0 * r;
   want = NormalizeDouble(MathRound(want / tick) * tick, _Digits);
   // nur nachziehen, wenn es sich lohnt, damit der Broker nicht mit Aenderungen ueberflutet wird
   if(isLong ? want > sl + 0.05 * r : want < sl - 0.05 * r)
      if(!trade.PositionModify(ticket, want, PositionGetDouble(POSITION_TP)))
         Print("PropGuard: Stop nachziehen fehlgeschlagen (", trade.ResultRetcodeDescription(), ")");
  }

// Tagestrend: letzter Tagesschluss ueber oder unter dem EMA 20
int DayTrend()
  {
   MqlRates d[];
   ArraySetAsSeries(d, true);
   int count = CopyRates(_Symbol, PERIOD_D1, 1, 150, d);
   if(count < 60)
      return 0;
   double ema = d[count - 1].close;
   for(int i = count - 2; i >= 0; i--)
      ema += 2.0 / 21.0 * (d[i].close - ema);
   return d[0].close > ema ? 1 : (d[0].close < ema ? -1 : 0);
  }

// 1. Ausbruch ueber das letzte Swing-Hoch, 2. Korrektur um den Anteil depth, 3. Schluss ueber dem Hoch der Vorkerze
// side: so viele Kerzen links und rechts bestaetigen ein Swing
int TrendSignal(double depth, int side, double &stop)
  {
   MqlRates r[];
   ArraySetAsSeries(r, true);
   int count = CopyRates(_Symbol, PERIOD_H4, 1, 500, r);
   if(count < 200)
      return 0;
   double sh = 0, sl = 0, leg0 = 0, leg1 = 0, ext = 0;
   int    ih = 0, il = 0, dir = 0, age = 0, sig = 0;
   bool   corr = false;
   double atr = r[count - 1].high - r[count - 1].low;
   for(int i = count - 2; i >= 0; i--) // alt nach neu
     {
      sig = 0;
      atr += 2.0 / 28.0 * (MathMax(r[i].high, r[i + 1].close) - MathMin(r[i].low, r[i + 1].close) - atr);
      if(i > count - 2 - 2 * side)
         continue;
      int  m = i + side; // Swing steht erst nach side weiteren Kerzen fest
      bool isHigh = true;
      bool isLow  = true;
      for(int k = 1; k <= side; k++)
        {
         if(r[m].high < r[m + k].high || r[m].high < r[m - k].high)
            isHigh = false;
         if(r[m].low > r[m + k].low || r[m].low > r[m - k].low)
            isLow = false;
        }
      if(isHigh)
        {
         sh = r[m].high;
         ih = m;
        }
      if(isLow)
        {
         sl = r[m].low;
         il = m;
        }
      if(dir != 0)
        {
         age++;
         bool up = (dir > 0);
         if(!corr && (up ? r[i].high > leg1 : r[i].low < leg1))
            leg1 = up ? r[i].high : r[i].low;
         double back = leg1 - depth * (leg1 - leg0);
         if(!corr && (up ? r[i].low <= back : r[i].high >= back))
           {
            corr = true;
            ext  = up ? r[i].low : r[i].high;
           }
         if(corr)
            ext = up ? MathMin(ext, r[i].low) : MathMax(ext, r[i].high);
         if((up ? r[i].close < leg0 : r[i].close > leg0) || age > 60)
            dir = 0;
         else
            if(corr && (up ? r[i].close > r[i + 1].high : r[i].close < r[i + 1].low))
              {
               sig  = dir;
               stop = up ? ext - 0.1 * atr : ext + 0.1 * atr;
               dir  = 0;
              }
        }
      bool breakUp   = (sh > 0 && r[i].close > sh);
      bool breakDown = (sl > 0 && r[i].close < sl);
      if(!breakUp && !breakDown)
         continue;
      int from = breakUp ? il : ih; // Beginn der Bewegung
      if(breakUp)
         sh = 0;
      else
         sl = 0;
      if(from <= i || from - i > 100)
         continue;
      double start = breakUp ? r[from].low : r[from].high;
      for(int k = from; k > i; k--)
         start = breakUp ? MathMin(start, r[k].low) : MathMax(start, r[k].high);
      dir  = breakUp ? 1 : -1;
      leg0 = start;
      leg1 = breakUp ? r[i].high : r[i].low;
      age  = 0;
      corr = false;
     }
   return sig;
  }

// Funded: Trend-Ausbrueche auf H1 (20/55/100 Kerzen, EMA 10/30, Vortageshoch/-tief), Kerzenschluss 02:00-12:00 New York
int BreakoutSignal(int trend, double &dist)
  {
   MqlRates r[];
   MqlRates d[];
   ArraySetAsSeries(r, true);
   ArraySetAsSeries(d, true);
   int count = CopyRates(_Symbol, PERIOD_H1, 1, 500, r);
   if(trend == 0 || count < 200 || CopyRates(_Symbol, PERIOD_D1, 1, 1, d) != 1)
      return 0;
   long shift = (long)(ServerNow() - UtcToNy(ServerToUtc(ServerNow())));
   int  hour  = (int)(((long)r[0].time + 3600 - shift) % 86400 / 3600);
   if(hour < 2 || hour >= 12)
      return 0;
   double atr  = r[count - 1].high - r[count - 1].low;
   double fast = r[count - 1].close;
   double slow = fast;
   bool   was  = false;
   bool   now  = false;
   for(int i = count - 2; i >= 0; i--)
     {
      atr  += 2.0 / 28.0 * (MathMax(r[i].high, r[i + 1].close) - MathMin(r[i].low, r[i + 1].close) - atr);
      fast += 2.0 / 11.0 * (r[i].close - fast);
      slow += 2.0 / 31.0 * (r[i].close - slow);
      was = now;
      now = (trend > 0 ? fast > slow : fast <= slow);
     }
   dist = 1.8 * atr;
   if(now && !was)
      return trend;
   double level = trend > 0 ? d[0].high : d[0].low;
   if(trend > 0 ? r[0].close > level && r[1].close <= level : r[0].close < level && r[1].close >= level)
      return trend;
   double edge = trend > 0 ? r[1].high : r[1].low;   // Extrem der Kerzen 1..n
   double old  = trend > 0 ? r[2].high : r[2].low;   // Extrem der Kerzen 2..n+1
   for(int n = 2; n <= 100; n++)
     {
      edge = trend > 0 ? MathMax(edge, r[n].high) : MathMin(edge, r[n].low);
      old  = trend > 0 ? MathMax(old, r[n + 1].high) : MathMin(old, r[n + 1].low);
      if(n != 20 && n != 55 && n != 100)
         continue;
      if(trend > 0 ? r[0].close > edge && r[1].close <= old : r[0].close < edge && r[1].close >= old)
         return trend;
     }
   return 0;
  }

datetime g_lastH1 = 0;

// Challenge: ein Setup mit Trailing Stop, bringt am schnellsten zum Ziel.
// Funded: elf Setups mit festem Ziel, viele aehnliche Gewinne passen besser zur Best-Day-Regel.
void CheckTrend()
  {
   datetime barH4 = iTime(_Symbol, PERIOD_H4, 0);
   datetime barH1 = iTime(_Symbol, PERIOD_H1, 0);
   if(barH4 == 0 || barH1 == 0 || barH1 == g_lastH1)
      return;
   bool first = (g_lastH1 == 0);
   bool newH4 = (barH4 != g_lastH4);
   g_lastH1 = barH1;
   g_lastH4 = barH4;
   if(first)
      return;
   bool   funded = (InpPhase == PHASE_FUNDED);
   int    trend  = DayTrend();
   double sl     = 0;
   double wide   = 0;
   int    sig    = 0;
   if(newH4 && trend != 0)
     {
      sig = TrendSignal(0.5, 2, sl);
      double depth[3] = {0.382, 0.5, 0.618};
      for(int i = 0; funded && sig != trend && i < 6; i++)
         sig = TrendSignal(depth[i / 2], i % 2 == 0 ? 2 : 5, sl);
      if(sig != trend)
         sig = 0;
     }
   if(sig == 0 && funded)
      sig = BreakoutSignal(trend, wide);
   if(sig == 0)
     {
      g_status = funded ? "Gold: wartet auf ein Trend-Setup (H1/H4)" : "Gold: wartet auf Ausbruch, Korrektur und Fortsetzung (H4)";
      return;
     }
   double from = SymbolInfoDouble(_Symbol, sig > 0 ? SYMBOL_ASK : SYMBOL_BID);
   OpenGold(sig, wide > 0 ? wide : InpTrendStop * (sig > 0 ? from - sl : sl - from), funded);
  }

datetime g_factoryBar[3];

// Die drei kleinsten Ueberlebenden der Strategie-Fabrik (tests/factory.py), alle in Richtung des Tagestrends:
// H1 Ausbruch 150 Kerzen, M30 Ausbruch 100 Kerzen, M15 Ausbruch 150 Kerzen (nur 08:00-12:00 New York). Stop zieht nach.
void CheckFactory()
  {
   ENUM_TIMEFRAMES frame[3] = {PERIOD_H1, PERIOD_M30, PERIOD_M15};
   int    length[3] = {150, 100, 150};
   double width[3]  = {1.5, 2.0, 3.0};
   int    trend     = DayTrend();
   long   shift     = (long)(ServerNow() - UtcToNy(ServerToUtc(ServerNow())));
   for(int k = 0; k < 3; k++)
     {
      datetime bar = iTime(_Symbol, frame[k], 0);
      if(bar == 0 || bar == g_factoryBar[k])
         continue;
      bool first = (g_factoryBar[k] == 0);
      g_factoryBar[k] = bar;
      int hour = (int)(((long)bar - shift) % 86400 / 3600);
      if(first || trend == 0 || (k == 2 && (hour < 8 || hour >= 12)))
         continue;
      MqlRates r[];
      ArraySetAsSeries(r, true);
      int count = CopyRates(_Symbol, frame[k], 1, 400, r);
      if(count < 300)
         continue;
      double atr = r[count - 1].high - r[count - 1].low;
      for(int i = count - 2; i >= 0; i--)
         atr += 2.0 / 28.0 * (MathMax(r[i].high, r[i + 1].close) - MathMin(r[i].low, r[i + 1].close) - atr);
      double edge = trend > 0 ? r[1].high : r[1].low; // Extrem der Kerzen 1..n
      double old  = trend > 0 ? r[2].high : r[2].low; // Extrem der Kerzen 2..n+1
      for(int i = 2; i <= length[k]; i++)
        {
         edge = trend > 0 ? MathMax(edge, r[i].high) : MathMin(edge, r[i].low);
         old  = trend > 0 ? MathMax(old, r[i + 1].high) : MathMin(old, r[i + 1].low);
        }
      if(trend > 0 ? r[0].close > edge && r[1].close <= old : r[0].close < edge && r[1].close >= old)
        {
         OpenGold(trend, width[k] * atr, false);
         return;
        }
     }
   if(PositionsTotal() == 0)
      g_status = "Fabrik: wartet auf einen Trend-Ausbruch (H1/M30/M15)";
  }

// target: festes Ziel bei 3R statt nachgezogenem Stop
void OpenGold(int sig, double dist, bool target)
  {
   string block = BlockReason();
   if(block != "")
     {
      g_status = block;
      return;
     }
   double entry = SymbolInfoDouble(_Symbol, sig > 0 ? SYMBOL_ASK : SYMBOL_BID);
   double tick  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double cost = SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(entry <= 0 || tick <= 0 || dist <= 0 || cost > dist * 0.1)
     {
      g_status = "Signal verworfen: Stop oder Spread passt nicht";
      return;
     }
   dist = MathMax(dist, entry * 0.0008);
   double sl = sig > 0 ? entry - dist : entry + dist;
   GlobalVariableSet(Key("trail_" + _Symbol), target ? 0 : dist); // 0 = Stop bleibt fest
   GlobalVariableSet(Key("best_" + _Symbol), entry);
   double tp = 0;
   if(target)
      tp = NormalizeDouble(MathRound((entry + sig * 3.0 * dist) / tick) * tick, _Digits);
   SendOrder(sig > 0, entry, NormalizeDouble(MathRound(sl / tick) * tick, _Digits), tp);
  }

//+------------------------------------------------------------------+
//| Anzeige im Chart                                                 |
//+------------------------------------------------------------------+
void ShowPanel()
  {
   if(MQLInfoInteger(MQL_TESTER))
      return;
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   string text = "PropGuardBot  |  ";
   text += MaySend() ? "LIVE" : "NUR SIGNALE (keine Orders)";
   text += "\nEquity: " + DoubleToString(equity, 2);
   if(InpPhase == PHASE_CHALLENGE)
      text += "\nBis zum Ziel: " + DoubleToString(MathMax(0.0, TargetEquity() - equity), 2);
   text += "\nLuft bis Tageslimit (Firma): " + DoubleToString(equity - FirmDayFloor(), 2);
   text += "\nLuft bis Gesamtlimit (Firma): " + DoubleToString(equity - FirmTotalFloor(), 2);
   text += "\nNew York: " + TimeToString(UtcToNy(ServerToUtc(ServerNow())), TIME_DATE | TIME_MINUTES);
   text += "\nStatus: " + g_status;
   Comment(text);
  }

//+------------------------------------------------------------------+
//| Abgleich mit der App                                             |
//+------------------------------------------------------------------+
string Snapshot()
  {
   int entries = 0;
   int losses  = 0;
   double net  = 0;
   if(!TodayStats(entries, losses, net))
      return "";
   string login = IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN));
   string j = "{\"symbol\":" + JsonText(_Symbol) + ",";
   j += "\"account\":" + JsonText(StringSubstr(login, (int)MathMax(0, StringLen(login) - 4))) + ",";
   j += "\"phase\":";
   j += InpPhase == PHASE_FUNDED ? "\"funded\"," : "\"challenge\",";
   j += "\"live\":";
   j += MaySend() ? "true," : "false,";
   j += "\"status\":" + JsonText(g_status) + ",";
   j += JsonNum("equity", AccountInfoDouble(ACCOUNT_EQUITY), 2) + JsonNum("balance", AccountInfoDouble(ACCOUNT_BALANCE), 2);
   j += JsonNum("initial", InpInitialBalance, 2) + JsonNum("target", TargetEquity(), 2);
   j += JsonNum("dayFloor", FirmDayFloor(), 2) + JsonNum("myDayFloor", MyDayFloor(), 2);
   j += JsonNum("totalFloor", FirmTotalFloor(), 2) + JsonNum("myTotalFloor", MyTotalFloor(), 2);
   j += JsonNum("trades", entries, 0) + JsonNum("losses", losses, 0) + JsonNum("maxTrades", InpMaxTradesDay, 0);
   j += JsonNum("dayNet", net, 2) + JsonNum("risk", RiskPct(), 3);
   ulong ticket = 0;
   if(FindOwnPosition(ticket) && PositionSelectByTicket(ticket))
     {
      j += "\"position\":{\"side\":";
      j += PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_SELL ? "\"sell\"," : "\"buy\",";
      j += JsonNum("lots", PositionGetDouble(POSITION_VOLUME), 2) + JsonNum("entry", PositionGetDouble(POSITION_PRICE_OPEN), _Digits);
      j += JsonNum("sl", PositionGetDouble(POSITION_SL), _Digits) + JsonNum("tp", PositionGetDouble(POSITION_TP), _Digits);
      j += "\"profit\":" + DoubleToString(PositionGetDouble(POSITION_PROFIT), 2) + "},";
     }
   j += "\"events\":[";
   for(int i = 0; i < ArraySize(g_events); i++)
     {
      if(i > 0)
         j += ",";
      j += JsonText(g_events[i]);
     }
   return j + "]}";
  }

// Antwort: OK;pausiert;Schliess-Nummer;Alter in Sekunden;Risiko in Tausendstel Prozent
bool ApplyAnswer(string answer)
  {
   string part[];
   if(StringSplit(answer, ';', part) != 5 || part[0] != "OK")
      return false;
   GlobalVariableSet(Key("paused"), (double)StringToInteger(part[1]));
   double risk = (double)StringToInteger(part[4]) / 1000.0;
   if(risk > 0)
      GlobalVariableSet(Key("risk"), risk);
   double closeId = (double)StringToInteger(part[2]);
   // Alte Befehle (Bot war offline) werden nicht nachtraeglich ausgefuehrt
   if(closeId > 0 && closeId != LoadState("close_" + _Symbol, 0))
     {
      GlobalVariableSet(Key("close_" + _Symbol), closeId);
      if(StringToInteger(part[3]) < 120)
         g_closeWanted = true;
     }
   return true;
  }

void SyncApp()
  {
   if(!AppOn() || TimeLocal() < g_nextSync)
      return;
   string body = Snapshot();
   if(body == "")
      return;
   char data[];
   char result[];
   string resultHeaders;
   int size = StringToCharArray(body, data, 0, WHOLE_ARRAY, CP_UTF8);
   ArrayResize(data, size - 1); // ohne Nullzeichen am Ende
   string headers = "Content-Type: application/json\r\nX-Bot-Key: " + InpAppKey + "\r\n";
   int code = WebRequest("POST", InpAppUrl + "/api/bot", headers, 3000, data, result, resultHeaders);
   if(code == 200 && ApplyAnswer(CharArrayToString(result, 0, WHOLE_ARRAY, CP_UTF8)))
     {
      ArrayResize(g_events, 0);
      g_nextSync = TimeLocal() + 5;
      return;
     }
   // Bei Fehlern seltener versuchen: WebRequest haelt den Bot so lange an
   g_nextSync = TimeLocal() + 30;
   Print("PropGuard: App nicht erreichbar (Code ", code, "). Adresse in MT5 unter Extras > Optionen > Expert Advisors erlaubt?");
  }

//+------------------------------------------------------------------+
//| Ereignisse                                                       |
//+------------------------------------------------------------------+
int Fail(string msg)
  {
   Alert("PropGuard startet nicht: ", msg);
   return INIT_PARAMETERS_INCORRECT;
  }

int OnInit()
  {
   bool tester = (bool)MQLInfoInteger(MQL_TESTER);
   if(!tester && InpAccountLogin != AccountInfoInteger(ACCOUNT_LOGIN))
      return Fail("InpAccountLogin passt nicht zum eingeloggten Konto.");
   if(InpInitialBalance <= 0)
      return Fail("InpInitialBalance (Startgroesse) fehlt.");
   if(InpRoomLeft < 0 || InpRoomLeft > InpInitialBalance * InpFirmMaxPct / 100.0)
      return Fail("InpRoomLeft kann nicht groesser als der erlaubte Gesamtverlust sein.");
   if(InpRiskPct <= 0 || InpRiskPct > 1.0 || InpRiskFundedPct < 0 || InpRiskFundedPct > 1.0)
      return Fail("Das Risiko pro Trade muss zwischen 0 und 1 % liegen.");
   if(RoomShare() < 2.0)
      return Fail("InpRoomShare muss 0 oder mindestens 2 sein.");
   if(InpNoiseStop <= 0 || InpTrendStop <= 0 || InpTrendStop > 1.0 || InpDayProfitCapPct <= 0)
      return Fail("InpNoiseStop, InpTrendStop oder InpDayProfitCapPct ist ungueltig.");
   if(InpDayStopPct <= 0 || InpDayStopPct >= InpFirmDailyPct)
      return Fail("InpDayStopPct muss kleiner als das Tageslimit der Firma sein.");
   if(InpTotalBufferPct < 0 || BufferPct() >= InpFirmMaxPct)
      return Fail("InpTotalBufferPct ist ungueltig.");
   if(InpRR <= 0 || InpSweepBars < 2 || InpSweepBars > 40 || InpMinStopAtr <= 0 || InpMaxStopAtr < InpMinStopAtr
      || InpMaxTradesDay < 1 || InpMaxLossesDay < 1 || InpFlatHour < 11 || InpFlatHour > 23)
      return Fail("Strategie-Einstellungen sind ungueltig.");

   if(InpAppUrl != "" && StringFind(InpAppUrl, "https://") != 0)
      return Fail("InpAppUrl muss mit https:// beginnen.");

   trade.SetExpertMagicNumber(InpMagic);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.SetDeviationInPoints(50);

   double equity  = AccountInfoDouble(ACCOUNT_EQUITY);
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   g_lastBar = 0;
   g_lastH4  = 0;
   g_lastH1  = 0;
   ArrayInitialize(g_factoryBar, 0);
   g_peak = MathMax(LoadState("peak", 0), MathMax(InpKnownPeak, MathMax(equity, InpInitialBalance)));
   // Rettung: aus dem Restabstand laut Dashboard den Hoechststand zurueckrechnen. Nur einmal je eingetragenem Wert.
   if(InpRoomLeft > 0 && LoadState("room", 0) != InpRoomLeft)
     {
      g_peak = equity - InpRoomLeft + InpInitialBalance * InpFirmMaxPct / 100.0;
      GlobalVariableSet(Key("room"), InpRoomLeft);
     }
   long today  = (long)(ServerToUtc(ServerNow()) / 86400);
   g_dayKey    = (long)LoadState("day", 0);
   g_dayAnchor = LoadState("anchor", 0);
   if(g_dayKey != today || g_dayAnchor <= 0)
     {
      // Start mitten am Tag: Tagesanfang aus der Historie zurueckrechnen
      g_dayKey = today;
      int entries = 0;
      int losses  = 0;
      double net  = 0;
      if(!TodayStats(entries, losses, net))
         return Fail("Kontohistorie nicht lesbar.");
      g_dayAnchor = MathMax(balance - net, MathMax(equity, balance));
     }
   SaveState();
   EventSetTimer(1);
   ShowPanel();
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   Comment("");
  }

void Guard()
  {
   UpdateState();
   ulong ticket = 0;
   if(FindOwnPosition(ticket))
      ManagePosition(ticket);
   else
     {
      g_closeWanted = false;
      if(LoadState("test_" + _Symbol, 0) > 0)
         GlobalVariableSet(Key("test_" + _Symbol), 0);
     }
  }

bool g_testDone = false;

// Prueft Order, Stop Loss, Schliessen und Meldungen mit der kleinsten Groesse. Prop-Konten melden sich oft auch als
// Demo, deshalb zaehlt der Servername.
void TestTrade()
  {
   if(!InpTestTrade || g_testDone || MQLInfoInteger(MQL_TESTER))
      return;
   g_testDone = true;
   if(StringFind(AccountInfoString(ACCOUNT_SERVER), "MetaQuotes") != 0)
     {
      Notify("Testtrade abgelehnt: nur auf dem MetaQuotes-Demokonto erlaubt");
      return;
     }
   if(!InpAllowTrading || PositionsTotal() > 0)
     {
      Notify("Testtrade nicht moeglich: Orders sind aus oder es ist schon eine Position offen");
      return;
     }
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if(ask <= 0)
      return;
   double sl = NormalizeDouble(ask * 0.98, _Digits);
   double tp = NormalizeDouble(ask * 1.02, _Digits);
   if(trade.Buy(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), _Symbol, 0, sl, tp, "PropGuard Test") && trade.ResultRetcode() == TRADE_RETCODE_DONE)
     {
      GlobalVariableSet(Key("test_" + _Symbol), 1);
      g_status = "Testtrade offen, schliesst nach 3 Minuten";
      Notify("Testtrade geoeffnet, schliesst nach 3 Minuten");
     }
   else
     {
      g_status = "Testtrade abgelehnt: " + trade.ResultRetcodeDescription();
      Notify(g_status);
     }
  }

// Meldet jede geschlossene Position, auch bei Stop Loss oder Take Profit
void OnTradeTransaction(const MqlTradeTransaction &trans, const MqlTradeRequest &request, const MqlTradeResult &res)
  {
   if(trans.type != TRADE_TRANSACTION_DEAL_ADD || trans.symbol != _Symbol || !HistoryDealSelect(trans.deal))
      return;
   if(HistoryDealGetInteger(trans.deal, DEAL_MAGIC) == InpMagic && HistoryDealGetInteger(trans.deal, DEAL_ENTRY) != DEAL_ENTRY_IN)
     {
      double net = DealNet(trans.deal);
      string amount = DoubleToString(net, 2);
      if(net > 0)
         amount = "+" + amount;
      Notify("Position geschlossen: " + amount);
     }
  }

void OnTimer()
  {
   if(TerminalInfoInteger(TERMINAL_CONNECTED))
     {
      Guard();
      SyncApp();
      if(g_closeWanted)
         Guard(); // Schliessen aus der App sofort ausfuehren
      SendTelegram();
     }
   ShowPanel();
  }

void OnTick()
  {
   Guard();
   TestTrade();
   datetime bar = iTime(_Symbol, PERIOD_M5, 0);
   if(bar == 0 || bar == g_lastBar)
      return;
   bool first = (g_lastBar == 0);
   g_lastBar = bar;
   if(first) // nach dem Start erst die naechste volle Kerze abwarten
      return;
   if(IsNoise())
      CheckNoise();
   else
      if(IsTrend())
        {
         if(InpStrategy == STRAT_FACTORY)
            CheckFactory();
         else
            CheckTrend();
        }
      else
         CheckEntry();
  }
//+------------------------------------------------------------------+
