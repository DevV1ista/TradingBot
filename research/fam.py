import sys; sys.path.insert(0,'.')
from eng import *
from itertools import product
def rng(M,a,b): return np.nanmax(M.h[:,a:b],1),np.nanmin(M.l[:,a:b],1)
def first(cond,a):  # first True column -> decision minute (after that bar closes)
    k=cond.any(1); return np.where(k,cond.argmax(1)+a+1,-1)
def filters(M,side):
    """name -> multiplier array (0 = skip)"""
    f={'all':np.ones(M.n)}
    for k in (20,50): f[f'trend{k}']=(side==M.trend[k])*1.; f[f'counter{k}']=(side==-M.trend[k])*1.
    return f
def apply(sig,mask):
    em,sd,px=sig; k=mask>0; return np.where(k,em,-1),np.where(k,sd,0.),px
def signals(M):
    """yield (name, sig, end)"""
    g=M.name=='gold'; A=M.atr; c=M.ff; n=M.n; idx=np.arange(n)
    ends=(T(12),T(14),T(15,59)) if g else (T(12),T(15,59))
    # A range breakout (stop orders) and B range fade (limit-like: enter after bar closes back inside)
    sess=[(20,0,1,0),(20,0,2,0),(0,0,3,0),(3,0,5,0),(3,0,8,0),(8,20,9,30),(9,30,10,0),(9,30,10,30)] if g else [(18,0,9,30),(3,0,9,30),(8,0,9,30),(9,30,9,35),(9,30,9,45),(9,30,10,0),(9,30,10,30)]
    for (h1,m1,h2,m2) in sess:
        a,b=T(h1,m1),T(h2,m2); hi,lo=rng(M,a,b); w=(hi-lo)/A
        med=np.array([np.nan if i<60 else np.nanmedian(w[i-60:i]) for i in range(n)])
        for wn,ok in (('any',w>0),('narrow',w<med),('wide',w>med)):
            for dl in (120,240):
                e=min(b+dl,T(15)); end=min(e+240,T(15,59))
                em=np.empty(n,np.int64); sd=np.empty(n); px=np.empty(n)
                stopfill(M.o,M.h,M.l,np.where(ok,hi,np.nan),np.where(ok,lo,np.nan),b,e,em,sd,px,M.slip)
                yield f'brk {h1}:{m1:02d}-{h2}:{m2:02d} {wn} dl{dl}',(em,sd,px),end
                # fade: price traded beyond range by x ATR then 1m close back inside
                for ex in (0.,.05):
                    H=M.h[:,b:e]; L=M.l[:,b:e]; C=c[:,b:e]
                    up=np.maximum.accumulate(np.nan_to_num(H,nan=-1e9),1)>(hi+ex*A)[:,None]; dn=np.minimum.accumulate(np.nan_to_num(L,nan=1e9),1)<(lo-ex*A)[:,None]
                    s_=first(up&(C<hi[:,None])&ok[:,None],b); l_=first(dn&(C>lo[:,None])&ok[:,None],b)
                    su=np.where(s_<0,9999,s_); lu=np.where(l_<0,9999,l_); dec=np.minimum(su,lu); sd=np.where(dec==9999,0,np.where(su<lu,-1,1)); 
                    yield f'fade {h1}:{m1:02d}-{h2}:{m2:02d} {wn} ex{ex} dl{dl}',market(M,np.where(dec==9999,-1,dec),sd),end
    # C time momentum/reversal: move from ref to t
    ts=[(2,0),(3,0),(4,0),(5,0),(7,0),(8,0),(8,35),(9,0),(9,35),(10,0),(10,30),(11,0),(12,0)] if g else [(9,35),(9,45),(10,0),(10,30),(11,0),(12,0),(13,0),(14,0),(15,0),(15,30)]
    for (hh,mm) in ts:
        t=T(hh,mm); p=c[:,t-1]
        refs={'pc':M.pc,'60m':c[:,t-61],'15m':c[:,t-16],'5m':c[:,t-6],'180m':c[:,t-181]}
        if t>T(9,30): refs['open']=M.o[:,T(9,30)]
        for rn,ref in refs.items():
            mv=(p-ref)/A
            for th in (0.,.05,.1,.2,.35):
                s0=np.where(abs(mv)>th,np.sign(mv),0)
                for d,dn in ((1,'mom'),(-1,'rev')): yield f'{dn} {hh}:{mm:02d} vs {rn} >{th}',market(M,np.full(n,t),d*s0),min(t+240,T(15,59))
    # D stretch from session mean -> revert ; E pullback in trend
    for (h1,m1,s,e) in ([(18,0,T(3),T(8)),(3,0,T(5),T(11)),(8,0,T(9),T(13))] if g else [(9,30,T(10),T(12)),(9,30,T(11),T(15)),(4,0,T(9,35),T(11))]):
        a=T(h1,m1); C=c[:,a:e]; cm=np.nancumsum(C,1)/np.arange(1,e-a+1); dv=((C-cm)/A[:,None])[:,s-a:]
        for th in (.15,.25,.35,.5):
            for d,dn in ((-1,'meanrev'),(1,'stretchmom')):
                x=abs(dv)>th; dec=first(x,s); sd=np.where(dec>0,d*np.sign(dv[idx,np.maximum(dec-1-s,0)]),0)
                yield f'{dn} from {h1}:{m1:02d} {(s//60-6)%24}h th{th}',market(M,dec,sd),min(e+180,T(15,59))
            # pullback: mean side trend established (|dv|>th) then returns to mean
            est=np.maximum.accumulate(abs(dv)>th,1); fs=np.where((abs(dv)>th).any(1),np.sign(dv[idx,(abs(dv)>th).argmax(1)]),0)
            back=est&((dv*fs[:,None])<=.03); dec=first(back,s)
            yield f'pullback from {h1}:{m1:02d} {(s//60-6)%24}h th{th}',market(M,dec,np.where(dec>0,fs,0)),min(e+180,T(15,59))
    # F previous day high/low break and fade ; G RSI on 5m
    for (s,e) in ([(T(2),T(8)),(T(8),T(12))] if g else [(T(9,30),T(12)),(T(9,30),T(15))]):
        C=c[:,s:e]; o0=c[:,s-1]; ins=(o0<M.ph)&(o0>M.pl)
        em=np.empty(n,np.int64); sd=np.empty(n); px=np.empty(n)
        stopfill(M.o,M.h,M.l,np.where(ins,M.ph,np.nan),np.where(ins,M.pl,np.nan),s,e,em,sd,px,M.slip)
        yield f'pdhl brk {(s//60-6)%24}h',(em,sd,px),min(e+180,T(15,59))
        yield f'pdhl fade {(s//60-6)%24}h',market(M,np.where(em>=0,em+1,-1),-sd),min(e+180,T(15,59))
        for bar in (5,15):
            f=c[:,bar-1::bar]; df=np.diff(f,axis=1); 
            for ln in (2,14):
                k=1/ln; up=np.zeros(n); dn_=np.zeros(n); R=np.full(f.shape,np.nan)
                for j in range(df.shape[1]):
                    x=np.nan_to_num(df[:,j]); up=up*(1-k)+k*np.maximum(x,0); dn_=dn_*(1-k)+k*np.maximum(-x,0); R[:,j+1]=100*up/np.maximum(up+dn_,1e-9)
                j0,j1=s//bar,e//bar; Z=R[:,j0:j1]
                for th in ((5,10,20) if ln==2 else (20,25,30)):
                    lo_=Z<th; hi_=Z>100-th; x=lo_|hi_; ka=x.any(1); j=x.argmax(1); dec=np.where(ka,(j+j0+1)*bar,-1); sd=np.where(ka,np.where(lo_[idx,j],1,-1),0)
                    yield f'rsi{ln} {bar}m <{th} {(s//60-6)%24}h',market(M,dec,sd),min(e+180,T(15,59))
                    yield f'rsi{ln} {bar}m mom {th} {(s//60-6)%24}h',market(M,dec,-sd),min(e+180,T(15,59))
    if not g:
        gp=(M.o[:,T(9,30)]-M.pc)/A
        for th in (.1,.25,.5):
            for d,dn in ((1,'gapgo'),(-1,'gapfill')): yield f'{dn} >{th}',market(M,np.full(n,T(9,31)),d*np.where(abs(gp)>th,np.sign(gp),0)),T(15,59)
SLS=(.08,.12,.18,.25,.35); RR=(.6,.8,1.,1.25,1.5,2.)
