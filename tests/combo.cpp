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
string _Symbol="BTCUSD";double CS=1;double COMM=0;const double _Point=0.01;const int _Digits=2;
struct Bar{long t;double o,h,l,c;};struct Book{vector<Bar> B;vector<double> DH,DL;vector<int> di;}K[2];int kb=1;
#define B K[kb].B
#define DH K[kb].DH
#define DL K[kb].DL
#define dayIdx K[kb].di

size_t cur;long nowT;double px,bal,SPR=0.0003;bool verbose=false;
struct Pos{bool on=false;bool buy;double lots,e,sl,tp;long t;double risk;}P;struct Deal{long t;int entry;double p;};vector<Deal> D;vector<double> Rs;vector<long> RT;map<string,double> GV;map<string,int> why;
double half(){return px*SPR/2;}double bid(){return px-half();}double ask(){return px+half();}
double pnl(){return !P.on?0:(P.buy?bid()-P.e:P.e-ask())*P.lots*CS;}double eq(){return bal+pnl();}
void closeAt(double p){double g=(P.buy?p-P.e:P.e-p)*P.lots*CS-(kb?P.lots*p*COMM:P.lots*5);bal+=g;D.push_back({nowT,1,g});Rs.push_back(g/P.risk);RT.push_back(nowT);P.on=false;}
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
int WebRequest(string m,string url,string hd,int,Arr<char>&d,Arr<char>&r,string&){{ofstream f("build/body.json");f.write(d.v.data(),d.v.size());}StringReplace(hd,"\r\n","\n");{ofstream f("build/headers.txt");f<<hd;}StringReplace(url,"https://test",g_url);FILE*p=popen(("curl -s --noproxy '*' -w '\n%{http_code}' -X "+m+" -H @build/headers.txt --data-binary @build/body.json "+url).c_str(),"r");string o;char b[999];while(fgets(b,999,p))o+=b;pclose(p);size_t k=o.rfind('\n');string t=o.substr(0,k);r.v.assign(t.begin(),t.end());return atoi(o.c_str()+k+1);}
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
bool OrderCalcProfit(ENUM_ORDER_TYPE t,string,double l,double a,double b,double&o){o=(t==ORDER_TYPE_BUY?b-a:a-b)*l*CS;return true;}bool OrderCalcMargin(ENUM_ORDER_TYPE,string,double l,double e,double&m){m=l*e*CS/(kb?30:50);return true;}
int CopyRates(string,int,int s,int n,Arr<MqlRates>&r){r.v.clear();for(int i=0;i<n&&(long)cur-s-i>=0;i++){auto&b=B[cur-s-i];r.v.push_back({b.t,b.o,b.h,b.l,b.c});}return r.v.size();}
double iHigh(string,int,int s){int d=dayIdx[cur]-s;return d<0?0:DH[d];}double iLow(string,int,int s){int d=dayIdx[cur]-s;return d<0?0:DL[d];}long iTime(string,int,int){return B[cur].t;}void EventSetTimer(int){}void EventKillTimer(){}
struct CTrade{bool PositionModify(ulong,double sl,double){P.sl=sl;return true;}void SetExpertMagicNumber(long){}void SetTypeFillingBySymbol(string){}void SetDeviationInPoints(int){}bool PositionClose(ulong){closeAt(P.buy?bid():ask());return true;}string ResultRetcodeDescription(){return "";}uint ResultRetcode(){return TRADE_RETCODE_DONE;}
bool op(bool b,double l,double sl,double tp){double e=b?ask():bid();P={true,b,l,e,sl,tp,nowT,fabs(e-sl)*l*CS};D.push_back({nowT,0,0});return true;}bool Buy(double l,string,double,double s,double t,string){return op(true,l,s,t);}bool Sell(double l,string,double,double s,double t,string){return op(false,l,s,t);}};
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

