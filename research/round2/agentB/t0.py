from lib import *
import time,pickle
t0=time.time(); M=Cur('nas'); print('n',M.n,M.days[0],M.days[-1],'cost/ATR',np.nanmedian(M.cost/M.atr),'slip/ATR',np.nanmedian(M.slip/M.atr),time.time()-t0)
for sl,tp in ((.2,.16),(.2,.2),(.25,.2),(.15,.12),(.3,.3)):
    R,X=outcomes(M,sl,tp); np.savez(f'oc_{sl}_{tp}.npz',R=R,X=X); print(sl,tp,time.time()-t0)
F,D=feats(M); pickle.dump((F,D),open('feat.pkl','wb')); print(time.time()-t0)
# baseline parity
from fin import cands
s=cands(M)['ENS r15+m10+m11']; r,x=run(M,s,.2*M.atr,.16*M.atr,T(15,59)); line(M.y,r,'baseline engine')
R,X=np.load('oc_0.2_0.16.npz').values()
tr=M.y<=2024
print('uncond long',np.nanmean(R[0][tr]),'short',np.nanmean(R[1][tr]),'wr',np.nanmean(R[0][tr]>0),np.nanmean(R[1][tr]>0))
