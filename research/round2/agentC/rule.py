"""frozen rule, generalised only in the clock constants (open time etc.) so the DAX can use its local session. For US markets it is fin.cands()['ENS r15+m10+m11'] itself."""
import sys; sys.path.insert(0,'/home/claude/lab')
import numpy as np
from eng import T, market, run, st
from r2 import rsi_mat
def rsisig(M,bar,ln,th,s,e,delay=1):   # copy of r2.rsisig without the align option
    R=rsi_mat(M.ff[:,bar-1::bar],ln); j0,j1=-(-s//bar)-1,e//bar-1
    Z=R[:,j0:j1]; mins=(np.arange(j0,j1)+1)*bar
    D=np.where(Z>100-th,1,np.where(Z<th,-1,0))
    k=(D!=0).any(1); j=(D!=0).argmax(1); return market(M,np.where(k,mins[j],-1),np.where(k,D[np.arange(M.n),j],0).astype(float),delay)
def ens(M,delay=1,open_=(9,30),rsi_end=(15,0),t10=(10,0),t11=(11,0)):
    A=M.atr;c=M.ff;n=M.n;op=M.o[:,T(*open_)]
    def mom(t,ref,th,tr=None):
        mv=(c[:,t-1]-ref)/A; s=np.where(abs(mv)>th,np.sign(mv),0.)
        if tr: s=np.where(s==M.trend[tr],s,0.)
        return market(M,np.where(s!=0,t,-1),s,delay)
    r15=rsisig(M,15,14,20,T(*open_),T(*rsi_end),delay); m10=mom(T(*t10),c[:,T(*t10)-61],.2); m11=mom(T(*t11),op,.2,20)
    ss=(r15,m10,m11); E=np.array([np.where(s[0]<0,9999,s[0]) for s in ss]); j=E.argmin(0); i=np.arange(n)
    return (np.where(E.min(0)==9999,-1,E.min(0)),np.array([s[1] for s in ss])[j,i],np.array([s[2] for s in ss])[j,i]),j
US=dict(open_=(9,30),rsi_end=(15,0),t10=(10,0),t11=(11,0)); USEND=T(15,59)
DE=dict(open_=(9,0),rsi_end=(16,30),t10=(9,30),t11=(10,30)); DEEND=T(17,29)
def trade(M,delay=1,p=US,end=USEND,sl=.20,tp=.16):
    sig,src=ens(M,delay,**p); r,x=run(M,sig,sl*M.atr,tp*M.atr,end); return r,sig,src,x
