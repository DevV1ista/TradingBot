import sys; sys.path.insert(0,'/home/claude/lab')
import pickle, numpy as np, pandas as pd
from eng import st
res=pickle.load(open('/home/claude/lab/agentC/res.pkl','rb')); n=res['nas']; s=res['spx']; j=n.join(s,rsuffix='2',how='inner')
f=lambda r: (lambda p: f"n{p['n']} wr{p['wr']:.1f}% {p['avg']:+.3f}R t{p['t']:+.2f}")(st(r.dropna().values))
both=j.r.notna()&j.r2.notna(); same=both&(j.sd==j.sd2)
print('NAS trades, SPX same dir same day :',f(j.r[same]),'| SPX on those days:',f(j.r2[same]))
print('NAS trades, SPX no trade          :',f(j.r[j.r.notna()&j.r2.isna()]))
print('NAS trades, SPX opposite          :',f(j.r[both&~same]),'| SPX:',f(j.r2[both&~same]))
print('SPX trades, NAS no trade          :',f(j.r2[j.r2.notna()&j.r.isna()]))
for a,b in ((2016,2018),(2019,2020),(2021,2022),(2023,2024),(2025,2026)):
    k=(j.index.year>=a)&(j.index.year<=b); print(a,b,'same-dir days  NAS',f(j.r[same&k]),' SPX',f(j.r2[same&k]))
print('--- causal split (SPX entry minute <= NAS entry minute, i.e. known when NAS enters)')
c=same&(j.em2<=j.em); print('NAS, SPX already/simultaneously same dir:',f(j.r[c]),'| NAS all other trades:',f(j.r[j.r.notna()&~c]))
for a,b in ((2016,2018),(2019,2020),(2021,2022),(2023,2024),(2025,2026)):
    k=(j.index.year>=a)&(j.index.year<=b); print(a,b,'confirmed',f(j.r[c&k]),'| rest',f(j.r[j.r.notna()&~c&k]))
