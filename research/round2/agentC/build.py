"""per-day matrices from raw HistData zips (github.com/david-one69/dati-storici).
Clock (verified per day in clock.py against nas.npz): files up to 2018 = New York wall time; from 2019 = London wall time minus 5 h."""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0,'/home/claude/lab/agentC'); import build0 as B
O='/home/claude/lab/agentC/'
def to_utc(d):
    a=d[d.index.year<2019]; b=d[d.index.year>=2019]
    ta=a.index.tz_localize('America/New_York',ambiguous='NaT',nonexistent='NaT')
    tb=(b.index+pd.Timedelta(hours=5)).tz_localize('Europe/London',ambiguous='NaT',nonexistent='NaT')
    a=a[~ta.isna()]; a.index=ta[~ta.isna()].tz_convert('UTC'); b=b[~tb.isna()]; b.index=tb[~tb.isna()].tz_convert('UTC')
    d=pd.concat([a,b]); return d[~d.index.duplicated()].sort_index()
def ffmat(df, name, shift_h):
    t=df.index+pd.Timedelta(hours=shift_h); day=t.normalize(); mi=(t.hour*60+t.minute).values
    days=np.array(sorted(set(day[day.dayofweek<5]))); ix=pd.Series(np.arange(len(days)),index=pd.DatetimeIndex(days)).reindex(day).values
    ok=~np.isnan(ix); ix=ix[ok].astype(int); mi=mi[ok]
    out={c:np.full((len(days),1440),np.nan) for c in df.columns}
    for c in df.columns: out[c][ix,mi]=df[c].values[ok]
    np.savez(O+name+'.npz',days=pd.DatetimeIndex(days).strftime('%Y-%m-%d').values.astype('U10'),**out)
    print(name,len(days),days[0],days[-1])
for sym,name,tz in (('SPXUSD','spx','America/New_York'),('NSXUSD','nsxh','America/New_York'),('GRXEUR','dax','Europe/Berlin')):
    d=to_utc(B.raw(sym)); d=d[d.index>='2015-10-01']
    d.index=d.index.tz_convert(tz).tz_localize(None); d=d[~d.index.duplicated()]
    ffmat(d,name,6)
