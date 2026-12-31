from lib import *
def er_at(M,t,start=T(9,30),step=5):
    c=M.ff; seg=c[:,start-1:t][:, ::step]; net=seg[:,-1]-seg[:,0]; path=np.abs(np.diff(seg,axis=1)).sum(1); return np.abs(net)/np.maximum(path,1e-9), net/M.atr
def trend_sig(M,delay=1,eth=.35,mth=.3,times=(T(11,30),T(12),T(12,30),T(13),T(13,30)),vx=True):
    """TREND: first checkpoint where efficiency ratio of 5-min closes since 09:30 > eth and |move from 09:30 open| > mth ATR"""
    n=M.n; dec=np.full(n,-1); side=np.zeros(n)
    for t in times:
        er,mv=er_at(M,t); k=(dec<0)&(er>eth)&(abs(mv)>mth); dec=np.where(k,t,dec); side=np.where(k,np.sign(mv),side)
    if vx: k=M.vxn>30; dec=np.where(k,-1,dec); side=np.where(k,0.,side)
    return market(M,dec,side,delay)
def trend(M,delay=1,sl=.35,tp=.40,**kw): return run(M,trend_sig(M,delay,**kw),sl*M.atr,tp*M.atr,T(15,59))
def late_sig(M,delay=1,t=T(15),ref=T(12),th=.4):
    mv=(M.ff[:,t-1]-M.ff[:,ref-1])/M.atr; s=np.where(abs(mv)>th,np.sign(mv),0.); return market(M,np.where(s!=0,t,-1),s,delay)
def late(M,delay=1,sl=.30,tp=9.,**kw): return run(M,late_sig(M,delay,**kw),sl*M.atr,tp*M.atr,T(15,59))
def retp(M,delay=1,before=T(13,30)):
    """RE-TP: after the current rule's take-profit is hit before 13:30, re-enter in the same direction (decision = minute after exit bar)"""
    r0,x0,s0=current(M,1); won=np.isfinite(r0)&(r0>.5)&(x0<before)
    return run(M,market(M,np.where(won,x0+1,-1),np.where(won,s0[1],0.),delay),.35*M.atr,.40*M.atr,T(15,59))
def dd(r):
    e=np.cumsum(np.nan_to_num(r)); return (np.maximum.accumulate(e)-e).max()
def streak(r):
    r=r[np.isfinite(r)]; b=c=0
    for v in r:
        c=c+1 if v<=0 else 0; b=max(b,c)
    return b
