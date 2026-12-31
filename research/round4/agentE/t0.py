import time; t=time.time()
from lib import *
M=load(); print(time.time()-t, M.n, M.days[0], M.days[-1])
r,x,s=current(M); print(st(r)); line(M,r,'current',PS+((2025,2025),(2026,2026)))
print('vxn nan',np.isnan(M.vxn).sum(), 'cost/atr',np.nanmedian(M.cost/M.atr),np.nanmedian(M.slip/M.atr))
# coverage by hour and year
real=np.isfinite(M.c)&(M.h!=M.l)
hrs=[18,20,22,0,2,3,4,6,8,9,10,12,14,15,16,17]
print('yr  '+' '.join(f'{h:5d}' for h in hrs))
for y in range(2016,2027):
    k=M.y==y; print(y,' '.join(f'{real[k][:,T(h):T(h)+60].mean():5.2f}' for h in hrs), k.sum())
print('last finite minute share at 16:30,16:59', np.isfinite(M.c[:,T(16,30)]).mean(), np.isfinite(M.c[:,T(16,58)]).mean(), np.isfinite(M.c[:,T(17,30)]).mean())
# median 1-min range / ATR by hour (proxy for liquidity)
for h in hrs: print(h, '%.4f'%np.nanmedian((M.h-M.l)[:,T(h):T(h)+60]/M.atr[:,None]), end=' | ')
