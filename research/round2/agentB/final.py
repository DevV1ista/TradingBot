# FROZEN final evaluation incl. holdout 2025-2026 (run once)
from t3 import *
from fin import cands
Mc=Cur('nas'); z=np.load('final_sig.npz'); F1,F2=z['F1'],z['F2']
P7=((2016,2018),(2019,2020),(2021,2022),(2023,2024),(2025,2025),(2026,2026),(2025,2026),(2016,2026))
def table(d,r,lab):
    print('=====',lab); yy=y[d]
    for a,b in P7:
        m=(yy>=a)&(yy<=b); v=r[m]; dm=(y>=a)&(y<=b)&ok; ds=np.bincount(d[m],weights=v,minlength=M.n)[dm]; wk=dm.sum()/5
        s=st(v); td=ds.mean()/ds.std()*ds.size**.5
        print(f" {a}-{b}: n{s['n']:5d} wr{s['wr']:5.1f}% avgR{s['avg']:+.3f} PF{s['pf']:.2f} t{s['t']:+.1f} (day-clustered t{td:+.1f}) trades/wk {s['n']/wk:.2f}  R/wk {v.sum()/wk:+.3f} = {0.5*v.sum()/wk:+.3f}%/wk at 0.5% risk")
    eq=np.cumsum(r); dd=(np.maximum.accumulate(np.r_[0,eq])[1:]-eq).max(); c=mx=0
    for v in r: c=c+1 if v<=0 else 0; mx=max(mx,c)
    m=yy>=2025; e2=np.cumsum(r[m]); print(f' all years: total R {eq[-1]:+.1f}, maxDD {dd:.1f} R, longest losing streak {mx}; holdout 2025-26 maxDD {(np.maximum.accumulate(np.r_[0,e2])[1:]-e2).max():.1f} R')
    ds=np.bincount(d,weights=r,minlength=M.n)[ok]; print(f' worst day {ds.min():+.2f} R, share of days with a trade {100*np.mean(np.bincount(d,minlength=M.n)[ok]>0):.0f}%')
    print(' by year',{int(v):(int((yy==v).sum()),round(100*(r[yy==v]>0).mean()),round(float(r[yy==v].sum()),1)) for v in range(2016,2027)})
    rng=np.random.default_rng(0); h=np.bincount(d[m],weights=r[m],minlength=M.n)[(y>=2025)&ok]; b=np.array([rng.choice(h,h.size).sum() for _ in range(5000)])/ (h.size/5)
    print(f' holdout bootstrap (by day) R/wk 90% CI {np.quantile(b,.05):+.3f}..{np.quantile(b,.95):+.3f}, P(<=0)={np.mean(b<=0):.3f}')
res={}
for nm,S in (('F1 long-only',F1),('F2 long+short',F2)):
    d,g,s,r,k=ev(S,3,15); table(d,r,nm+' SL.20 TP.16 delay1'); res[nm]=(d,r)
    if nm[1]=='2':
        for sd,l in ((1,'longs'),(-1,'shorts')):
            m=s==sd; print(f'  F2 {l}:',' | '.join(f"{a}-{b} n{((y[d[m]]>=a)&(y[d[m]]<=b)).sum()} avg{r[m][(y[d[m]]>=a)&(y[d[m]]<=b)].mean():+.3f}" for a,b in P7))
    for dl in (0,2,3):
        R2,X2=np.load(f'oc_d{dl}.npz').values(); d2,g2,s2,r2,k2=ev(S,3,15,False,R2,X2); yy=y[d2]
        print(f'  delay {dl}:',' | '.join(f"{a}-{b} n{((yy>=a)&(yy<=b)).sum()} wr{100*(r2[(yy>=a)&(yy<=b)]>0).mean():.0f} avg{r2[(yy>=a)&(yy<=b)].mean():+.3f}" for a,b in P7))
    for sl,tp in ((.2,.2),(.25,.2),(.15,.12),(.3,.3)):
        R2,X2=np.load(f'oc_{sl}_{tp}.npz').values(); d2,g2,s2,r2,k2=ev(S,3,15,False,R2,X2); yy=y[d2]
        print(f'  SL{sl} TP{tp}:',' | '.join(f"{a}-{b} n{((yy>=a)&(yy<=b)).sum()} wr{100*(r2[(yy>=a)&(yy<=b)]>0).mean():.0f} avg{r2[(yy>=a)&(yy<=b)].mean():+.3f}" for a,b in P7[3:]))
# baseline current rule same metric
sg=cands(Mc)['ENS r15+m10+m11']; rb,xb=run(Mc,sg,.2*Mc.atr,.16*Mc.atr,T(15,59)); f=np.isfinite(rb)&ok; table(np.where(f)[0],rb[f],'BASELINE current rule SL.20 TP.16')
# correlation / combination with baseline (daily R)
d,r=res['F1 long-only']; a=np.bincount(d,weights=r,minlength=M.n); b=np.where(f,rb,0.)
print('daily corr F1 vs baseline %.2f ; days both trade %d'%(np.corrcoef(a[ok],b[ok])[0,1],((a!=0)&(b!=0)&ok).sum()))
