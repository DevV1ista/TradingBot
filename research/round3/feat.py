"""Round 3: do volume, VWAP, implied volatility (VXN) and news days improve the frozen NASDAQ rule?
Hypotheses and tercile tests were fixed before looking at any result."""
import sys,glob; sys.path.insert(0,'..')
from fin import *; import pandas as pd
M=Cur('nas'); s=cands(M,1)['ENS r15+m10+m11']; r,x=run(M,s,.35*M.atr,.40*M.atr,T(15,59)); em,sd,px=s; n=M.n; f=np.isfinite(r); dec=em-1
D=pd.DatetimeIndex(M.days)
F={}
# ---- VXN (daily close, known before the day)
v=pd.concat(pd.read_csv(p) for p in sorted(glob.glob('../ext/nas/qqq/daily/*/*.csv'))); v.index=pd.DatetimeIndex(v.date); vx=v.vxn.reindex(D).ffill()
pv=vx.shift(1).values; F['vxn_level']=pv; F['vxn_chg1']=(vx.shift(1)/vx.shift(2)-1).values; F['vxn_vs_20d']=(vx.shift(1)/vx.shift(1).rolling(20).mean()).values
real=pd.Series(M.atr/M.pc*np.sqrt(252)*100,index=D); F['vxn_minus_realized']=pv-real.values
# ---- news: size of the 08:30 minute relative to ATR, FOMC days
F['news0830']=(np.nanmax(M.h[:,T(8,30):T(8,35)],1)-np.nanmin(M.l[:,T(8,30):T(8,35)],1))/M.atr
fomc='''2016-01-27 2016-03-16 2016-04-27 2016-06-15 2016-07-27 2016-09-21 2016-11-02 2016-12-14 2017-02-01 2017-03-15 2017-05-03 2017-06-14 2017-07-26 2017-09-20 2017-11-01 2017-12-13
2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19 2019-01-30 2019-03-20 2019-05-01 2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11
2020-01-29 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16 2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09'''.split()
isf=np.isin(M.days,fomc)
P=[('2016-22',M.y<=2022),('2023-24',(M.y>=2023)&(M.y<=2024)),('2025-26',M.y>=2025)]
def cell(k):
    z=st(r[k&f]); return f"{z['n']:4d} {z['wr']:3.0f}% {z['avg']:+.3f}"
print('ALL trades          ',' | '.join(cell(m) for _,m in P))
print('FOMC days           ',' | '.join(cell(m&isf) for _,m in P)); print('other days          ',' | '.join(cell(m&~isf) for _,m in P))
def terc(name,val,base=f):
    ok=base&np.isfinite(val); q=np.nanquantile(val[ok&(M.y<=2022)] if (ok&(M.y<=2022)).sum()>60 else val[ok],[1/3,2/3])   # cut points from training years only
    for lab,k in (('low ',val<=q[0]),('mid ',(val>q[0])&(val<=q[1])),('high',val>q[1])):
        print(f'{name:<20}{lab}',' | '.join(cell(m&k&ok) for _,m in P))
for k,v_ in F.items(): terc(k,v_)
# ---- volume block (NQ futures, Aug 2024 - Nov 2026)
q=pd.read_csv('../ext/v_BARS/NQ/1min/NQ_1min_20240804_20261223_4.csv.gz',comment='#',parse_dates=['datetime'],index_col='datetime')
t=q.index+pd.Timedelta(hours=6); di=pd.Series(np.arange(n),index=D).reindex(t.normalize()).values; mi=(t.hour*60+t.minute).values; ok=~np.isnan(di)
V=np.full((n,1440),np.nan); C=np.full((n,1440),np.nan); V[di[ok].astype(int),mi[ok]]=q.volume.values[ok]; C[di[ok].astype(int),mi[ok]]=q.close.values[ok]
has=np.isfinite(V[:,T(9,30):T(12)]).mean(1)>.9; print('\nvolume days',has.sum(),M.days[has][0],M.days[has][-1],'signal trades',(has&f).sum())
V0=np.nan_to_num(V); a=T(9,30); cumv=np.cumsum(V0[:,a:],1); pvw=np.nancumsum(np.nan_to_num(C[:,a:])*V0[:,a:],1)/np.maximum(cumv,1)
G={k:np.full(n,np.nan) for k in('relvol_day','relvol_15m','vwap_side','vwap_dist','vol_trend')}
idx=np.where(has)[0]
for i in np.where(has&f)[0]:
    d=dec[i]; prev=idx[idx<i][-20:]
    if len(prev)<15 or d-a<5: 
        if len(prev)>=15 and d-a<5:
            pass
        continue
    j=d-a-1
    G['relvol_day'][i]=cumv[i,j]/np.mean(cumv[prev,j])
    G['relvol_15m'][i]=V0[i,d-15:d].sum()/np.mean(V0[prev,d-15:d].sum(1))
    G['vwap_dist'][i]=sd[i]*(C[i,d-1]-pvw[i,j])/M.atr[i]; G['vwap_side'][i]=np.sign(G['vwap_dist'][i])
    G['vol_trend'][i]=V0[i,d-15:d].sum()/max(1,V0[i,max(a,d-60):d-15].sum())*3 if d-a>=30 else np.nan
h1=has&(M.days<'2025-10-01'); h2=has&(M.days>='2025-10-01'); P=[('Aug24-Sep25',h1),('Oct25-Nov26',h2),('both',has)]
k0=f&np.isfinite(G['relvol_day']); print('ALL with volume     ',' | '.join(cell(m&k0) for _,m in P))
for k,v_ in G.items():
    if k=='vwap_side':
        for lab,kk in(('with   ',v_>0),('against',v_<0)): print(f'{k:<17}{lab}',' | '.join(cell(m&kk&f) for _,m in P))
    else:
        okk=f&np.isfinite(v_); qq=np.nanquantile(v_[okk],[1/3,2/3])
        for lab,kk in (('low ',v_<=qq[0]),('mid ',(v_>qq[0])&(v_<=qq[1])),('high',v_>qq[1])): print(f'{k:<20}{lab}',' | '.join(cell(m&kk&okk) for _,m in P))
np.savez('feat.npz',r=r,**F,**G,has=has,fomc=isf)
