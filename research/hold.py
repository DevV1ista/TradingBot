from fin import *
M=Cur('nas'); R=Mkt('nas')
print('FROZEN: ENS r15+m10+m11 SL.25 q.8 ; HOLDOUT 2025, 2026')
def line(M,s,sl,q,l):
    r,x=run(M,s,sl*M.atr,sl*q*M.atr,T(15,59)); p=per(M,r,((2016,2024),(2025,2025),(2026,2026),(2025,2026))); print(f'{l:<44}',' | '.join(f"n{z['n']:4d} wr{z['wr']:3.0f} avg{z['avg']:+.3f} pf{z['pf']:.2f} t{z['t']:+.1f}" for z in p)); return r,x
C=cands(M); s=C['ENS r15+m10+m11']; r,x=line(M,s,.25,.8,'chosen')
f=np.isfinite(r)&(M.y>=2025); print('time exits %.0f%%  TP %.0f%%  SL %.0f%%; winners by time exit %.0f%%'%(100*(x[f]==T(15,59)).mean(),100*(r[f]>.7).mean(),100*(r[f]<-.95).mean(),100*(x[f&(r>0)]==T(15,59)).mean()))
line(R,cands(R)['ENS r15+m10+m11'],.25,.8,'chosen, actual historical costs')
for d in (0,2,3,5): line(M,cands(M,d)['ENS r15+m10+m11'],.25,.8,f'entry delay {d} min')
for sl,q in ((.2,.8),(.25,.6),(.25,1.),(.3,.7)): line(M,s,sl,q,f'neighbour SL{sl} q{q}')
for k in('rsi15<20 -15h','mom10 60m','mom11 open tr20'): line(M,C[k],.25,.8,'part '+k)
for sd,l in((1,'longs'),(-1,'shorts')): line(M,apply(s,(s[1]==sd)*1.),.25,.8,l)
sideN=np.sign(M.ff[:,T(9,34)]-M.o[:,T(9,30)]); r0,_=line(M,market(M,np.full(M.n,T(9,35)),sideN),.25,3.,'OLD nasdaq strategy')
for nm,rr in(('new',r),('old',r0)):
    v=rr[(M.y>=2016)]; v=v[np.isfinite(v)]; eq=np.cumsum(v); print(nm,'maxDD all years R %.1f'%(np.maximum.accumulate(eq)-eq).max(),'total R %.0f'%eq[-1], 'by year',{int(y):round(float(np.nansum(rr[M.y==y])),1) for y in sorted(set(M.y))})
    st_=c=0
    for z in v: c=c+1 if z<0 else 0; st_=max(st_,c)
    print('  longest losing streak',st_)
rng_=np.random.default_rng(1); v=r[f]; b=[rng_.choice(v,len(v)).mean() for _ in range(10000)]; print('holdout bootstrap P(avg<=0)=%.3f, 90%% CI %.3f..%.3f'%((np.array(b)<=0).mean(),*np.quantile(b,[.05,.95])))
np.save('chosen_r.npy',r)
