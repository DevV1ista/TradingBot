import numpy as np, pandas as pd
X='/home/claude/lab/agentD/'
nd=pd.read_csv(X+'ext/cy/data/processed/ndx_daily.csv')[['date','close']]
q=pd.read_csv(X+'ext/kag/ETFs/qqq.us.txt').rename(columns=str.lower)[['date','open','close']]
b=pd.read_csv(X+'ext/lucasking0109_QQQ_daily_data_w-_pcr/data/raw/QQQ Daily Price 2000-2025-06 with Volume.csv').iloc[:,:2]; b.columns=['date','bb']; b=b.sort_values('date')
m=nd.merge(q,on='date',suffixes=('','_q')).merge(b,on='date')
for c in ('close','close_q','bb'): m['r_'+c]=m[c].pct_change()
m['y']=m.date.str[:4]
g=m.groupby('y').apply(lambda g:pd.Series({'n':len(g),'sd_ndx_stooqQ':(g.r_close-g.r_close_q).std(),'sd_ndx_bb':(g.r_close-g.r_bb).std(),'sd_q_bb':(g.r_close_q-g.r_bb).std(),'max_q_bb':(g.r_close_q-g.r_bb).abs().max(),'max_ndx_bb':(g.r_close-g.r_bb).abs().max()}))
print(g.round(4).to_string())
print(m[(m.date>='2000-01-03')&(m.date<='2000-01-12')].to_string())
