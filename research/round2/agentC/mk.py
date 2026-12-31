"""Market container for agentC (own copy of eng.Mkt logic with per-market session, cost and gap handling). Does not modify lab files."""
import sys; sys.path.insert(0,'/home/claude/lab')
import numpy as np, warnings; warnings.filterwarnings('ignore')
from eng import T, market, run, st, sim
A_='/home/claude/lab/agentC/'
SPEC={ # path, session start/end (matrix-local clock), cost floor in points (round trip), cost fraction of price
 'nas':('/home/claude/lab/nas.npz',(9,30),(16,0),1.0,.00008),
 'nsxh':(A_+'nsxh.npz',(9,30),(16,0),1.0,.00008),
 'spx':(A_+'spx.npz',(9,30),(16,0),0.5,.00008),
 'dax':(A_+'dax.npz',(9,0),(17,30),1.5,.00008),
 'gold':('/home/claude/lab/gold.npz',(9,30),(16,0),0.25,.00012)}
class MktX:
    def __init__(s,name,lo='2015-01-01',hi='2099-01-01',fill=5,daymask=None,verbose=True):
        path,(h1,m1),(h2,m2),floor,frac=SPEC[name]; z=np.load(path); s.name=name
        d=z['days']; k=(d>=lo)&(d<=hi)
        if daymask is not None: k&=daymask(z)
        o,h,l,c=[z[x][k].copy() for x in 'ohlc']; s.days=d[k]
        a,b=T(h1,m1),T(h2,m2); s.a,s.b=a,b
        raw=np.isfinite(c); flat0=(h==l)
        if fill>0:   # a missing minute inside a trading stretch = no tick: flat bar at the last close (gaps up to `fill` minutes)
            last=np.full(len(c),np.nan); gap=np.zeros(len(c),int)
            for m in range(1440):
                r=raw[:,m]; gap=np.where(r,0,gap+1); ok=(~r)&(gap<=fill)&np.isfinite(last)
                for x in (o,h,l,c): x[ok,m]=last[ok]
                last=np.where(r,c[:,m],last)
            # do not create bars after the last real bar of a stretch longer than fill: handled by gap<=fill
        flat=(h==l)|~raw
        cov1=np.isfinite(c[:,a:a+150]).mean(1); cov=np.isfinite(c[:,a:b]).mean(1); real=(raw&~flat0)[:,a:b].mean(1)
        good=(cov1>.95)&(cov>.90)&(real>.5)
        s.dropped=(~good).sum()
        for x,v in zip('ohlc',(o,h,l,c)): setattr(s,x,v[good])
        s.days=s.days[good]; n=len(s.days); s.n=n
        s.dh=np.nanmax(s.h[:,a:b],1); s.dl=np.nanmin(s.l[:,a:b],1)
        ff=s.c.copy()
        for m in range(1,1440):
            kk=np.isnan(ff[:,m]); ff[kk,m]=ff[kk,m-1]
        s.ff=ff; s.dc=ff[:,b-1]; s.do=np.array([x[a:b][np.isfinite(x[a:b])][0] for x in s.o])
        pc=np.r_[np.nan,s.dc[:-1]]; tr=np.fmax(s.dh-s.dl,np.fmax(abs(s.dh-pc),abs(s.dl-pc)))
        s.atr=np.full(n,np.nan)
        for i in range(15,n): s.atr[i]=tr[i-14:i].mean()
        s.pc=pc; cs=np.r_[0,np.cumsum(s.dc)]
        s.ma={q:np.array([np.nan if i<q else (cs[i]-cs[i-q])/q for i in range(n)]) for q in (5,20,50)}
        s.trend={q:np.sign(pc-s.ma[q]) for q in s.ma}
        s.y=np.array([int(x[:4]) for x in s.days])
        s.cost=np.maximum(floor,frac*s.dc); s.slip=.00003*s.dc; s.cost_hist=s.cost.copy(); s.slip_hist=s.slip.copy()
        if verbose: print(f'[{name}] days kept {n} dropped {s.dropped}  {s.days[0]}..{s.days[-1]}')
    def cur(s,ratio=None,verbose=True):
        """cost as a constant share of ATR = 2026 median cost/ATR x 1.1 (same convention as eng.Cur)"""
        if ratio is None:
            k=s.y>=2026; ratio=(np.nanmedian(s.cost_hist[k]/s.atr[k]),np.nanmedian(s.slip_hist[k]/s.atr[k]))
        s.ratio=ratio
        if verbose: print(f'[{s.name}] cost/ATR {ratio[0]:.4f} slip/ATR {ratio[1]:.4f} (x1.1 applied)')
        s.cost=ratio[0]*1.1*s.atr; s.slip=ratio[1]*1.1*s.atr; return s
