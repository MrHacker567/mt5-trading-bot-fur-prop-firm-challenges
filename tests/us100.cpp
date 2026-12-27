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
struct Bar{long t;double o,h,l,c;};struct Book{vector<Bar> B;vector<double> DH,DL;vector<int> di;}K[2];int kb=0;
#define B K[kb].B
#define DH K[kb].DH
#define DL K[kb].DL
#define dayIdx K[kb].di

size_t cur;long nowT;double px,bal,SPR=0.0003;bool verbose=false;
struct Pos{bool on=false;bool buy;double lots,e,sl,tp;long t;double risk;}P;struct Deal{long t;int entry;double p;};vector<Deal> D;vector<double> Rs;vector<long> RT;map<string,double> GV;map<string,int> why;
double half(){return px*SPR/2;}double bid(){return px-half();}double ask(){return px+half();}
double pnl(){return !P.on?0:(P.buy?bid()-P.e:P.e-ask())*P.lots*CS;}double eq(){return bal+pnl();}
void closeAt(double p){double g=(P.buy?p-P.e:P.e-p)*P.lots*CS-0;bal+=g;D.push_back({nowT,1,g});Rs.push_back(g/P.risk);RT.push_back(nowT);P.on=false;}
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
// Hoehere Zeitebenen aus M5, nach Serverzeit. Die laufende Kerze zaehlt als Index 0.
vector<Bar> TFB[5];vector<int> TFI[5];void buildTF(){long sec[5]={86400,14400,3600,900,1800};for(int q=0;q<5;q++){TFB[q].clear();TFI[q].clear();for(auto&b:B){long g=b.t/sec[q]*sec[q];if(TFB[q].empty()||TFB[q].back().t!=g)TFB[q].push_back({g,b.o,b.h,b.l,b.c});else{auto&x=TFB[q].back();x.h=max(x.h,b.h);x.l=min(x.l,b.l);x.c=b.c;}TFI[q].push_back(TFB[q].size()-1);}}}
int CopyRates(string,int tf,int s,int n,Arr<MqlRates>&r){r.v.clear();bool m=tf==PERIOD_M5;auto&V=m?B:TFB[tf-1];long at=m?(long)cur:TFI[tf-1][cur];if(!m&&s<1)abort();for(int i=0;i<n&&at-s-i>=0;i++){auto&b=V[at-s-i];r.v.push_back({b.t,b.o,b.h,b.l,b.c});}return r.v.size();}
double iHigh(string,int,int s){int d=dayIdx[cur]-s;return d<0?0:DH[d];}double iLow(string,int,int s){int d=dayIdx[cur]-s;return d<0?0:DL[d];}long iTime(string,int tf,int){return tf==PERIOD_M5?B[cur].t:TFB[tf-1][TFI[tf-1][cur]].t;}void EventSetTimer(int){}void EventKillTimer(){}
struct CTrade{bool PositionModify(ulong,double sl,double){P.sl=sl;return true;}void SetExpertMagicNumber(long){}void SetTypeFillingBySymbol(string){}void SetDeviationInPoints(int){}bool PositionClose(ulong){closeAt(P.buy?bid():ask());return true;}string ResultRetcodeDescription(){return "";}uint ResultRetcode(){return TRADE_RETCODE_DONE;}
bool op(bool b,double l,double sl,double tp){double e=b?ask():bid();P={true,b,l,e,sl,tp,nowT,fabs(e-sl)*l*CS};D.push_back({nowT,0,0});return true;}bool Buy(double l,string,double,double s,double t,string){return op(true,l,s,t);}bool Sell(double l,string,double,double s,double t,string){return op(false,l,s,t);}};
#include "ea.inc"
long srv(long u){return u+7200+(IsUsDst(u)?3600:0);}
struct Out{int st;int pay;double paid;int days;double worst;};
int main(int c,char**v){kb=0;_Symbol="US100";CS=1;double pts=atof(v[2]);{ifstream f(v[1]);Bar b;while(f>>b.t>>b.o>>b.h>>b.l>>b.c){b.t=srv(b.t);B.push_back(b);dayIdx.push_back(0);}}DH={0};DL={0};bool gold=string(v[1]).find("xau")!=string::npos;if(gold){_Symbol="XAUUSD";CS=100;}buildTF();
 auto idx=[&](long t){return (size_t)(lower_bound(B.begin(),B.end(),t,[](const Bar&a,long x){return a.t<x;})-B.begin());};
 auto year=[&](int y){struct tm g{};g.tm_year=y-1900;g.tm_mday=1;return (long)timegm(&g);};
 string mode=v[3];if(c>4)InpRiskPct=atof(v[4]);if(c>5)InpRiskFundedPct=atof(v[5]);
 // nur Kerzen der US-Sitzung (Server 16:30-23:10) werden gespielt, die Historie bleibt vollstaendig
 bool HZ=getenv("HORIZON");if(HZ)InpTargetPct=9;double BD=getenv("BESTERTAG")?atof(getenv("BESTERTAG")):HZ?9:.2;double room=0;auto play=[&](size_t s,size_t e,double init,bool firm)->Out{InpInitialBalance=init;InpPhase=PHASE_CHALLENGE;InpRoomLeft=room;bal=room>0?init*.94+room:init;P.on=false;D.clear();GV.clear();g_noiseDay=0;g_closeWanted=false;g_peak=0;g_dayKey=0;g_dayAnchor=0;cur=s;nowT=B[s].t;px=B[s].o;SPR=pts/px;if(OnInit()!=0)exit(1);
  double pk=init,anc=bal;long day=-1,t0=B[s].t,lastPay=0;map<long,double> dg;double lastBal=bal;Out R{0,0,0,-1,0};
  for(cur=s;cur<e;cur++){auto&b=B[cur];long sm=b.t%86400/60;if(!gold&&(sm<985||sm>1395))continue;SPR=pts/b.o;nowT=b.t;px=b.o;long ut=(b.t-ServerOffsetSec())/86400;
   if(ut!=day){if(firm&&InpPhase==PHASE_FUNDED&&day>=0){double g=0,bd=0;for(auto&x:dg){g+=x.second;bd=max(bd,x.second);}
      int qd=0;for(auto&x:dg)qd+=x.second>=.005*init;if(g>=(HZ?.03:.01)*init&&bd<=BD*g&&(!HZ||(qd>=3&&ut-lastPay>=14))){double z=bal-max(init,min(pk-.06*init,init)+.03*init);if(z>=.01*init){lastPay=ut;R.pay++;R.paid+=z*.8;bal-=z;lastBal=bal;dg.clear();}}}
     day=ut;anc=max(bal,eq());}
   // Swap beim Tageswechsel um 17:00 New York (Server 00:00): Gold long 6 %, short 1 % pro Jahr
   if(gold&&P.on&&cur>s&&b.t/86400!=B[cur-1].t/86400)bal-=P.lots*CS*px*(P.buy?.06:.01)*(b.t/86400-B[cur-1].t/86400)/365.;
   if(P.on&&(P.buy?bid()<=P.sl:ask()>=P.sl))closeAt(P.buy?bid():ask());
   OnTick();
   for(int w=0;w<2&&P.on;w++){nowT=b.t+100+w*90;px=(P.buy==(w==0))?b.l:b.h;if(w==0&&(P.buy?bid()<=P.sl:ask()>=P.sl)){closeAt(P.sl);break;}
     double q=eq();R.worst=max(R.worst,(anc-q)/init);if(firm&&(q<=max(anc*.97,anc-.03*init)||q<=min(pk-.06*init,init))){R.st=InpPhase==PHASE_FUNDED?3:1;return R;}
     if(w==1)pk=max(pk,q);OnTick();if(w==1&&P.on&&P.tp>0&&(P.buy?bid()>=P.tp:ask()<=P.tp))closeAt(P.tp);}
   if(P.on){nowT=b.t+290;px=b.c;OnTick();if(P.on&&(P.buy?bid()<=P.sl:ask()>=P.sl))closeAt(P.buy?bid():ask());}pk=max(pk,eq());dg[ut]+=bal-lastBal;lastBal=bal;
   if(firm&&InpPhase==PHASE_CHALLENGE&&!P.on&&bal>=init*(HZ?1.09:1.05)){R.days=(b.t-t0)/86400;InpPhase=PHASE_FUNDED;InpRoomLeft=0;bal=pk=anc=lastBal=init;dg.clear();D.clear();GV.clear();g_peak=0;g_dayKey=0;g_dayAnchor=0;OnInit();g_lastBar=b.t;}
  }if(InpPhase==PHASE_FUNDED)R.st=2;return R;};
 if(getenv("STRATEGIE"))InpStrategy=(ENUM_STRATEGY)atoi(getenv("STRATEGIE"));
 if(mode=="edge"){InpFirmMaxPct=95;InpFirmDailyPct=50;InpDayStopPct=40;InpTrailing=false;InpTargetPct=1e6;for(int y=2011;y<2027;y+=1){if(B[7001].t>year(y+1))continue;Rs.clear();size_t s=max(idx(year(y)),(size_t)7001);play(s,idx(year(y+1)),1e8,false);double m=0;int w=0;for(double r:Rs){m+=r;w+=r>0;}printf("%d n=%zu Treffer %.0f%% %+.3fR\n",y,Rs.size(),100.*w/Rs.size(),m/Rs.size());}return 0;}
 struct{const char*n;int a,b;}pr[]={{"2011-15",2011,2016},{"2016-19",2016,2020},{"2020-23",2020,2024},{"2024-26",2024,2027}};
 if(getenv("ANTEIL"))InpRoomShare=atof(getenv("ANTEIL"));if(getenv("PUFFER"))InpTotalBufferPct=atof(getenv("PUFFER"));if(getenv("DECKEL"))InpDayProfitCapPct=atof(getenv("DECKEL"));if(getenv("STOP"))InpTrendStop=atof(getenv("STOP"));if(getenv("RF"))InpRiskFundedPct=atof(getenv("RF"));double init0=getenv("KONTO")?atof(getenv("KONTO")):5000;int yrs=getenv("JAHRE")?atoi(getenv("JAHRE")):1;
 if(mode=="rescue"){room=atof(v[4]);InpRiskPct=.95;}
 for(auto&q:pr){if(B[7001].t>year(q.b)-370*86400)continue;size_t s=max(idx(year(q.a)),(size_t)7001);long e=min(year(q.b),B.back().t);int N=0,pa=0,br=0,py=0,p3=0;double sum=0,w=0;vector<int> dd;
  for(long t=B[s].t;t+yrs*365*86400<e;t+=14*86400){Out o=play(idx(t),idx(t+yrs*365*86400),init0,true);p3+=o.pay>2;N++;pa+=o.days>=0;br+=o.st==1||o.st==3;py+=o.pay>0;sum+=o.paid;w=max(w,o.worst);if(o.days>=0)dd.push_back(o.days);}sort(dd.begin(),dd.end());
  printf("%s Starts %d bestanden %.0f%% gerissen %.0f%% mind. 1 Payout %.0f%% mind. 3 %.0f%% Mittel %.0f$ Tage bis bestanden %d schlechtester Tag %.2f%%\n",q.n,N,100.*pa/N,100.*br/N,100.*py/N,100.*p3/N,sum/N,dd.size()?dd[dd.size()/2]:0,w*100);if(getenv("WARUM"))for(auto&x:why)if(x.second>20)cout<<"    "<<x.second<<" "<<x.first<<"\n";why.clear();}
}
