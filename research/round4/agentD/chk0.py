import numpy as np, pandas as pd, sys
sys.path.insert(0,'/home/claude/lab')
z=np.load('/home/claude/lab/nas.npz'); print(z.files, z['c'].shape, z['days'][:3], z['days'][-3:])
from eng import Mkt,T
M=Mkt('nas'); print('good days',M.n)
nd=pd.read_csv('ext/cy/data/processed/ndx_daily.csv'); nd=nd[nd.date>='2016-01-01']
raw=set(z['days'].astype(str)); good=set(M.days.astype(str)); ndx=set(nd.date)
print('ndx days',len(ndx),'missing in raw',sorted(ndx-raw)[:40],len(ndx-raw)); print('missing in good',len(ndx-good),sorted(ndx-good)[:60]); print('extra in good',sorted(good-ndx)[:30],len(good-ndx))
# compare CFD 16:00 close with NDX close
d=pd.DataFrame({'date':M.days.astype(str),'cfd':M.ff[:,T(15,59)],'p1550':M.ff[:,T(15,50)]}).merge(nd,on='date')
r=(d.cfd/d.close-1); print(r.describe()); print(d.groupby(d.date.str[:4]).apply(lambda g:(g.cfd/g.close-1).abs().max()))
rc=d.cfd.pct_change()-d.close.pct_change(); print('ret diff std',rc.std(), rc.abs().max())
