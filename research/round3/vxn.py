import sys; sys.path.insert(0,'..')
from fin import *
z=np.load('feat.npz'); M=Mkt('nas'); r=z['r']; v=z['vxn_level']; f=np.isfinite(r)&np.isfinite(v)
tr=M.y<=2022; q=np.nanquantile(v[f&tr],[.2,.4,.6,.8,2/3]); print('training quintile cuts',q[:4].round(1),'tercile cut',q[4].round(1))
for lab,k in(('2016-22',tr),('2023-26',~tr)):
    print(lab,' '.join(f"[{st(r[f&k&(v>a)&(v<=b)])['n']:3d} {st(r[f&k&(v>a)&(v<=b)])['avg']:+.3f}]" for a,b in zip(np.r_[0,q[:4]],np.r_[q[:4],999])))
hi=v>q[4]; o=f&~tr
a,b=r[o&hi],r[o&~hi]; d=a.mean()-b.mean(); se=(a.var()/len(a)+b.var()/len(b))**.5
print('unseen 2023-26: high VXN n%d avg %+.3f | rest n%d avg %+.3f | diff t %.2f'%(len(a),a.mean(),len(b),b.mean(),d/se))
for lab,k in(('2016-22',tr),('2023-24',(M.y>=2023)&(M.y<=2024)),('2025-26',M.y>=2025),('all',M.y>0)):
    x=st(r[f&k&~hi]); y=st(r[f&k]); print(f"{lab}: skip-high-VXN n{x['n']} wr{x['wr']:.0f} avg{x['avg']:+.3f} t{x['t']:.1f} total {np.nansum(r[f&k&~hi]):.0f}R  vs all n{y['n']} avg{y['avg']:+.3f} total {np.nansum(r[f&k]):.0f}R")
for y_ in range(2016,2027): k=f&(M.y==y_); print(y_,'high-VXN trades',int((k&hi).sum()),'sum R %.1f'%np.nansum(r[k&hi]),end=' | ')
