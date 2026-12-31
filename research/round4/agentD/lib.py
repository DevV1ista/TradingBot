import numpy as np, pandas as pd
from numba import njit
X='/home/claude/lab/agentD/'
Z=np.load(X+'panel.npz'); date=Z['date']; C=Z['C']; O=Z['O']; H=Z['H']; L=Z['L']; mi=Z['mi']; mo=Z['mo']; src=Z['src']; vix=Z['vix']
fo=Z['fo']; fh=Z['fh']; fl=Z['fl']; ff=Z['ff']; n=len(C)
dt=pd.to_datetime(date); yr=dt.year.values; dow=dt.dayofweek.values; mon=dt.month.values
ord_=dt.values.astype('datetime64[D]').astype(np.int64)
nights=np.r_[np.diff(ord_),1].astype(np.float64)      # calendar nights until next trading day
lastwk=nights>=3                                           # last trading day before a weekend
COST=0.00008; SLIP=0.00003; FIN=0.0002
ret=np.r_[np.nan,C[1:]/C[:-1]-1]
def roll(x,k,f):
    return pd.Series(x).rolling(k).agg(f).values
sig20=pd.Series(ret).rolling(20).std().values
def sma(k): return pd.Series(C).rolling(k).mean().values
def rsi(k):
    d=np.diff(C,prepend=C[0]); u=pd.Series(np.maximum(d,0)).ewm(alpha=1/k,adjust=False).mean(); dn=pd.Series(np.maximum(-d,0)).ewm(alpha=1/k,adjust=False).mean()
    return (100*u/(u+dn)).values
ibs=np.where(H>L,(C-L)/(H-L),np.nan)
@njit(cache=True)
def core(C,O,H,L,src,mi,mo,fo,fh,fl,nights,lastwk,sig,sd,nowk,mode,maxhold,ds,nolock,COST,SLIP,FIN):
    # mode 0: hold decision->decision while sig; mode 1: exit at next cash open (overnight only)
    n=len(C); day=np.zeros(n); inpos=np.zeros(n); tr=np.zeros((n,5)); nt=0
    pos=0; e=0.; stop=0.; sdr=1.; locked=False; acc=0.; ei=0; held=0
    for i in range(n-1):
        want=sig[i]
        if want==0: locked=False
        if nowk and lastwk[i]: want=0
        if maxhold>0 and pos!=0 and held>=maxhold: want=0; locked=True
        if pos!=0 and want!=pos:
            c=(SLIP+COST)/sdr; day[i]-=c; acc-=c
            tr[nt,0]=ei; tr[nt,1]=i; tr[nt,2]=acc; tr[nt,3]=pos; tr[nt,4]=0; nt+=1; pos=0
        if pos==0 and want!=0 and not locked and sd[i]>0 and not (nowk and lastwk[i]):
            pos=want; e=C[i]; sdr=sd[i]; stop=e*(1-pos*sdr); acc=-SLIP/sdr; day[i]-=SLIP/sdr; ei=i; held=0
        if pos==0: continue
        if ds: stop=C[i]*(1-pos*sdr)
        held+=1; inpos[i]=1
        fin=FIN*nights[i] if pos>0 else 0.
        hit=False; fill=0.; xo=False
        if src[i]==2 and src[i+1]==2:
            end=mi[i+1] if mode==0 else mo[i+1]
            for m in range(mi[i],end):
                op=fo[m]
                if np.isnan(op): continue
                if pos>0:
                    if op<=stop: hit=True; fill=op; break
                    if fl[m]<=stop: hit=True; fill=stop; break
                else:
                    if op>=stop: hit=True; fill=op; break
                    if fh[m]>=stop: hit=True; fill=stop; break
            if not hit and mode==1:
                fill=fo[end] if not np.isnan(fo[end]) else C[i+1]; xo=True
        elif src[i+1]==1 and src[i]==1:
            if pos>0:
                if O[i+1]<=stop: hit=True; fill=O[i+1]
                elif mode==0 and L[i+1]<=stop: hit=True; fill=stop
            else:
                if O[i+1]>=stop: hit=True; fill=O[i+1]
                elif mode==0 and H[i+1]>=stop: hit=True; fill=stop
            if not hit and mode==1: fill=O[i+1]; xo=True
        else:
            if (pos>0 and C[i+1]<=stop) or (pos<0 and C[i+1]>=stop): hit=True; fill=C[i+1]
            if not hit and mode==1: fill=C[i+1]; xo=True   # not meaningful w/o opens
        if hit or xo:
            p=((fill-C[i])*pos/e-fin-SLIP-COST)/sdr; day[i+1]+=p; acc+=p
            tr[nt,0]=ei; tr[nt,1]=i+1; tr[nt,2]=acc; tr[nt,3]=pos; tr[nt,4]=1 if hit else 2; nt+=1; pos=0
            if hit and not nolock: locked=True
        else:
            p=((C[i+1]-C[i])*pos/e-fin)/sdr; day[i+1]+=p; acc+=p
    return day,inpos,tr[:nt]
def run(sig,k=3.0,nowk=False,mode=0,maxhold=0,sd=None,floor=0.004,ds=False,nolock=False):
    if sd is None: sd=np.maximum(k*sig20,floor)
    sd=np.where(np.isfinite(sd),sd,0.)
    s=np.nan_to_num(np.asarray(sig,float)).astype(np.int64)
    return core(C,O,H,L,src,mi,mo,fo,fh,fl,nights,lastwk,s,sd,nowk,mode,maxhold,ds,nolock,COST,SLIP,FIN)
def pm(a,b): return (yr>=a)&(yr<=b)
def stats(res,a,b):
    day,inpos,tr=res; k=pm(a,b); ty=yr[tr[:,1].astype(int)]; r=tr[(ty>=a)&(ty<=b),2]; t=tr[(ty>=a)&(ty<=b)]
    d=day[k]; ny=k.sum()/252
    if len(r)<3: return dict(n=len(r))
    eq=np.cumsum(d); dd=(eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min() if len(eq) else 0
    w=r[r>0].sum(); l=-r[r<0].sum()
    return dict(n=len(r),wr=100*(r>0).mean(),avgR=r.mean(),pf=w/l if l>0 else np.inf,t=r.mean()/r.std(ddof=1)*len(r)**.5,Ryr=d.sum()/ny,ddR=dd,worstR=d.min(),tim=100*inpos[k].mean(),hold=(t[:,1]-t[:,0]).mean(),stopped=100*(t[:,4]==1).mean())
def safe(day,k=None):
    d=day if k is None else day[k]; eq=np.cumsum(d); dd=(eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min()
    f=min(3/abs(d.min()),8/abs(dd)) if d.min()<0 else np.nan; return f
def line(name,res,periods):
    out=name.ljust(34)
    for a,b in periods:
        s=stats(res,a,b)
        out+=' | n%4d wr%3.0f aR%+.3f pf%4.2f t%+5.2f R/y%+6.1f dd%6.1f tim%3.0f'%(s['n'],s['wr'],s['avgR'],s['pf'],s['t'],s['Ryr'],s['ddR'],s['tim']) if s['n']>=3 else ' | n%4d'%s['n']+' '*58
    return out
