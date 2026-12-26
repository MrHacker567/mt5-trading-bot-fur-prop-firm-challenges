#include <bits/stdc++.h>
using namespace std; typedef long datetime; typedef unsigned int uint; typedef unsigned long ulong_; 
#define ulong ulong_
struct MqlRates{long time;double open,high,low,close;}; struct MqlDateTime{int year,mon,day,hour,min,sec,day_of_week,day_of_year;};
template<class T> struct Arr{vector<T> v; T&operator[](int i){return v.at(i);} const T&operator[](int i)const{return v.at(i);}};
template<class T> void ArraySetAsSeries(Arr<T>&,bool){}
#define ZeroMemory(x) memset(&x,0,sizeof(x))
enum{MQL_TESTER,ACCOUNT_LOGIN,TERMINAL_CONNECTED,SYMBOL_TRADE_STOPS_LEVEL,POSITION_MAGIC,POSITION_TIME,DEAL_MAGIC,DEAL_ENTRY,DEAL_TYPE};
enum{DEAL_ENTRY_IN,DEAL_ENTRY_OUT};enum{DEAL_TYPE_BUY,DEAL_TYPE_SELL,DEAL_TYPE_BALANCE};
enum DP{DEAL_PROFIT,DEAL_SWAP,DEAL_COMMISSION};enum AD{ACCOUNT_EQUITY,ACCOUNT_BALANCE,ACCOUNT_MARGIN_FREE};enum PD{POSITION_SL,POSITION_TP,POSITION_VOLUME,POSITION_PRICE_OPEN,POSITION_PROFIT};enum PS{POSITION_SYMBOL};
enum SD{SYMBOL_BID,SYMBOL_ASK,SYMBOL_VOLUME_STEP,SYMBOL_VOLUME_MIN,SYMBOL_VOLUME_MAX,SYMBOL_TRADE_TICK_SIZE};
enum ENUM_ORDER_TYPE{ORDER_TYPE_BUY,ORDER_TYPE_SELL};enum{PERIOD_M5,PERIOD_D1,PERIOD_H4,PERIOD_H1};enum{TIME_DATE=1,TIME_MINUTES=2};
enum{TRADE_RETCODE_DONE=10009,TRADE_RETCODE_DONE_PARTIAL,TRADE_RETCODE_PLACED=10008};enum{INIT_SUCCEEDED,INIT_PARAMETERS_INCORRECT};
const string _Symbol="BTCUSD";const double _Point=0.01;const int _Digits=2;
struct Bar{long t;double o,h,l,c;};vector<Bar> B;vector<double> DH,DL;vector<int> dayIdx;
size_t cur;long nowT;double px,bal,SPR=0.0003;bool verbose=false;
struct Pos{bool on=false;bool buy;double lots,e,sl,tp;long t;double risk;}P;struct Deal{long t;int entry;double p;};vector<Deal> D;vector<double> Rs;vector<long> RT;map<string,double> GV;map<string,int> why;
double half(){return px*SPR/2;}double bid(){return px-half();}double ask(){return px+half();}
double pnl(){return !P.on?0:(P.buy?bid()-P.e:P.e-ask())*P.lots;}double eq(){return bal+pnl();}
void closeAt(double p){double g=(P.buy?p-P.e:P.e-p)*P.lots;bal+=g;D.push_back({nowT,1,g});Rs.push_back(g/P.risk);RT.push_back(nowT);P.on=false;}
template<class A,class C>auto MathMax(A a,C b){return a>b?a:b;}template<class A,class C>auto MathMin(A a,C b){return a<b?a:b;}
double MathRound(double x){return round(x);}double MathFloor(double x){return floor(x);}double MathAbs(double x){return fabs(x);}double NormalizeDouble(double x,int d){double m=pow(10,d);return round(x*m)/m;}
void TimeToStruct(long t,MqlDateTime&m){time_t x=t;struct tm g;gmtime_r(&x,&g);m={g.tm_year+1900,g.tm_mon+1,g.tm_mday,g.tm_hour,g.tm_min,g.tm_sec,g.tm_wday,g.tm_yday};}
long StructToTime(MqlDateTime&m){struct tm g{};g.tm_year=m.year-1900;g.tm_mon=m.mon-1;g.tm_mday=m.day;g.tm_hour=m.hour;g.tm_min=m.min;return timegm(&g);}
long TimeCurrent(){return nowT;}long TimeTradeServer(){return nowT;}long TimeGMT(){return nowT;}
// Handy-App
double MathSqrt(double x){return sqrt(x);}
enum{TERMINAL_NOTIFICATIONS_ENABLED=900,POSITION_TYPE=901,POSITION_TYPE_BUY=0,POSITION_TYPE_SELL=1,WHOLE_ARRAY=-1,CP_UTF8=65001,TRADE_TRANSACTION_DEAL_ADD=6};
struct MqlTradeTransaction{int type;string symbol;ulong deal;};struct MqlTradeRequest{};struct MqlTradeResult{};bool HistoryDealSelect(ulong){return true;}
inline bool g_live=false;inline string g_url;void SendNotification(string){}string StringSubstr(string s,int a,int n=-1){return s.substr(a,n<0?string::npos:n);}int StringLen(string s){return s.size();}long StringToInteger(string s){return atol(s.c_str());}
void StringReplace(string&s,string a,string b){for(size_t p=0;(p=s.find(a,p))!=string::npos;p+=b.size())s.replace(p,a.size(),b);}
int StringSplit(string s,char c,Arr<string>&o){o.v.clear();stringstream q(s);string x;while(getline(q,x,c))o.v.push_back(x);return o.v.size();}
template<class T>int ArraySize(Arr<T>&a){return a.v.size();}template<class T>void ArrayResize(Arr<T>&a,int n){a.v.resize(n);}
int StringToCharArray(string s,Arr<char>&a,int,int,int){a.v.assign(s.begin(),s.end());a.v.push_back(0);return a.v.size();}string CharArrayToString(Arr<char>&a,int,int,int){return string(a.v.begin(),a.v.end());}
long TimeLocal(){return time(0);}
inline string g_tgBody;inline int g_tgCode=200; // Telegram wird nie wirklich angerufen
int WebRequest(string m,string url,string hd,int,Arr<char>&d,Arr<char>&r,string&){if(url.find("telegram")!=string::npos){g_tgBody=string(d.v.begin(),d.v.end());return g_tgCode;}{ofstream f("build/body.json");f.write(d.v.data(),d.v.size());}StringReplace(hd,"\r\n","\n");{ofstream f("build/headers.txt");f<<hd;}StringReplace(url,"https://test",g_url);FILE*p=popen(("curl -s --noproxy '*' -w '\n%{http_code}' -X "+m+" -H @build/headers.txt --data-binary @build/body.json "+url).c_str(),"r");string o;char b[999];while(fgets(b,999,p))o+=b;pclose(p);size_t k=o.rfind('\n');string t=o.substr(0,k);r.v.assign(t.begin(),t.end());return atoi(o.c_str()+k+1);}
long MQLInfoInteger(int){return !g_live;}long TerminalInfoInteger(int){return 1;}long AccountInfoInteger(int){return 1;}long SymbolInfoInteger(string,int){return 0;}
double AccountInfoDouble(AD a){return a==ACCOUNT_BALANCE?bal:eq();}
double SymbolInfoDouble(string,SD d){switch(d){case SYMBOL_BID:return bid();case SYMBOL_ASK:return ask();case SYMBOL_VOLUME_STEP:case SYMBOL_VOLUME_MIN:return .01;case SYMBOL_VOLUME_MAX:return 1000;default:return .01;}}
string IntegerToString(long x){return to_string(x);}string DoubleToString(double x,int d){char b[64];snprintf(b,64,"%.*f",d,x);return b;}string TimeToString(long,int){return "";}
int StringFind(string a,string b){size_t p=a.find(b);return p==string::npos?-1:(int)p;}
const char*cs(const string&s){return s.c_str();}const char*cs(const char*s){return s;}template<class...A>string StringFormat(const char*f,A...a){char b[500];snprintf(b,500,f,cs(a)...);return b;}
template<class...A>void Print(A...a){ostringstream o;(o<<...<<a);string s=o.str();if(verbose)cout<<nowT<<" "<<s<<"\n";size_t p=s.find("Grund: ");if(p!=string::npos)why[s.substr(p+7)]++;else why[s.substr(0,32)]++;}
template<class...A>void Alert(A...a){(cout<<...<<a)<<endl;}void Comment(string){}
bool GlobalVariableCheck(string k){return GV.count(k);}double GlobalVariableGet(string k){return GV[k];}void GlobalVariableSet(string k,double v){GV[k]=v;}void GlobalVariablesFlush(){}
vector<int> sel;bool HistorySelect(long a,long b){sel.clear();for(int i=(int)D.size()-1;i>=0&&D[i].t>=a;i--)if(D[i].t<=b)sel.push_back(i);return true;}int HistoryDealsTotal(){return sel.size();}ulong HistoryDealGetTicket(int i){return sel[i]+1;}
double HistoryDealGetDouble(ulong t,DP p){return p==DEAL_PROFIT?D[t-1].p:0;}extern long InpMagic;long HistoryDealGetInteger(ulong t,int p){return p==DEAL_MAGIC?InpMagic:p==DEAL_ENTRY?D[t-1].entry:0;}
int PositionsTotal(){return P.on;}int OrdersTotal(){return 0;}ulong PositionGetTicket(int){return 1;}bool PositionSelectByTicket(ulong){return P.on;}long PositionGetInteger(int p){return p==POSITION_MAGIC?InpMagic:p==POSITION_TYPE?!P.buy:P.t;}double PositionGetDouble(PD p){return p==POSITION_SL?P.sl:p==POSITION_TP?P.tp:p==POSITION_VOLUME?P.lots:p==POSITION_PRICE_OPEN?P.e:pnl();}string PositionGetString(PS){return _Symbol;}
bool OrderCalcProfit(ENUM_ORDER_TYPE t,string,double l,double a,double b,double&o){o=(t==ORDER_TYPE_BUY?b-a:a-b)*l;return true;}bool OrderCalcMargin(ENUM_ORDER_TYPE,string,double l,double e,double&m){m=l*e/30;return true;}
int CopyRates(string,int,int s,int n,Arr<MqlRates>&r){r.v.clear();for(int i=0;i<n&&(long)cur-s-i>=0;i++){auto&b=B[cur-s-i];r.v.push_back({b.t,b.o,b.h,b.l,b.c});}return r.v.size();}
double iHigh(string,int,int s){int d=dayIdx[cur]-s;return d<0?0:DH[d];}double iLow(string,int,int s){int d=dayIdx[cur]-s;return d<0?0:DL[d];}long iTime(string,int,int){return B[cur].t;}void EventSetTimer(int){}void EventKillTimer(){}
struct CTrade{bool PositionModify(ulong,double sl,double){P.sl=sl;return true;}void SetExpertMagicNumber(long){}void SetTypeFillingBySymbol(string){}void SetDeviationInPoints(int){}bool PositionClose(ulong){closeAt(P.buy?bid():ask());return true;}string ResultRetcodeDescription(){return "";}uint ResultRetcode(){return TRADE_RETCODE_DONE;}
bool op(bool b,double l,double sl,double tp){double e=b?ask():bid();P={true,b,l,e,sl,tp,nowT,fabs(e-sl)*l};D.push_back({nowT,0,0});return true;}bool Buy(double l,string,double,double s,double t,string){return op(true,l,s,t);}bool Sell(double l,string,double,double s,double t,string){return op(false,l,s,t);}};
#include "ea.inc"
long srv(long u){return u+7200+(IsUsDst(u)?3600:0);}
struct Res{int st;size_t end;double worstDay,minRoom;};
// st 1=pass 2=breach 0=open. Firm check is independent from the EA
Res run(size_t s,size_t e,double init,bool firm){bal=init;P.on=false;D.clear();GV.clear();cur=s;nowT=B[s].t;px=B[s].o;if(OnInit()!=0)exit(1);
 double pk=init,anc=init;long day=-1;Res R{0,e,0,1e18};
 for(cur=s;cur<e;cur++){auto&b=B[cur];nowT=b.t;px=b.o;long ut=b.t-ServerOffsetSec();
  if(ut/86400!=day){day=ut/86400;anc=max(bal,eq());}
  if(P.on&&(P.buy?bid()<=P.sl:ask()>=P.sl))closeAt(P.buy?bid():ask()); // gap: schlechterer Kurs
  OnTick();
  if(P.on){nowT=b.t+100;bool up=P.buy;px=up?b.l:b.h; // unguenstige Seite zuerst
   if(up?bid()<=P.sl:ask()>=P.sl)closeAt(P.sl);
   double q=eq();R.worstDay=max(R.worstDay,(anc-q)/init);double fl=min(max(pk,init)-.06*init,init);R.minRoom=min(R.minRoom,(q-fl)/init);
   if(firm&&(q<=max(anc*.97,anc-.03*init)||q<=fl)){R.st=2;R.end=cur;return R;}
   if(P.on){OnTick();}
   if(P.on){nowT=b.t+200;px=up?b.h:b.l;if(up?bid()>=P.tp:ask()<=P.tp){closeAt(P.tp);}else pk=max(pk,eq());}
   if(P.on)OnTick();}
  pk=max(pk,eq());
  if(P.on){nowT=b.t+290;px=b.c;OnTick();}
  if(firm&&!P.on&&bal>=init*1.05){R.st=1;R.end=cur;return R;}
 }return R;}