double sprB,sprG;void book(int k){kb=k;_Symbol=k?"BTCUSD.nx":"XAUUSD";CS=k?1:100;SPR=k?sprB:sprG;COMM=.0004;}
int main(int c,char**v){sprG=atof(v[4]);sprB=atof(v[5]);for(int k=0;k<2;k++){book(k);ifstream f(v[1+k]);Bar b;long pd=-1;while(f>>b.t>>b.o>>b.h>>b.l>>b.c){int off=0;long ny=b.t-(IsUsDst(b.t)?4:5)*3600;int wd=(ny/86400+4)%7;long mi=ny%86400/60;
  if(k==0&&(wd==6||(wd==5&&mi>=1020)||(wd==0&&mi<1080)||(wd>0&&wd<5&&mi>=1020&&mi<1080)))continue; // Gold-Handelszeiten
  b.t=srv(b.t);if(b.t/86400!=pd){pd=b.t/86400;DH.push_back(b.h);DL.push_back(b.l);}DH.back()=max(DH.back(),b.h);DL.back()=min(DL.back(),b.l);B.push_back(b);dayIdx.push_back(DH.size()-1);}}
 auto at=[&](long t){return (size_t)(lower_bound(B.begin(),B.end(),t,[](const Bar&a,long x){return a.t<x;})-B.begin());};
 long Y24=1704067200,Y21=1609459200+86400*14;string mode=v[3];InpRR=atof(v[6]);InpUseLondon=atoi(v[7]);InpDayStopPct=1;InpMaxTradesDay=InpMaxLossesDay=2;InpUseNewYork=atoi(v[8]);InpRiskPct=atof(v[9]);
 if(mode=="G"||mode=="B"){book(mode=="B");InpInitialBalance=1e7;InpFirmMaxPct=95;InpFirmDailyPct=50;InpDayStopPct=40;InpTrailing=false;InpPhase=PHASE_FUNDED;InpDayProfitCapPct=100;
  long ed[3]={max(Y21,B[0].t+86400*3),max(Y24,B[0].t+86400*3),B.back().t};printf("%s RR%.0f L%d N%d: ",v[3],InpRR,InpUseLondon,InpUseNewYork);
  for(int k=0;k<2;k++){if(ed[k]>=ed[k+1])continue;Rs.clear();run(at(ed[k]),at(ed[k+1]),1e7,false);double s=0,q=0;int w=0;for(double r:Rs){s+=r;q+=r*r;w+=r>0;}int N=Rs.size();if(!N)continue;double m=s/N,sd=sqrt(q/N-m*m);printf("| %s n=%d win=%.0f%% avgR=%+.3f +-%.3f ",k?"24-26":"21-23",N,100.*w/N,m,1.96*sd/sqrt(N));}puts("");return 0;}
 // Kombi: pro NY-Kalendertag wird das passende Buch gespielt (beide sind um 16 Uhr NY flat)
 int use=atoi(v[10]);InpInitialBalance=5000;int hs[2][3]={};double wdm=0,mrm=1;vector<double> days;map<string,int> bc;
 for(long d0=Y21;d0+365*86400<1796000000;d0+=7*86400){int st=0;double peak=5000;double b0=5000;GV.clear();D.clear();P.on=false;long d=d0;
  for(;d<d0+365*86400&&!st;d+=86400){int wd=(d/86400+4)%7;int k=(wd==0||wd==6);if(k&&!(use&2))continue;if(!k&&!(use&1))continue;book(k);
   // Servertag beginnt 7h vor NY-Tag; 00:00-16:10 NY = 07:00-23:10 Server
   size_t s=at(d+7*3600-300*1),e=at(d+23*3600+600);if(s<400||e<=s+10)continue;
   bal=b0;cur=s;nowT=B[s].t;px=B[s].o;if(OnInit()!=0)exit(1);double anc=b0;
   for(cur=s;cur<e&&!st;cur++){auto&b=B[cur];nowT=b.t;px=b.o;if(P.on&&(P.buy?bid()<=P.sl:ask()>=P.sl))closeAt(P.buy?bid():ask());OnTick();
    if(P.on){nowT=b.t+100;bool up=P.buy;px=up?b.l:b.h;if(up?bid()<=P.sl:ask()>=P.sl)closeAt(P.sl);double q=eq();wdm=max(wdm,(anc-q)/5000);double fl=min(peak-300,5000.);mrm=min(mrm,(q-fl)/5000);if(q<=max(anc*.97,anc-150)||q<=fl)st=2;
     if(P.on)OnTick();if(P.on){nowT=b.t+200;px=up?b.h:b.l;if(up?bid()>=P.tp:ask()<=P.tp)closeAt(P.tp);else peak=max(peak,eq());}if(P.on)OnTick();}
    peak=max(peak,eq());if(P.on){nowT=b.t+290;px=b.c;OnTick();}if(!st&&!P.on&&bal>=5250)st=1;}
   if(P.on&&!st){puts("POSITION UEBER NACHT");exit(1);}b0=bal;}
  hs[d0>=Y24][st]++;if(st==1)days.push_back((d-d0)/86400.);}
 sort(days.begin(),days.end());int n0=hs[0][0]+hs[0][1]+hs[0][2],n1=hs[1][0]+hs[1][1]+hs[1][2];
 printf("%s RR%.0f L%d N%d risk%.2f sprB%.4f: pass %.0f%% (21-23 %d/%d, 24-25 %d/%d) breach %d median %.0fd worstDay %.2f%% minRoom %.2f%%\n",use==3?"KOMBI":use==1?"GOLD ":"BTCWE",InpRR,InpUseLondon,InpUseNewYork,InpRiskPct,sprB,100.*(hs[0][1]+hs[1][1])/(n0+n1),hs[0][1],n0,hs[1][1],n1,hs[0][2]+hs[1][2],days.size()?days[days.size()/2]:0,wdm*100,mrm*100);
}
