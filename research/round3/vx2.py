import sys; sys.path.insert(0,'..')
from fin import *
z=np.load('feat.npz'); M=Mkt('nas'); r=z['r'].copy(); v=z['vxn_level']
Ps=((2016,2018),(2019,2020),(2021,2022),(2023,2024),(2025,2025),(2026,2026),(2016,2026))
def rep(lab,rr):
    w=rr[np.isfinite(rr)]; eq=np.cumsum(w); c=b=0
    for q in w: c=c+1 if q<0 else 0; b=max(b,c)
    print(f'{lab:<14}',' | '.join(f"{p['n']:4d} {p['wr']:3.0f}% {p['avg']:+.3f}" for p in per(M,rr,Ps)),'t%.1f maxDD %.1f streak %d total %.0f'%(st(rr)['t'],(np.maximum.accumulate(eq)-eq).max(),b,eq[-1]))
    return {int(y):round(float(np.nansum(rr[M.y==y])),1) for y in sorted(set(M.y))}
rep('all',r)
for c in (28,30,32,35):
    x=r.copy(); x[v>c]=np.nan; print(rep(f'skip VXN>{c}',x))
