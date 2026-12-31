from lib import *
import time
M=Cur('nas'); s=cands(M)[NAME]
r,x=run(M,s,.2*M.atr,.16*M.atr,END); print(st(r))
t=time.time(); P=paths(M,s); print(P['O'].shape, time.time()-t)
r2,xk,why=go(P,.2,.16); print(S(r2), np.abs(r2-r[P['idx']]).max(), (xk+P['em']!=x[P['idx']]).sum())
for sl,tp,be in((.25,.2,0),(.12,.5,0),(.3,.3,.5)):
    a,_=run(M,s,sl*M.atr,tp*M.atr,END,be); b,_,_=go(P,sl,tp,be=be); print(sl,tp,be,np.nanmax(np.abs(a[P['idx']]-b)))
print(np.bincount(why), 'years',np.unique(P['y'],return_counts=True))
print('entry minute dist (NY hour)',np.unique((P['em']-360)//60,return_counts=True)); print('sides',np.unique(P['sd'],return_counts=True))
print('cost/ATR',P['cost'][:3],'slip',P['slip'][:3]); uptime=open('/proc/loadavg').read(); print(uptime)
