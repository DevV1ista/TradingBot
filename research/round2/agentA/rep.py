from lib import *; from grid import SLS,TPS,TMS,VAR,rvunit; import grid, pickle
from wf import R,W,y,UN,stats,smooth,wfrun,lab,mu,sh,wr
from scipy.stats import spearmanr
np.set_printoptions(linewidth=220,precision=3,suppress=True)
M=Cur('nas'); YRS=list(range(2016,2027)); INF=np.inf
print('ATR points median 2026: %.0f ; 2016: %.0f ; trades/week all years: %.2f'%(np.nanmedian(M.atr[M.y==2026]),np.nanmedian(M.atr[M.y==2016]),len(y)/(11*52)))
# ---- surface stability across halves
h1=y<=2020; h2=y>=2021; a=stats(h1); b=stats(h2)
print('surface stability: spearman of per-cell Sharpe 2016-20 vs 2021-26: all cells %.2f ; ATR/EOD/none SLxTP %.2f'%(spearmanr(a[1].ravel(),b[1].ravel())[0],spearmanr(a[1][0,:,:,4,0].ravel(),b[1][0,:,:,4,0].ravel())[0]))
print('  mean avgR all cells: 2016-18 %+.3f 2019-21 %+.3f 2022-24 %+.3f 2025-26 %+.3f'%tuple(R[...,(y>=p)&(y<=q)].mean() for p,q in((2016,2018),(2019,2021),(2022,2024),(2025,2026))))
print('  ATR/EOD/none avgR by TP column (mean over SL>=.20) per half:'); 
for nm,s_ in(('2016-20',a),('2021-26',b)): print('   ',nm,' '.join(f'{x:+.3f}' for x in s_[0][0,5:,:,4,0].mean(0)))
print('  ... by SL row (mean over TP>=.5) per half:')
for nm,s_ in(('2016-20',a),('2021-26',b)): print('   ',nm,' '.join(f'{x:+.3f}' for x in s_[0][0,:,8:,4,0].mean(1)))
print('  BE/trail effect per half (ATR, EOD, SL>=.2, mean Sharpe*sqrt(n) over all TP):')
for nm,s_,nn in(('2016-20',a,h1.sum()),('2021-26',b,h2.sum())): print('   ',nm,{VAR[v][0]:round(float(s_[1][0,5:,:,4,v].mean()*nn**.5),2) for v in range(6)})
print('  tmax effect per half:'); 
for nm,s_,nn in(('2016-20',a,h1.sum()),('2021-26',b,h2.sum())): print('   ',nm,{int(TMS[t]):round(float(s_[1][0,5:,:,t,0].mean()*nn**.5),2) for t in range(5)})
print('  unit effect per half (EOD,none):'); 
for nm,s_,nn in(('2016-20',a,h1.sum()),('2021-26',b,h2.sum())): print('   ',nm,{UN[u]:round(float(s_[1][u,5:,:,4,0].mean()*nn**.5),2) for u in range(3)})
# ---- candidates
def unitfor(M,s,u): return None if u=='atr' else rvunit(M,s) if u=='rv' else np.sqrt(rvunit(M,s)*M.atr)
SIG={}; PTH={}
def P_(d,u,costmul=1.):
    if (d,u) not in PTH:
        grid.DELAY=d; s=cands(M,d)[NAME]; PTH[(d,u)]=paths(M,s,unitfor(M,s,u))
    P=dict(PTH[(d,u)]); 
    if costmul!=1.: P['cost']=P['cost']*costmul; 
    return P
def cfg(u,sl,tp,tm=10000,be=0.,tr=0.,d=1,cm=1.):
    P=P_(d,u,cm); r,xk,why=go(P,sl,tp,tm,be,tr); return r,why,P['y']
