import sys; sys.path.insert(0,'/home/claude/lab')
import numpy as np
from numba import njit
from fin import *
END=T(15,59); NAME='ENS r15+m10+m11'
def paths(M,sig,unit=None):
    """per trade arrays (ATR units unless unit given), fav/adv relative to entry px (incl. entry slip).
    columns k = minute m0+k ; O,H,L,C signed so that + = favourable. NaN bars -> nan"""
    em,sd,px=sig; idx=np.where((em>=0)&(sd!=0)&np.isfinite(M.atr)&(M.atr>0))[0]
    W=END-int(em[idx].min()); n=len(idx)
    O=np.full((n,W),np.nan);H=O.copy();L=O.copy();C=O.copy(); ln=np.zeros(n,np.int64)
    U=M.atr if unit is None else unit
    for j,i in enumerate(idx):
        m0=em[i]; k=END-m0; ln[j]=k; s=sd[i]; u=U[i]
        o=(M.o[i,m0:END]-px[i])*s/u; c=(M.c[i,m0:END]-px[i])*s/u
        hi=(M.h[i,m0:END]-px[i])*s/u; lo=(M.l[i,m0:END]-px[i])*s/u
        O[j,:k]=o; C[j,:k]=c; H[j,:k]=np.maximum(hi,lo); L[j,:k]=np.minimum(hi,lo)
    return dict(idx=idx,O=O,H=H,L=L,C=C,ln=ln,cost=M.cost[idx]/U[idx],slip=M.slip[idx]/U[idx],y=M.y[idx],em=em[idx],sd=sd[idx],atr=M.atr[idx])
@njit(cache=True)
def simp(O,H,L,C,ln,cost,slip,sl,tp,tmax,be,trail,out,xk,why):
    """sl,tp per-trade arrays in path units (tp=inf -> none). tmax minutes (bars) max hold.
    be: after CLOSE >= be*sl favourable move stop to entry (0 off).
    trail: after close, stop = max(stop, maxclose - trail*sl) (0 off). Same conventions as eng.sim.
    out in R (=pnl/sl). why: 0 time,1 SL(orig),2 TP,3 BE/trail stop"""
    for i in range(len(ln)):
        st=-sl[i]; t=tp[i]; last=0.; done=False; moved=False; mx=0.; r=0.
        e=min(ln[i],tmax); kk=e
        for k in range(e):
            if np.isnan(C[i,k]): continue
            if k>0 and O[i,k]<=st: r=O[i,k]-slip[i]; done=True
            elif L[i,k]<=st: r=st-slip[i]; done=True
            elif H[i,k]>=t and k>0: r=t; done=True; why[i]=2
            elif k==0 and C[i,k]>=t: r=t; done=True; why[i]=2
            if done:
                if why[i]!=2: why[i]=3 if moved else 1
                kk=k; break
            last=C[i,k]
            if be>0 and last>=be*sl[i] and st<0.: st=0.; moved=True
            if trail>0:
                if last>mx: mx=last
                ns=mx-trail*sl[i]
                if ns>st: st=ns; moved=True
        if not done: r=last-slip[i]; why[i]=0
        out[i]=(r-cost[i])/sl[i]; xk[i]=kk
def go(P,sl,tp,tmax=10000,be=0.,trail=0.):
    n=len(P['ln']); out=np.empty(n); xk=np.empty(n,np.int64); why=np.zeros(n,np.int64)
    simp(P['O'],P['H'],P['L'],P['C'],P['ln'],P['cost'],P['slip'],np.broadcast_to(sl,(n,)).astype(float).copy(),np.broadcast_to(tp,(n,)).astype(float).copy(),tmax,be,trail,out,xk,why)
    return out,xk,why
def S(r):
    n=len(r); 
    if n<5: return dict(n=n,wr=np.nan,avg=np.nan,pf=np.nan,t=np.nan)
    return dict(n=n,wr=100*(r>0).mean(),avg=r.mean(),pf=r[r>0].sum()/max(1e-9,-r[r<=0].sum()),t=r.mean()/r.std()*n**.5)
def dd(r):
    eq=np.cumsum(r); m=(np.maximum.accumulate(np.r_[0,eq])[1:]-eq).max(); s=c=0
    for z in r: c=c+1 if z<=0 else 0; s=max(s,c)
    return m,s
