from fin import *
M=Cur('nas'); s=cands(M,1)['ENS r15+m10+m11']; r,x=run(M,s,.35*M.atr,.40*M.atr,T(15,59)); r[np.load('round3/feat.npz')['vxn_level']>30]=np.nan
tot=0
for y in list(range(2016,2027))+[0]:
    k=(M.y==y) if y else M.y>0; v=r[k]; w=v[np.isfinite(v)]; d=k.sum(); R=w.sum(); eq=np.cumsum(w); dd=(np.maximum.accumulate(eq)-eq).max()
    dayp=np.nan_to_num(v)*.5
    print(y or 'ALL', 'days',d,'trades',len(w),'wr %.0f'%(100*(w>0).mean()),'R %.1f'%R,'pct/yr %.1f'%(R*.5/(1 if y else 10.9)),'usd %.0f'%(R*500),'per day pct %.4f usd %.0f'%(R*.5/d,R*500/d),'per week pct %.3f'%(R*.5/d*5),'maxDD pct %.1f'%(dd*.5),'best day %.2f worst %.2f'%(dayp.max(),dayp.min()),'months+ %d/%d'%tuple((lambda mm:[sum(np.nansum(r[k&(mm==m)])>0 for m in set(mm[k])),len(set(mm[k]))])(np.array([q[:7] for q in M.days]))))
print(M.days[0],M.days[-1])