CANDS=[('A current  SL.20 TP.16',('atr',.20,.16)),('B highwin  SL.40 TP.20',('atr',.40,.20)),('B2 highwin SL.40 TP.20 trail1.0',('atr',.40,.20,10000,0.,1.)),('B3 highwin SL.50 TP.25',('atr',.50,.25)),
       ('C balanced SL.35 TP.40',('atr',.35,.40)),('D runner   SL.30 noTP',('atr',.30,INF)),('E runner+BE SL.35 TP1.0 be.5',('atr',.35,1.0,10000,.5,0.))]
def wfseries(picks,d=1,cm=1.):
    """apply per-year WF picks (chosen on delay-1 grid) with delay d"""
    rr=[];ww=[];yy=[]
    for (Y,_,_,_,_,_,ix) in picks:
        u,a_,b_,t_,v_=ix; r,why,py=cfg(UN[u],SLS[a_],TPS[b_],int(TMS[t_]),VAR[v_][1],VAR[v_][2],d,cm); k=py==Y; rr.append(r[k]);ww.append(why[k]);yy.append(py[k])
    return np.concatenate(rr),np.concatenate(ww),np.concatenate(yy)
def line(nm,r,why,yy,wk):
    s=S(r); m,stk=dd(r); print(f"{nm:<36} n{s['n']:5d} wr{s['wr']:5.1f}% avgR{s['avg']:+.4f} pf{s['pf']:.2f} t{s['t']:+.2f} maxDD{m:5.1f}R streak{stk:3d} timeexit{100*(why==0).mean():5.1f}% | %/wk@0.5%%: {s['avg']*0.5*wk:+.3f}  totalR {r.sum():+.1f}")
def peryear(nm,r,yy): print(f'{nm:<36}'+' '.join(f"{(r[yy==Y].mean() if (yy==Y).any() else np.nan):+.3f}/{(100*(r[yy==Y]>0).mean() if (yy==Y).any() else np.nan):2.0f}" for Y in YRS))
wk=len(y)/(11*52)
WFS={}
for nm,kw in(('WF full family (pre-specified)',dict()),('WF ATR all variants',dict(fam=np.arange(3)[:,None,None,None,None]==0+np.zeros(mu.shape,bool))),('WF win>=55',dict(minwr=.55)),('WF win>=60',dict(minwr=.60)),('WF win>=65',dict(minwr=.65))):
    _,p=wfrun(verbose=False,**kw); WFS[nm]=p
print('\n=== SUMMARY, full sample 2016-2026 for fixed candidates (in-sample!)')
for nm,c in CANDS: r,why,yy=cfg(*c); line(nm,r,why,yy,wk)
print('\n=== SUMMARY, 2019-2026 only (walk-forward = out-of-sample; fixed candidates shown on the same years for comparison)')
for nm,p in WFS.items(): r,why,yy=wfseries(p); line(nm,r,why,yy,wk)
for nm,c in CANDS: r,why,yy=cfg(*c); k=yy>=2019; line(nm,r[k],why[k],yy[k],wk)
print('\n=== SUMMARY, 2023-2026 only (most recent 4 years)')
for nm,p in WFS.items(): r,why,yy=wfseries(p); k=yy>=2023; line(nm,r[k],why[k],yy[k],wk)
for nm,c in CANDS: r,why,yy=cfg(*c); k=yy>=2023; line(nm,r[k],why[k],yy[k],wk)
print('\n=== PER YEAR avgR/win%   '+' '*12+'      '.join(str(Y) for Y in YRS))
for nm,p in WFS.items(): r,why,yy=wfseries(p); peryear(nm,r,yy)
for nm,c in CANDS: r,why,yy=cfg(*c); peryear(nm,r,yy)
print('trades per year',[int((y==Y).sum()) for Y in YRS])
print('\n=== ENTRY DELAY sensitivity: avgR / win% / t   (delay 0,1,2,3 min); WF rows 2019-26, fixed rows 2016-26')
for nm,p in WFS.items():
    print(f'{nm:<36}'+' | '.join('%+.4f/%.0f/%+.2f'%((lambda s:(s['avg'],s['wr'],s['t']))(S(wfseries(p,d)[0]))) for d in (0,1,2,3)))
