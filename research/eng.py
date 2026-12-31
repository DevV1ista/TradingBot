import numpy as np, warnings
from numba import njit
warnings.filterwarnings('ignore')
O=''
def T(h,m=0): return (h*60+m+360)%1440
class Mkt:
    def __init__(s,name):
        z=np.load(O+name+'.npz'); s.name=name
        for k in 'ohlc': setattr(s,k,z[k].copy())
        s.days=z['days']
        flat=(s.h==s.l)
        real=(~np.isnan(s.c)&~flat).sum(1); 
        a,b=(T(9,30),T(16)) if name=='nas' else (0,T(17))
        good=(real>700)&(np.isfinite(s.c[:,T(9,30):T(12)]).mean(1)>.95)&((~flat[:,T(9,30):T(12)]).mean(1)>.6)
        s.sp=z['s'].copy() if name=='gold' else None
        for k in ('o','h','l','c','days')+(('sp',) if name=='gold' else ()): setattr(s,k,getattr(s,k)[good])
        n=len(s.days); s.n=n
        s.dh=np.nanmax(s.h[:,a:b],1); s.dl=np.nanmin(s.l[:,a:b],1)
        ff=s.c.copy()
        for m in range(1,1440):
            k=np.isnan(ff[:,m]); ff[k,m]=ff[k,m-1]
        s.ff=ff; s.dc=ff[:,b-1]; s.do=np.array([x[a:b][np.isfinite(x[a:b])][0] for x in s.o])
        pc=np.r_[np.nan,s.dc[:-1]]; tr=np.fmax(s.dh-s.dl,np.fmax(abs(s.dh-pc),abs(s.dl-pc)))
        s.atr=np.full(n,np.nan)
        for i in range(15,n): s.atr[i]=tr[i-14:i].mean()
        s.pc=pc; s.ph=np.r_[np.nan,s.dh[:-1]]; s.pl=np.r_[np.nan,s.dl[:-1]]
        cs=np.r_[0,np.cumsum(s.dc)]
        s.ma={k:np.array([np.nan if i<k else (cs[i]-cs[i-k])/k for i in range(n)]) for k in (5,20,50)}
        s.trend={k:np.sign(pc-s.ma[k]) for k in s.ma}
        s.y=np.array([int(x[:4]) for x in s.days]); s.dow=np.array([np.datetime64(x).astype('datetime64[D]').astype(int) for x in s.days]); s.dow=(s.dow+3)%7
        if name=='gold':
            m=np.nanmedian(s.sp[:,T(3):T(14)],1); 
            for i in range(n):
                if np.isnan(m[i]): m[i]=0.75
            s.cost=np.maximum(m,.25)+.07; s.slip=np.maximum(.05,.00003*s.dc)
        else:
            s.cost=np.maximum(1.0,.00008*s.dc); s.slip=.00003*s.dc
        # cost = round trip spread+commission, slip per market/stop fill
@njit(cache=True)
def sim(o,h,l,c,em,sd,px,sl,tp,end,cost,slip,be,out,xm):
    """R result per day. sl,tp absolute distance. be: move stop to entry after be*sl favourable (0=off)."""
    for i in range(len(em)):
        out[i]=np.nan; xm[i]=-1
        m0=em[i]
        if m0<0 or sd[i]==0 or not np.isfinite(sl[i]) or sl[i]<=0: continue
        s=sd[i]; e=px[i]; st=e-s*sl[i]; t=e+s*tp[i]; last=e; done=False; ma=False
        for m in range(m0,end):
            if np.isnan(c[i,m]): continue
            H,L,Op=h[i,m],l[i,m],o[i,m]
            if m>m0 and ((s>0 and Op<=st) or (s<0 and Op>=st)): r=(Op-e)*s-slip[i]; done=True
            elif (s>0 and L<=st) or (s<0 and H>=st): r=(st-e)*s-slip[i]; done=True
            elif ((s>0 and H>=t) or (s<0 and L<=t)) and m>m0: r=tp[i]; done=True
            elif m==m0 and ((s>0 and c[i,m]>=t) or (s<0 and c[i,m]<=t)): r=tp[i]; done=True
            if done: out[i]=(r-cost[i])/sl[i]; xm[i]=m; break
            last=c[i,m]
            if be>0 and not ma and (last-e)*s>=be*sl[i]: st=e; ma=True
        if not done: out[i]=((last-e)*s-slip[i]-cost[i])/sl[i]; xm[i]=end
@njit(cache=True)
def stopfill(o,h,l,lu,ld,a,b,em,sd,px,slip):
    """OCO stop orders at lu/ld active minutes a..b"""
    for i in range(len(lu)):
        em[i]=-1; sd[i]=0; px[i]=np.nan
        if not(np.isfinite(lu[i]) and np.isfinite(ld[i])): continue
        for m in range(a,b):
            if np.isnan(o[i,m]): continue
            u=h[i,m]>=lu[i]; d=l[i,m]<=ld[i]
            if u and d: u=abs(o[i,m]-lu[i])<=abs(o[i,m]-ld[i]); d=not u
            if u: em[i]=m; sd[i]=1; px[i]=max(lu[i],o[i,m])+slip[i]; break
            if d: em[i]=m; sd[i]=-1; px[i]=min(ld[i],o[i,m])-slip[i]; break
def market(M,dec,side,delay=1):
    """dec: first minute after decision bar closed, per day; entry = open of dec+delay"""
    em=np.where(dec>=0,dec+delay,-1).astype(np.int64); px=np.full(M.n,np.nan); sd=np.asarray(side,float).copy()
    k=(em>=0)&(em<1380); px[k]=M.o[np.where(k)[0],em[k]]; bad=~np.isfinite(px)|(sd==0)|~np.isfinite(sd); em[bad]=-1; sd[bad]=0
    px=px+sd*M.slip; return em,sd,px
def run(M,sig,sl,tp,end,be=0.):
    em,sd,px=sig; out=np.empty(M.n); xm=np.empty(M.n,np.int64)
    sim(M.o,M.h,M.l,M.c,em,sd,px,np.broadcast_to(sl,(M.n,)).astype(float).copy(),np.broadcast_to(tp,(M.n,)).astype(float).copy(),end,M.cost,M.slip,be,out,xm); return out,xm
def st(r):
    r=r[np.isfinite(r)]
    if len(r)<5: return dict(n=len(r),wr=np.nan,avg=np.nan,pf=np.nan,t=np.nan)
    return dict(n=len(r),wr=100*(r>0).mean(),avg=r.mean(),pf=r[r>0].sum()/max(1e-9,-r[r<=0].sum()),t=r.mean()/r.std()*len(r)**.5)
def per(M,r,ps=((2016,2022),(2023,2024),(2025,2026))):
    return [st(r[(M.y>=a)&(M.y<=b)]) for a,b in ps]
def show(M,r,lab=''):
    print(f'{lab:<52}',' | '.join(f"n{p['n']:4d} wr{p['wr']:3.0f}% avg{p['avg']:+.3f} pf{p['pf']:.2f} t{p['t']:+.1f}" for p in per(M,r)))
class Cur(Mkt):
    """costs scaled to today's cost/volatility ratio (conservative side)"""
    def __init__(s,name):
        super().__init__(name); k=s.y>=2026
        print(name,'2026 cost/ATR median %.4f slip/ATR %.4f'%(np.nanmedian(s.cost[k]/s.atr[k]),np.nanmedian(s.slip[k]/s.atr[k])))
        s.cost=np.nanmedian(s.cost[k]/s.atr[k])*1.1*s.atr; s.slip=np.nanmedian(s.slip[k]/s.atr[k])*1.1*s.atr
