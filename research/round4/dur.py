from fin import *
M=Cur('nas'); s=cands(M,1)['ENS r15+m10+m11']; vx=np.load('round3/feat.npz')['vxn_level']
for sl,tp in((.35,.40),(.25,.30),(.20,.20),(.20,.16)):
    r,x=run(M,s,sl*M.atr,tp*M.atr,T(15,59)); r[vx>30]=np.nan; f=np.isfinite(r); h=(x-s[0])[f]; k=f&(M.y==2026)
    print(f'SL {sl} TP {tp}: 2026 median SL {np.median(sl*M.atr[k]):.0f} pts TP {np.median(tp*M.atr[k]):.0f} pts | wr {100*(r[f]>0).mean():.0f}% avgR {r[f].mean():+.3f} total {r[f].sum():.0f}R | hold median {np.median(h):.0f} min, <=30m {100*(h<=30).mean():.0f}% <=60m {100*(h<=60).mean():.0f}% <=120m {100*(h<=120).mean():.0f}% >240m {100*(h>240).mean():.0f}% | 2025-26 avgR {r[f&(M.y>=2025)].mean():+.3f} | delay3:',end=' ')
    r3,_=run(M,cands(M,3)['ENS r15+m10+m11'],sl*M.atr,tp*M.atr,T(15,59)); r3[vx>30]=np.nan; print('%+.3f'%np.nanmean(r3))
