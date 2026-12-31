import sys; sys.path.insert(0,'/home/claude/lab')
from eng import *
from r2 import rsi_mat
from numba import njit
import pandas as pd
pd.set_option('display.width',250)
GRID=np.arange(T(9,35),T(15,1),5)   # decision minutes (bar closed before), entry at open of t+delay
def outcomes(M,sl=.2,tp=.16,delay=1,end=None,grid=GRID,be=0.):
    """R[side(0=long,1=short), day, gridindex], X exit minute"""
    end=end or T(15,59); n=M.n; R=np.full((2,n,len(grid)),np.nan); X=np.full((2,n,len(grid)),-1,np.int64)
    for j,t in enumerate(grid):
        for k,s in enumerate((1.,-1.)):
            sig=market(M,np.full(n,t),np.full(n,s),delay); r,x=run(M,sig,sl*M.atr,tp*M.atr,end,be); R[k,:,j]=r; X[k,:,j]=x
    return R,X
@njit(cache=True)
def pick(S,R,X,grid,cap,cool,samedir_only):
    """S[day,grid] in {-1,0,1}: desired side at each checkpoint. Sequential non-overlapping trades, max cap/day.
    cool: minutes after exit before next entry allowed. Returns arrays day,gi,side,r"""
    n,g=S.shape; D=np.empty(n*cap,np.int64); G=np.empty(n*cap,np.int64); SD=np.empty(n*cap); RR=np.empty(n*cap); K=np.empty(n*cap,np.int64); c=0
    for i in range(n):
        free=-1; k=0; first=0.
        for j in range(g):
            if k>=cap: break
            s=S[i,j]
            if s==0 or grid[j]<free: continue
            if samedir_only and k>0 and s!=first: continue
            a=0 if s>0 else 1; r=R[a,i,j]
            if not np.isfinite(r): continue
            D[c]=i; G[c]=j; SD[c]=s; RR[c]=r; K[c]=k; c+=1; k+=1; free=X[a,i,j]+1+cool
            if k==1: first=s
    return D[:c],G[:c],SD[:c],RR[:c],K[:c]
PS=((2016,2018),(2019,2020),(2021,2022),(2016,2022),(2023,2024))
def stats(y,r,ps=PS):
    return [st(r[(y>=a)&(y<=b)]) for a,b in ps]
def line(y,r,lab,ps=PS):
    print(f'{lab:<46}',' | '.join(f"{z['n']:4d} {z['wr']:3.0f}% {z['avg']:+.3f} t{z['t']:+.1f}" for z in stats(y,r,ps)))
def feats(M,grid=GRID):
    """dict of [day,grid] features known at decision minute t (bars closed before t)"""
    A=M.atr[:,None]; c=M.ff; n=M.n; op=M.o[:,T(9,30)][:,None]; P=c[:,grid-1]
    F={}
    F['mo']=(P-op)/A                       # move from cash open
    F['m60']=(P-c[:,grid-61])/A; F['m30']=(P-c[:,grid-31])/A; F['m15']=(P-c[:,grid-16])/A; F['m120']=(P-c[:,grid-121])/A
    F['mpc']=(P-M.pc[:,None])/A
    for bar in (5,15):
        R=rsi_mat(c[:,bar-1::bar],14); idx=grid//bar-1   # last bar closed at or before t
        F[f'rsi{bar}']=R[:,idx]
    # running session hi/lo since 9:30 (using bars closed before t)
    H=np.maximum.accumulate(np.nan_to_num(M.h[:,T(9,30):T(15,5)],nan=-1e18),1); L=np.minimum.accumulate(np.nan_to_num(M.l[:,T(9,30):T(15,5)],nan=1e18),1)
    gi=grid-1-T(9,30); F['hi']=H[:,gi]; F['lo']=L[:,gi]; F['pos']=(P-F['lo'])/np.maximum(F['hi']-F['lo'],1e-9)   # position in day range
    F['rng']=(F['hi']-F['lo'])/A
    # noise band: avg |move from open| at this time of day over last 14 days
    am=np.abs(P/op-1); sg=np.full(am.shape,np.nan)
    for i in range(14,n): sg[i]=am[i-14:i].mean(0)
    F['nz']=(P/op-1)/sg                     # move from open in units of typical move at that time
    up=np.maximum(op,M.pc[:,None])*(1+sg); dn=np.minimum(op,M.pc[:,None])*(1-sg); F['band']=np.where(P>up,1.,np.where(P<dn,-1.,0.))
    F['P']=P
    # day-level
    D={}
    D['gap']=(M.o[:,T(9,30)]-M.pc)/M.atr
    D['on']=(np.nanmax(M.h[:,0:T(9,30)],1)-np.nanmin(M.l[:,0:T(9,30)],1))/M.atr
    a=pd.Series(M.atr/M.pc); D['atrp']=a.rolling(250,min_periods=100).rank(pct=True).values
    D['atr5']=np.array([np.nan if i<6 else np.mean((M.dh-M.dl)[i-5:i]) for i in range(n)])/M.atr
    D['pd']=np.r_[np.nan,(M.dc-M.do)[:-1]]/M.atr       # previous day open-close move
    D['pdc']=np.r_[np.nan,np.nan,(M.dc[1:-1]-M.dc[:-2])]/M.atr
    D['r30']=(np.nanmax(M.h[:,T(9,30):T(10)],1)-np.nanmin(M.l[:,T(9,30):T(10)],1))/M.atr
    D['tr20']=M.trend[20]; D['tr50']=M.trend[50]; D['dow']=M.dow
    return F,D
