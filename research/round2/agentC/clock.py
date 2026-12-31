"""per-day empirical clock of the HistData files: correlate 1-min returns with the validated nas.npz (UTC) at offsets +4h/+5h/+6h"""
import numpy as np, pandas as pd, warnings, sys; warnings.filterwarnings('ignore')
sys.path.insert(0,'/home/claude/lab/agentC'); import build0 as B
z=np.load('/home/claude/lab/nas.npz'); days=pd.DatetimeIndex(z['days']); c=z['c']
i,m=np.where(np.isfinite(c)); t=days[i]-pd.Timedelta(hours=6)+pd.to_timedelta(m,unit='m')
t=pd.DatetimeIndex(t).tz_localize('America/New_York',ambiguous='NaT',nonexistent='NaT'); ok=~t.isna()
ref=pd.Series(c[i,m][ok],index=t[ok].tz_convert('UTC').tz_localize(None)).sort_index(); ref=ref[~ref.index.duplicated()]
rr=np.log(ref).diff(); rr[(ref.index.to_series().diff()!=pd.Timedelta(minutes=1)).values]=np.nan
res={}
for sym in ('NSXUSD','SPXUSD','GRXEUR'):
    d=B.raw(sym); r=np.log(d.c).diff(); r[(d.index.to_series().diff()!=pd.Timedelta(minutes=1)).values]=np.nan
    day=d.index.normalize(); out={}
    for off in (4,5,6):
        x=rr.reindex(d.index+pd.Timedelta(hours=off)).values; df=pd.DataFrame({'a':r.values,'b':x,'d':day}).dropna()
        g=df.groupby('d'); out[off]=g.apply(lambda k: k.a.corr(k.b) if len(k)>200 else np.nan)
    o=pd.DataFrame(out); best=o.fillna(-9).idxmax(axis=1).astype(float); best[o.max(axis=1).isna()]=np.nan
    res[sym]=best; o['best']=best
    b=best.dropna(); ch=b[b!=b.shift()]
    print(sym,'days decided',len(b),'median best corr %.2f'%o[[4,5,6]].max(axis=1).median(),'counts',b.value_counts().to_dict())
    print(' regime changes:',[(str(k.date()),int(v)) for k,v in ch.items()])
    o.to_pickle(f'/home/claude/lab/agentC/clock_{sym}.pkl')
