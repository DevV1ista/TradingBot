"""FTMO 2-step Monte Carlo on the rule's daily results (block bootstrap, 20-day blocks)."""
from fin import *
from numba import njit
M=Cur('nas'); s=cands(M,1)['ENS r15+m10+m11']; r,x=run(M,s,.35*M.atr,.40*M.atr,T(15,59)); r[np.load('round3/feat.npz')['vxn_level']>30]=np.nan
d=np.nan_to_num(r); np.save('daily_R.npy',d)
@njit(cache=True)
def sim(d,risk,shift,n,seed,maxdays):
    np.random.seed(seed); res=np.zeros(4); days=np.zeros(n); L=len(d)
    for k in range(n):
        phase=0; bal=0.; t=0; td=0; i=0; b=0; out=2
        while t<maxdays:
            if b==0: i=np.random.randint(0,L); b=20
            v=d[i%L]; i+=1; b-=1; t+=1
            if v!=0.:
                v=(v-shift)*risk; td+=1; bal+=v
                if v<=-5. or bal<=-10.: out=0; break
                if bal>=(10. if phase==0 else 5.) and td>=4:
                    if phase==1: out=1; break
                    phase=1; bal=0.; td=0
        res[out]+=1; days[k]=t
    return res/n, np.median(days)
print('risk/trade | edge as backtest: pass, fail, undecided after 3y, median days | half edge | zero edge')
for risk in (.25,.5,.75,1.,1.5,2.,3.):
    row=[]
    for shift in (0.,.045,.091):
        p,md=sim(d,risk,shift,40000,7,756); row.append('pass %2.0f%% fail %2.0f%% open %2.0f%% (%3.0f d)'%(100*p[1],100*p[0],100*p[2],md))
    print(f'{risk:4.2f}% | '+' | '.join(row))
