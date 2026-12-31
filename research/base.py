import sys; sys.path.insert(0,'.')
from eng import *
G,N=Mkt('gold'),Mkt('nas'); print(G.n,N.n, 'atr now',G.atr[-1],N.atr[-1],'cost',G.cost[-1],N.cost[-1])
def levels(M,a,b): return np.nanmax(M.h[:,a:b],1),np.nanmin(M.l[:,a:b],1)
print('periods: 2016-22 | 2023-24 | 2025-26   (after costs, in R)')
hi,lo=levels(G,T(20),T(1)); w=(hi-lo)/((hi+lo)/2); ok=(w>=.003)&(w<=.016)
lu=np.where(ok,hi,np.nan); ld=np.where(ok,lo,np.nan); em=np.empty(G.n,np.int64); sd=np.empty(G.n); px=np.empty(G.n)
stopfill(G.o,G.h,G.l,lu,ld,T(1),T(14),em,sd,px,G.slip); sl=np.minimum(hi-lo,.006*hi)
for k in (4,2,1,.75,.5):
    r,x=run(G,(em,sd,px),sl,k*sl,T(14)); show(G,r,f'gold current breakout TP {k}R')
r,x=run(G,(em,sd,px),sl,4*sl,T(14)); k=np.isfinite(r); print('  exits: SL %.0f%% TP %.0f%% time %.0f%%; share of winners that are time exits %.0f%%'%(100*(r[k]<-.95).mean(),100*(r[k]>3.8).mean(),100*(x[k]==T(14)).mean(),100*(x[k&(r>0)]==T(14)).mean()))
sideN=np.sign(N.ff[:,T(9,34)]-N.o[:,T(9,30)])
for dl in (0,1,3):
    s=market(N,np.full(N.n,T(9,35)),sideN,dl)
    r,x=run(N,s,.25*N.atr,.75*N.atr,T(15,59)); show(N,r,f'nas current first candle 3R, delay {dl}')
k=np.isfinite(r); print('  exits: SL %.0f%% TP %.0f%% time %.0f%%; winners by time exit %.0f%%'%(100*(r[k]<-.95).mean(),100*(r[k]>2.9).mean(),100*(x[k]==T(15,59)).mean(),100*(x[k&(r>0)]==T(15,59)).mean()))
for t in (.5,.25,.15): r,x=run(N,market(N,np.full(N.n,T(9,35)),sideN),.25*N.atr,t*N.atr,T(15,59)); show(N,r,f'nas first candle SL.25 TP{t}')