int main(int c,char**v){ifstream f(v[1]);Bar b;long pd=-1;while(f>>b.t>>b.o>>b.h>>b.l>>b.c){b.t=srv(b.t);if(b.t/86400!=pd){pd=b.t/86400;DH.push_back(b.h);DL.push_back(b.l);}DH.back()=max(DH.back(),b.h);DL.back()=min(DL.back(),b.l);B.push_back(b);dayIdx.push_back(DH.size()-1);}
 auto at=[&](int y){struct tm g{};g.tm_year=y-1900;g.tm_mday=1;long t=timegm(&g);return (size_t)(lower_bound(B.begin(),B.end(),t,[](const Bar&a,long x){return a.t<x;})-B.begin());};
 string mode=v[2];SPR=atof(v[3]);InpRR=atof(v[4]);InpUseLondon=atoi(v[5]);InpUseNewYork=atoi(v[6]);InpRiskPct=atof(v[7]);
 if(c>8)verbose=true;

if(mode=="check"){int bad=0;auto ck=[&](bool ok,const char*n){printf("%s %s\n",ok?"OK  ":"FAIL",n);bad+=!ok;};
 ck(!IsUsDst(1741503599)&&IsUsDst(1741503600),"DST Start 2025-03-09 07:00 UTC");ck(IsUsDst(1762063199)&&!IsUsDst(1762063200),"DST Ende 2025-11-02 06:00 UTC");
 InpInitialBalance=5000;InpRiskPct=0.5;InpPhase=PHASE_CHALLENGE;InpDayStopPct=1;InpMaxTradesDay=2;InpMaxLossesDay=2;
 auto step=[&](){g_nextSync=0;OnTimer();};
 auto fresh=[&](double b0){P.on=false;D.clear();GV.clear();why.clear();cur=5000;nowT=B[cur].t;px=B[cur].o;bal=b0;return OnInit();};
 fresh(5000);ck(fabs(FirmTotalFloor()-4700)<1e-6,"Trailing-Limit Start 4700");bal=5100;UpdateState();ck(fabs(FirmTotalFloor()-4800)<1e-6,"zieht auf 4800 nach");bal=5000;UpdateState();ck(fabs(FirmTotalFloor()-4800)<1e-6,"faellt nicht zurueck");
 OnInit();ck(fabs(FirmTotalFloor()-4800)<1e-6&&fabs(g_dayAnchor-5000)<101,"Neustart behaelt Hoechststand");bal=5600;UpdateState();ck(fabs(FirmTotalFloor()-5000)<1e-6,"rastet bei 5000 ein");
 fresh(5000);P={true,true,1,px,0,px*2,nowT-300,1};Guard();ck(!P.on,"Position ohne SL wird geschlossen");
 fresh(5000);P={true,true,1,px+40,px-500,px*2,nowT-300,1};Guard();ck(P.on,"kleiner Verlust bleibt offen");px-=40;Guard();ck(!P.on,"Tagesstopp 1% schliesst");ck(BlockReason()!="","danach kein neuer Trade");
 fresh(5000);P={true,true,1,px-270,px-900,px*2,nowT-300,1};Guard();ck(!P.on,"Ziel erreicht schliesst");ck(BlockReason().find("Gewinnziel")==0,"danach gestoppt");
 fresh(5000);D={{nowT,0,0},{nowT,1,-25},{nowT,0,0},{nowT,1,-25}};ck(BlockReason()!="","2 Trades am Tag = Schluss");
 fresh(4760);ck(RiskMoney()<=2.01,"Risiko schrumpft nahe am Limit");ck(CalcLots(true,60000,50000,25)==0,"Mindestlot wird nie aufgerundet");
 ck(IsTradingDay(6)&&IsTradingDay(0)&&!IsTradingDay(1)&&!IsTradingDay(5),"BTC automatisch nur Sa/So");
 fresh(5000);GV[Key("peak")]=5150;UpdateState();ck(fabs(FirmTotalFloor()-4850)<1e-6,"Hoechststand vom zweiten Chart uebernommen");
 InpCommissionPct=0.04;ck(fabs(CalcLots(true,60000,59900,25)-0.2)<1e-9,"BTC-Kommission im Risiko (25/(100+24)=0.20)");
 InpPhase=PHASE_FUNDED;fresh(5000);P={true,true,1,px-40,px-900,0,nowT-300,1};Guard();ck(!P.on&&BlockReason().find("Tagesgewinn")==0,"Funded: Deckel schliesst und sperrt den Tag");bal=5000;ck(BlockReason()!="","Funded: Deckel bleibt bis zum naechsten Tag");InpPhase=PHASE_CHALLENGE;
 g_live=true;InpAllowTrading=true;ck(!MaySend(),"BTC/Gold live nur Signale");InpStrategy=STRAT_NOISE;ck(MaySend(),"Noise Area darf handeln");InpAllowTrading=false;ck(!MaySend(),"ohne Freigabe keine Orders");InpStrategy=STRAT_AUTO;g_live=false;
 InpPhase=PHASE_CHALLENGE;fresh(5000);P={true,true,1,px-270,px-900,0,nowT-60,1};Guard();ck(P.on,"2-Minuten-Regel: Ziel erreicht, wartet noch");nowT+=80;Guard();ck(!P.on,"2-Minuten-Regel: danach geschlossen");
 fresh(5000);P={true,true,1,px+90,px-900,0,nowT-10,1};Guard();ck(!P.on,"2-Minuten-Regel: Limitschutz wartet nie");
 fresh(5000);g_newsAt=nowT+240;ck(BlockReason().find("News")!=string::npos,"News in 4 Minuten: kein Einstieg");g_newsAt=nowT+900;ck(BlockReason()=="","News in 15 Minuten: Einstieg erlaubt");g_newsAt=0;
 g_live=true;InpTelegramToken="T";InpTelegramChat="1";g_tgCode=500;Notify("Test \"a\"");SendTelegram();ck(g_telegram!="","Telegram: Fehler, Text bleibt erhalten");g_tgCode=200;g_nextTelegram=0;SendTelegram();ck(g_telegram==""&&g_tgBody=="{\"chat_id\":\"1\",\"text\":\"BTCUSD: Test \\\"a\\\" | \"}","Telegram: Text korrekt gesendet");InpTelegramToken="";g_live=false;
 InpAccountLogin=1;g_live=true;InpAllowTrading=true;InpTestTrade=true;g_testDone=false;g_server="Upcomers-Server";fresh(5000);TestTrade();ck(!P.on,"Testtrade: auf Prop-Server verboten");g_server="MetaQuotes-Demo";g_testDone=false;fresh(5000);TestTrade();ck(P.on&&P.sl>0&&P.lots==0.01,"Testtrade: kleinste Groesse mit Stop Loss");nowT+=100;Guard();ck(P.on,"Testtrade: bleibt 3 Minuten offen");nowT+=90;Guard();ck(!P.on,"Testtrade: schliesst danach");Guard();TestTrade();ck(!P.on&&LoadState("test_"+_Symbol,0)==0,"Testtrade: nur einmal");InpTestTrade=InpAllowTrading=g_live=false;InpAccountLogin=0;
 {P.on=false;D.clear();GV.clear();bal=4760;InpRoomLeft=60;OnInit();ck(fabs(FirmTotalFloor()-4700)<1e-6,"Rettung: Limit 60 unter dem Kontostand");ck(RiskMoney()<=18.01&&RiskMoney()>10,"Rettung: hoechstens 1/3 vom Rest");bal=4800;UpdateState();OnInit();ck(fabs(FirmTotalFloor()-4700)<1e-6,"Rettung: Neustart verschiebt das Limit nicht");InpRoomLeft=0;}
 if(getenv("APP_URL")){ // echter Abgleich mit dem lokal laufenden App-Server
  g_url=getenv("APP_URL");InpAppUrl="https://test";InpAppKey=getenv("BOT_KEY");InpAccountLogin=1;g_live=true;auto act=[&](const char*j){string c=string("curl -s --noproxy '*' -X POST -H 'authorization: Bearer ")+getenv("APP_KEY")+"' -d '"+j+"' "+g_url+"/api/control >/dev/null";return system(c.c_str());};
  ck(fresh(5000)==INIT_SUCCEEDED,"App: Start mit Kontonummer");P={true,true,0.05,px,px-300,px+600,nowT-300,1};Notify("Test \"Anfuehrung\" \\ Ende");step();ck(ArraySize(g_events)==0,"App: Status und Meldung angekommen");ck(P.on&&!AppPaused(),"App: ohne Befehl bleibt alles offen");
  act("{\"action\":\"risk\",\"value\":0.25}");step();ck(fabs(RiskPct()-0.25)<1e-9,"App: Risiko 0,25 % uebernommen");InpRiskPct=0.05;ck(fabs(RiskPct()-0.05)<1e-9,"App: nie mehr Risiko als in MT5");InpRiskPct=0.5;
  act("{\"action\":\"close\"}");step();ck(!P.on,"App: Position geschlossen");ck(BlockReason()=="in der App pausiert","App: danach pausiert");
  P={true,true,0.05,px,px-300,px+600,nowT-300,1};step();ck(P.on,"App: alter Schliessbefehl wirkt nur einmal");
  InpAppKey="falsch";P.on=false;step();ck(AppPaused(),"App: Pause bleibt ohne Verbindung bestehen");InpAppKey=getenv("BOT_KEY");
  act("{\"action\":\"resume\"}");step();ck(!AppPaused(),"App: Fortsetzen");P={true,false,0.05,px,px+300,px-600,nowT-300,1};step();}
 return bad;}
 if(mode=="edge"){InpInitialBalance=1e7;InpFirmMaxPct=95;InpFirmDailyPct=50;InpDayStopPct=40;InpTrailing=false;InpPhase=PHASE_FUNDED;InpDayProfitCapPct=100;
  size_t ed[3]={2000,at(2024),B.size()};const char*n[2]={"2021-23","2024-26"};
  for(int k=0;k<2;k++){Rs.clear();run(ed[k],ed[k+1],1e7,false);double s=0,q=0;int w=0;for(double r:Rs){s+=r;q+=r*r;w+=r>0;}int N=Rs.size();double m=s/N,sd=sqrt(q/N-m*m);printf("%s n=%d win=%.1f%% avgR=%+.3f +-%.3f (95%%)  ",n[k],N,100.*w/N,m,1.96*sd/sqrt(N));}puts("");}
 else{InpInitialBalance=5000;int st[3]={0,0,0};int hs[2][3]={};double wd=0,mr=1;vector<double> days;for(size_t s=2000;s+288*365<B.size();s+=288*7){Res r=run(s,min(B.size(),s+288*365),5000,true);st[r.st]++;{int y=B[s].t>=B[at(2024)].t;hs[y][r.st]++;}wd=max(wd,r.worstDay);mr=min(mr,r.minRoom);if(r.st==1)days.push_back((B[r.end].t-B[s].t)/86400.);}
  sort(days.begin(),days.end());int N=st[0]+st[1]+st[2];printf("risk %.2f: starts=%d pass=%.0f%% breach=%.0f%% open@1y=%.0f%% medianDays=%.0f worstDay=%.2f%% minRoom=%.2f%%\n",InpRiskPct,N,100.*st[1]/N,100.*st[2]/N,100.*st[0]/N,days.size()?days[days.size()/2]:0,wd*100,mr*100);
  for(int y=0;y<2;y++)printf("   start %s: pass %d of %d\n",y?"2024-25":"2021-23",hs[y][1],hs[y][0]+hs[y][1]+hs[y][2]);if(0)for(auto&x:why)cout<<"   "<<x.second<<" "<<x.first<<"\n";}
}
