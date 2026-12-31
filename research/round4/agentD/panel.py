# builds unified daily panel + flattened CFD minute path. Reads downloaded files as data only.
import numpy as np, pandas as pd
X='/home/claude/lab/agentD/'
def T(h,m=0): return (h*60+m+360)%1440
nd=pd.read_csv(X+'ext/cy/data/processed/ndx_daily.csv')[['date','close','open','high','low']]
q=pd.read_csv(X+'ext/kag/ETFs/qqq.us.txt').rename(columns=str.lower)[['date','open','high','low','close']]
bad=(q.high<q[['open','close']].max(1)-1e-9)|(q.low>q[['open','close']].min(1)+1e-9); print('QQQ rows',len(q),'OHLC-inconsistent',bad.sum())
m=nd.merge(q,on='date',how='left',suffixes=('','_q'))
m['rq']=m.close_q.pct_change(); m['rn']=m.close.pct_change()
k=(m.date>='1999-03-11')&(m.date<='2015-12-31')&m.close_q.notna()
print('QQQ vs NDX 1999-2015: days',k.sum(),'missing QQQ days',((m.date>='1999-03-11')&(m.date<='2015-12-31')&m.close_q.isna()).sum(),'corr',m.rq[k].corr(m.rn[k]),'max abs diff',(m.rq[k]-m.rn[k]).abs().max(),'std diff',(m.rq[k]-m.rn[k]).std())
print((m.rq[k]-m.rn[k]).abs().sort_values().tail(5).to_frame().join(m.date))
z=np.load('/home/claude/lab/nas.npz'); days=z['days'].astype(str); o,h,l,c=(z[x].astype(np.float64) for x in 'ohlc')
fo=o.reshape(-1); fh=h.reshape(-1); fl=l.reshape(-1); fc=c.reshape(-1)
# forward-filled close for pricing gaps
ff=fc.copy(); idx=np.where(np.isfinite(ff),np.arange(len(ff)),0); np.maximum.accumulate(idx,out=idx); ff=ff[idx]
row={d:i for i,d in enumerate(days)}
nd=nd[nd.date<='2026-11-27'].reset_index(drop=True); n=len(nd)
C=nd.close.values.copy(); O=np.full(n,np.nan); H=np.full(n,np.nan); L=np.full(n,np.nan); mi=np.full(n,-1,np.int64); mo=np.full(n,-1,np.int64); src=np.zeros(n,np.int8)
qq=q.set_index('date')
miss=[]
for i,d in enumerate(nd.date.values):
    if d>='2016-01-04':
        if d not in row: miss.append(d); continue
        r=row[d]; a=r*1440+T(9,30); b=r*1440+T(15,51)
        px=fo[b] if np.isfinite(fo[b]) else ff[b-1]
        op=fo[a] if np.isfinite(fo[a]) else ff[a-1]
        C[i]=px; O[i]=op; H[i]=np.nanmax(np.r_[fh[a:b],op,px]); L[i]=np.nanmin(np.r_[fl[a:b],op,px]); mi[i]=b; mo[i]=a+1; src[i]=2
    elif d in qq.index and d<'2016-01-01':
        x=qq.loc[d]; C[i]=x.close; O[i]=x.open; H[i]=x.high; L[i]=x.low; src[i]=1
# chain segments into one continuous level series (CFD unscaled)
ndc=nd.close.values; i1=np.where(src==1)[0]; a1,b1=i1[0],i1[-1]
f1=ndc[b1]/C[b1]
gap=np.where((src==0)&(np.arange(n)>a1))[0]
for i in gap: C[i]=C[i-1]*ndc[i]/ndc[i-1]; O[i]=H[i]=L[i]=C[i]; src[i]=1
s1=(src==1)
for a in (C,O,H,L): a[s1]*=f1
f0=C[a1]/ndc[a1]; C[:a1]*=f0
print('scale QQQ->index',f1,'pre-1999 factor',f0,'patched QQQ-missing days',len(gap))
print('2016+ NDX days missing in CFD raw:',miss)
# overnight gap for src1 must come from QQQ itself (adjusted): gap_t = open_q_t/close_q_{t-1}
gq=(qq.open/qq.close.shift(1)).reindex(nd.date).values
vix=pd.read_csv(X+'ext/vix/data/vix-daily.csv').rename(columns=str.lower).set_index('date').close.reindex(nd.date).ffill().values
dt=pd.to_datetime(nd.date)
np.savez(X+'panel.npz',date=np.array(list(nd.date.values),dtype='U10'),C=C,O=O,H=H,L=L,mi=mi,mo=mo,src=src,gq=gq,vix=vix,ndxc=nd.close.values,fo=fo,fh=fh,fl=fl,ff=ff)
k2=src==2; print('2016+ days',k2.sum(),'15:51px vs NDX close: mean',np.mean(C[k2]/nd.close.values[k2]-1),'std',np.std(C[k2]/nd.close.values[k2]-1))
print('coverage: close-only',(src==0).sum(),nd.date[src==0].min(),nd.date[src==0].max(),'| QQQ ohlc',(src==1).sum(),'| CFD',(src==2).sum())
print('src0 after 1999-03:',nd.date[(src==0)&(nd.date>'1999-03-10')].tolist()[:20])