for nm,c in CANDS:
    print(f'{nm:<36}'+' | '.join('%+.4f/%.0f/%+.2f'%((lambda s:(s['avg'],s['wr'],s['t']))(S(cfg(*(c+(10000,0.,0.)[len(c)-3:]),d=d)[0]))) for d in (0,1,2,3)))
print('\n=== COST x2 (spread+commission doubled), delay 1: avgR/t')
for nm,p in WFS.items(): s=S(wfseries(p,1,2.)[0]); print(f'{nm:<36} %+.4f t%+.2f'%(s['avg'],s['t']))
for nm,c in CANDS: s=S(cfg(*(c+(10000,0.,0.)[len(c)-3:]),cm=2.)[0]); print(f'{nm:<36} %+.4f t%+.2f'%(s['avg'],s['t']))
# ---- paired tests vs current, bootstrap
rA=cfg(*CANDS[0][1])[0]; rng_=np.random.default_rng(7)
print('\n=== paired difference vs current exit (same trades), full sample and 2019-26, 2023-26')
for nm,c in CANDS[1:]:
    r=cfg(*c)[0]; d_=r-rA; out=[]
    for k in (y>=2016,y>=2019,y>=2023): x=d_[k]; out.append('%+.4f (t%+.2f)'%(x.mean(),x.mean()/x.std()*len(x)**.5))
    print(f'{nm:<36}',' | '.join(out))
print('bootstrap 90%% CI of avgR 2019-26:')
for nm,p in WFS.items():
    r=wfseries(p)[0]; b_=[rng_.choice(r,len(r)).mean() for _ in range(5000)]; print(f'  {nm:<36} %+.3f..%+.3f  P(<=0)=%.3f'%(*np.quantile(b_,[.05,.95]),(np.array(b_)<=0).mean()))
r=rA[y>=2019]; b_=[rng_.choice(r,len(r)).mean() for _ in range(5000)]; print(f'  {"A current":<36} %+.3f..%+.3f  P(<=0)=%.3f'%(*np.quantile(b_,[.05,.95]),(np.array(b_)<=0).mean()))
# ---- honest win-rate frontier: smoothed in-sample plateau best per win-rate floor + small-SL constraint
print('\n=== WIN-RATE FRONTIER (in-sample 2016-26, smoothed 3x3 avgR; ATR unit, EOD, no BE/trail): best cell with smoothed win >= X')
ms=smooth(mu); ws=smooth(wr); ss=smooth(sh)
for X in (.50,.55,.60,.65,.70,.75,.80):
    a_=np.where(ws[0,:,:,4,0]>=X,ss[0,:,:,4,0],-np.inf); i,j=np.unravel_index(a_.argmax(),a_.shape)
    print(f'  win>={X:.2f}: SL{SLS[i]:.2f} TP{TPS[j]:.2f} raw avgR{mu[0,i,j,4,0]:+.3f} wr{100*wr[0,i,j,4,0]:.0f} t{sh[0,i,j,4,0]*len(y)**.5:+.2f} | smoothed avgR{ms[0,i,j,4,0]:+.3f}')
print('  same with SMALL stops only (SL<=0.16 ATR):')
for X in (.50,.55,.60,.65):
    a_=np.where(ws[0,:5,:,4,0]>=X,ss[0,:5,:,4,0],-np.inf); i,j=np.unravel_index(a_.argmax(),a_.shape)
    print(f'  win>={X:.2f}: SL{SLS[i]:.2f} TP{TPS[j]:.2f} raw avgR{mu[0,i,j,4,0]:+.3f} wr{100*wr[0,i,j,4,0]:.0f} t{sh[0,i,j,4,0]*len(y)**.5:+.2f} | smoothed avgR{ms[0,i,j,4,0]:+.3f}')
