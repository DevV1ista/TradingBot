from fin import *
M=Cur('nas'); R=Mkt('nas')
Ps=((2016,2018),(2019,2020),(2021,2022),(2023,2024),(2025,2025),(2026,2026),(2016,2026))
for lab,sl,tp in(('old A .20/.16',.2,.16),('new C .35/.40',.35,.40),('nbr .30/.40',.3,.4),('nbr .40/.40',.4,.4),('nbr .35/.30',.35,.3),('nbr .35/.50',.35,.5)):
    for d in ((1,) if 'nbr' in lab else (0,1,2,3)):
        s=cands(M,d)['ENS r15+m10+m11']; r,x=run(M,s,sl*M.atr,tp*M.atr,T(15,59)); f=np.isfinite(r)
        print(f'{lab} d{d}',' | '.join(f"{z['n']:4d} {z['wr']:3.0f}% {z['avg']:+.3f}" for z in per(M,r,Ps)),'t%.1f'%st(r)['t'])
    if 'new' in lab:
        s=cands(M,1)['ENS r15+m10+m11']; r,x=run(M,s,sl*M.atr,tp*M.atr,T(15,59)); f=np.isfinite(r); v=r[f]; eq=np.cumsum(v)
        print('  maxDD R %.1f total %.0f time exits %.0f%% winners by time exit %.0f%% median hold %d min'%((np.maximum.accumulate(eq)-eq).max(),eq[-1],100*(x[f]==T(15,59)).mean(),100*(x[f&(r>0)]==T(15,59)).mean(),np.median((x-s[0])[f])))
        print('  by year',{int(y):(round(float(np.nansum(r[M.y==y])),1),round(100*(r[f&(M.y==y)]>0).mean())) for y in sorted(set(M.y))})
        c=0;b=0
        for z in v: c=c+1 if z<0 else 0; b=max(b,c)
        print('  losing streak',b,'| TP hit %.0f%% SL hit %.0f%%'%(100*(v>1.0).mean(),100*(v<-.95).mean()))
        r2,_=run(R,cands(R,1)['ENS r15+m10+m11'],sl*R.atr,tp*R.atr,T(15,59)); print('  actual historical costs',' | '.join(f"{z['wr']:3.0f}% {z['avg']:+.3f}" for z in per(R,r2,Ps)),'t%.1f'%st(r2)['t'])
