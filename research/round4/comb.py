import numpy as np, pandas as pd
from eng import Mkt
M=Mkt('nas'); cur=pd.Series(np.load('daily_R.npy'),index=pd.DatetimeIndex(M.days))*0.5       # % at 0.5 % risk
ibs=pd.read_csv('agentD/final_ibs_noWE.csv',parse_dates=['date'],index_col='date').pnl_R
d=pd.DataFrame({'cur':cur,'ibs':ibs.reindex(cur.index).fillna(0)*1.4}).fillna(0)        # ibs at half its in-sample "safe" size
print('daily corr %.2f weekly corr %.2f'%(d.cur.corr(d.ibs),d.resample('W').sum().corr().iloc[0,1]))
for nm,s in (('momentum 0.5%',d.cur),('ibs 1.4%',d.ibs),('both',d.cur+d.ibs)):
    eq=s.cumsum(); yrs=s.groupby(s.index.year).sum()
    print(f'{nm:<14} %/yr {s.sum()/10.9:.1f}  %/wk {s.sum()/10.9/52:.3f}  maxDD {(eq.cummax()-eq).max():.1f}%  worst day {s.min():.2f}%  losing years {(yrs<0).sum()}  by year',yrs.round(1).to_dict())
