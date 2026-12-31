"""build per-day minute matrices (New York wall time) -> npz.  gold: day runs 18:00 prev..17:00"""
import glob, zipfile, io, numpy as np, pandas as pd
X='ext/'; O=''
def ffmat(df, name, shift_h):
    """df index: naive NY time; o,h,l,c (+spr). matrix [day, minute] minute0 = 18:00 prev day if shift"""
    t=df.index+pd.Timedelta(hours=shift_h); day=t.normalize(); mi=(t.hour*60+t.minute).values
    days=np.array(sorted(set(day[day.dayofweek<5]))); ix=pd.Series(np.arange(len(days)),index=pd.DatetimeIndex(days)).reindex(day).values
    ok=~np.isnan(ix); ix=ix[ok].astype(int); mi=mi[ok]
    out={c:np.full((len(days),1440),np.nan) for c in df.columns}
    for c in df.columns: out[c][ix,mi]=df[c].values[ok]
    np.savez(O+name+'.npz',days=pd.DatetimeIndex(days).strftime('%Y-%m-%d').values.astype('U10'),**out)
    print(name,len(days),days[0],days[-1])
n=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(X+'nas/nasdaq100/nas100-m1/*/*.parquet'))]).sort_index()
n=n[~n.index.duplicated()][['open','high','low','close']]; n.columns=list('ohlc')
ffmat(n,'nas',6)
def side(s):
    d=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(X+f'gold2/xauusd/m1/{s}/*/*.csv'))])
    d.index=pd.to_datetime(d.iloc[:,0],unit='ms',utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)
    d=d[['open','high','low','close']]; d.columns=list('ohlc'); return d[~d.index.duplicated()].sort_index()
b,a=side('bid'),side('ask'); spr=(a.c-b.c).reindex(b.index)
print('gold spread by year',spr.groupby(b.index.year).median().round(3).to_dict())
g=b.copy()
e=[]
for z in ('XAUUSD_M1_2020-2022.zip','XAUUSD_M1_2023-2026.zip'):
    zf=zipfile.ZipFile(X+'gold/'+z)
    for m in zf.namelist(): 
        if m.endswith('.csv'): e.append(pd.read_csv(io.BytesIO(zf.read(m))))
e=pd.concat(e); e.index=pd.DatetimeIndex(pd.to_datetime(e.iloc[:,0],utc=True)).tz_convert('America/New_York').tz_localize(None)
e=e[['open','high','low','close']]; e.columns=list('ohlc'); e=e[~e.index.duplicated()].sort_index()
j=g.join(e,rsuffix='2',how='inner'); d=(j.c-j.c2)
print('two gold sources: abs diff median by year',d.abs().groupby(j.index.year).median().round(3).to_dict(),'corr of 1m returns',{y:round(k.c.diff().corr(k.c2.diff()),3) for y,k in j.groupby(j.index.year)})
g['s']=spr; last=g.index[-1]; x=e[e.index>last].copy(); x['s']=np.nan
g=pd.concat([g,x]); ffmat(g,'gold',6)
print(g.tail(2)); print('zero range share',((g.h==g.l).groupby(g.index.year).mean()).round(3).to_dict())
# drop flat filler bars (closed market)
