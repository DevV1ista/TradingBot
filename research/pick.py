from fin import *
M=Cur('nas'); R=Mkt('nas')
Ps=((2016,2018),(2019,2020),(2021,2022),(2023,2024),(2025,2025),(2026,2026),(2016,2026))
def L(M,s,sl,q,l):
    r,x=run(M,s,sl*M.atr,sl*q*M.atr,T(15,59)); print(f'{l:<34}',' | '.join(f"{z['n']:4d} {z['wr']:3.0f}% {z['avg']:+.3f}" for z in per(M,r,Ps)),'t%.1f'%st(r)['t']); return r,x
for d in (0,1,2,3): r,x=L(M,cands(M,d)['ENS r15+m10+m11'],.2,.8,f'SL.20 TP.16 delay{d}'); 
r,x=L(M,cands(M,1)['ENS r15+m10+m11'],.2,.8,'pick'); f=np.isfinite(r)
v=r[f]; eq=np.cumsum(v); print('maxDD R',(np.maximum.accumulate(eq)-eq).max().round(1),'total',eq[-1].round(1),'time exits %.1f%%'%(100*(x[f]==T(15,59)).mean()),'winners time-exit %.1f%%'%(100*(x[f&(r>0)]==T(15,59)).mean()),'median hold min',np.median((x-cands(M,1)['ENS r15+m10+m11'][0])[f]))
print({int(y):(round(float(np.nansum(r[M.y==y])),1),round(100*(r[f&(M.y==y)]>0).mean())) for y in sorted(set(M.y))}); L(R,cands(R,1)['ENS r15+m10+m11'],.2,.8,'actual historical costs')
print('trades/yr',f.sum()/len(set(M.y)))
