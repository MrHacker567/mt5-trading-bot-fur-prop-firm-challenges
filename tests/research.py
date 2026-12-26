import sys,datetime as dt,itertools,math
import numpy as np
from zoneinfo import ZoneInfo
from multiprocessing import Pool
NY=ZoneInfo("America/New_York");H=sys.argv[1]
def load(p):
    a=np.loadtxt(p); t=a[:,0].astype(np.int64); days={}
    d=dt.date(2021,1,2)
    while d<=dt.date(2026,11,29):
        m=int(dt.datetime(d.year,d.month,d.day,tzinfo=NY).timestamp())
        i=np.searchsorted(t,m-6*3600);j=np.searchsorted(t,m+16*3600)
        if j-i>200: days[d]=(((t[i:j]-m)//60).astype(int),a[i:j,1:5])
        d+=dt.timedelta(1)
    return days
def sim(days,sma,wk,fam,rs,re,last,rr,filt,cost,side):
    out=[]
    for d,(m,b) in days.items():
        if (d.weekday()>=5)!=wk: continue
        q=b[(m>=rs)&(m<re)]
        if len(q)<4: continue
        hi,lo=q[:,1].max(),q[:,2].min();w=hi-lo;px=q[-1,3]
        if w<=0: continue
        s=sma.get(d); 
        if filt and s is None: continue
        k=np.where((m>=re)&(m<last))[0]; e=None
        for i in k:
            c=b[i,3]
            if fam=="brk": dr=1 if c>hi else -1 if c<lo else 0
            else: # fade: schliesst ausserhalb, danach wieder innen
                p=b[i-1,3];dr=-1 if p>hi and c<hi else 1 if p<lo and c>lo else 0
            if dr==0: continue
            if filt and (dr>0)!=(c>s): continue
            if side and dr!=side: continue
            e=(i,c,dr);break
        if not e: continue
        i,c,dr=e
        if fam=="brk": sl=(hi+lo)/2
        else: sl=(b[max(0,i-6):i+1,1].max() if dr<0 else b[max(0,i-6):i+1,2].min())
        r=abs(c-sl)
        if r<c*0.0008: r=c*0.0008
        sl=c-dr*r;tp=c+dr*r*rr if rr else None
        f=b[i+1:]
        if len(f)==0: continue
        hs=np.where(f[:,2]<=sl if dr>0 else f[:,1]>=sl)[0]
        ht=np.where(f[:,1]>=tp if dr>0 else f[:,2]<=tp)[0] if tp else []
        a=hs[0] if len(hs) else 10**9;z=ht[0] if len(ht) else 10**9
        if a<=z and a<10**9: x=min(sl,f[a,0]) if dr>0 else max(sl,f[a,0])
        elif z<10**9: x=tp
        else: x=f[-1,3]
        out.append((d.year,(dr*(x-c)-c*cost)/r))
    return out
def st(o,y0,y1):
    v=np.array([r for y,r in o if y0<=y<=y1])
    return (len(v),v.mean(),1.96*v.std()/math.sqrt(len(v))) if len(v)>30 else (len(v),float('nan'),0)
def job(a):
    n,args=a;D,S=G[n];return n,args,sim(D,S,n=="BTCWE",*args)
G={}
for n,p in(("GOLD","paxg"),("BTCWE","btc")):
    D=load(f"{H}/{p}/m5.csv");ks=[k for k in D if n!="GOLD" or k.weekday()<5];c=[D[k][1][-1,3] for k in ks]
    G[n]=(D,{ks[i]:np.mean(c[i-20:i]) for i in range(20,len(ks))})
wins=[(-360,120,660),(-360,180,660),(180,210,660),(180,240,660),(480,510,720),(570,585,780),(570,600,780),(570,630,840)]
jobs=[(n,(f,*w,rr,fl,0.00012 if n=="GOLD" else 0.0007,0)) for n in G for f in("brk","fade") for w in wins for rr in(0,2) for fl in(False,True)]
with Pool() as P: R=P.map(job,jobs,chunksize=4)
for n in G:
    q=[(st(o,2021,2023),st(o,2024,2026),a) for m,a,o in R if m==n];q=[x for x in q if x[0][0]>30]
    q.sort(key=lambda x:-x[0][1]/max(x[0][2],1e-9))
    print(n,"Varianten",len(q),"| Test-Mittel aller:",round(np.nanmean([x[1][1] for x in q]),3),"| positiv in beiden:",sum(x[0][1]>0 and x[1][1]>0 for x in q))
    for tr,te,a in q[:8]: print("  train n=%d %+.3f+-%.3f | test n=%d %+.3f+-%.3f"%(*tr,*te),a)
