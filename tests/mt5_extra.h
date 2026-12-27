// Nachgebauter MT5-Wirtschaftskalender. NEWS=1: jeden Tag 08:30, 10:00 und 14:00 New York ein wichtiger Termin (Obergrenze).
typedef int ENUM_TIMEFRAMES;enum{PERIOD_M15=4,PERIOD_M30=5};template<class T,size_t N>void ArrayInitialize(T(&a)[N],T v){for(auto&x:a)x=v;}
enum{CALENDAR_IMPORTANCE_HIGH=3};
struct MqlCalendarValue{long event_id;};struct MqlCalendarEvent{int importance;};
inline long g_newsAt=0;inline bool g_newsDaily=getenv("NEWS")!=nullptr;
bool CalendarValueHistory(Arr<MqlCalendarValue>&v,long a,long b,const char*,const char*){v.v.clear();if(g_newsAt>=a&&g_newsAt<=b)v.v.push_back({1});
 if(g_newsDaily)for(long m:{930,1020,1260}){long day=(a+b)/2/86400*86400,x=day+m*60;if(x>=a&&x<=b)v.v.push_back({1});}return true;} // Server = New York + 7 Stunden
enum{ACCOUNT_SERVER=1};inline string g_server="MetaQuotes-Demo";string AccountInfoString(int){return g_server;}
bool CalendarEventById(long,MqlCalendarEvent&e){e.importance=CALENDAR_IMPORTANCE_HIGH;return true;}
