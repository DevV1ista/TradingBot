# ER rule vs current rule, TRAIN ONLY
from lib import *
M=load(); A=M.atr; c=M.ff; n=M.n; idx=np.arange(n); op=M.o[:,T(9,30)]
tr=M.y<=2022
TR=((2016,2018),(2019,2020),(2021,2022),(2016,2022))
def L(r,lab,k=None):
    k=np.ones(n,bool) if k is None else k
    print(f'{lab:<58}',' | '.join(f"{z['n']:4d} {z['wr']:3.0f}% {z['avg']:+.3f} t{z['t']:+.1f}" for z in [st(r[k&(M.y>=a)&(M.y<=b)]) for a,b in TR]))
def er_at(t,start=T(9,30),step=5):
    seg=c[:,start-1:t][:, ::step]; net=seg[:,-1]-seg[:,0]; path=np.abs(np.diff(seg,axis=1)).sum(1); return np.abs(net)/np.maximum(path,1e-9), net/A
r0,x0,s0=current(M); em0,sd0,_=s0; L(r0,'current')
# 1) ER vs |mv| control at fixed times: among |mv|>.3, split by ER terciles (train cut points)
for (hh,mm) in ((10,30),(11,30),(12,30)):
    t=T(hh,mm); er,mv=er_at(t); s=np.where(abs(mv)>.3,np.sign(mv),0.); sig=market(M,np.where(s!=0,t,-1),s); r,x=run(M,sig,.35*A,.40*A,T(15,59))
    k=np.isfinite(r); q=np.nanquantile(er[k&tr],[1/3,2/3]); L(r,f'{hh}:{mm:02d} mv>.3 all')
    for lab,kk in (('ER low',er<=q[0]),('ER mid',(er>q[0])&(er<=q[1])),('ER high',er>q[1])): L(r,f'   {lab} (cuts {q.round(2)}) |mv| mean {np.nanmean(abs(mv[k&kk&tr])):.2f}',kk)
    # |mv| terciles for comparison
    q2=np.nanquantile(abs(mv)[k&tr],[1/3,2/3])
    for lab,kk in (('|mv| low',abs(mv)<=q2[0]),('|mv| mid',(abs(mv)>q2[0])&(abs(mv)<=q2[1])),('|mv| high',abs(mv)>q2[1])): L(r,f'   {lab} (cuts {q2.round(2)})',kk)
# 2) first-trigger ER rule
def first_er(eth,mth,times,delay=1):
    dec=np.full(n,-1); side=np.zeros(n)
    for t in times:
        er,mv=er_at(t); k=(dec<0)&(er>eth)&(abs(mv)>mth); dec=np.where(k,t,dec); side=np.where(k,np.sign(mv),side)
    return market(M,dec,side,delay),dec,side
for eth in (.35,.4):
  for times,tn in (([T(10,30),T(11),T(11,30),T(12),T(12,30),T(13),T(13,30)],'10:30-13:30'),([T(11,30),T(12),T(12,30),T(13),T(13,30)],'11:30-13:30')):
    sig,dec,side=first_er(eth,.3,times); r,x=run(M,sig,.35*A,.40*A,T(15,59)); f=np.isfinite(r); f0=np.isfinite(r0)
    print(f'=== first ER>{eth} mv>.3 in {tn}'); L(r,'ER rule all')
    L(r,'  current has no trade that day',f&~f0); L(r,'  current trade same side',f&f0&(sd0==side)); L(r,'  current trade opposite side',f&f0&(sd0==-side))
    L(r,'  current trade same side, still open at ER entry',f&f0&(sd0==side)&(x0>=dec+1)); L(r,'  current trade same side, already closed',f&f0&(sd0==side)&(x0<dec+1))
    L(r,'  current closed in profit before',f&f0&(x0<dec+1)&(r0>0)); L(r,'  current closed in loss before',f&f0&(x0<dec+1)&(r0<=0))
    a=np.nan_to_num(r0)[tr]; b=np.nan_to_num(r)[tr]; print('  daily corr with current (train): %.2f ; on days both trade: %.2f'%(np.corrcoef(a,b)[0,1],np.corrcoef(r0[tr&f&f0],r[tr&f&f0])[0,1]))
    L(r0,'  current rule on ER-trigger days',f); L(r0,'  current rule on non-ER days',~f)
