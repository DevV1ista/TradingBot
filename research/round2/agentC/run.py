import sys; sys.path.insert(0,'/home/claude/lab'); sys.path.insert(0,'/home/claude/lab/agentC')
import numpy as np, pandas as pd, pickle, io, contextlib
from eng import Cur, run, st, T
import mk, rule
PS=((2016,2018),(2019,2020),(2021,2022),(2023,2024),(2025,2026),(2016,2026))
def line(y,r):
    out=[]
    for a,b in PS:
        p=st(r[(y>=a)&(y<=b)]); out.append(f"{p['n']:4d} {p['wr']:4.1f}% {p['avg']:+.3f}R pf{p['pf']:.2f} t{p['t']:+.2f}")
    return ' | '.join(out)
if __name__=='__main__': print('periods: '+' | '.join(f'{a}-{b}' for a,b in PS)); 0 and print('cells: trades, win rate, avg R, profit factor, t-stat\n')
res={}
def dax_parts(fill=5,hist=False):
    lev=lambda z: np.nanmedian(z['c'],1)
    okd=lambda z: (np.nanmax(z['h'],1)/np.nanmin(z['l'],1)<1.3)
    A=mk.MktX('dax',hi='2020-06-14',fill=fill,daymask=lambda z:(lev(z)>6000)&okd(z),verbose=False)
    B=mk.MktX('dax',lo='2020-06-01',hi='2023-12-10',fill=fill,daymask=lambda z:(lev(z)<6000)&okd(z),verbose=False)
    C=mk.MktX('dax',lo='2023-11-20',fill=fill,daymask=lambda z:(lev(z)>6000)&okd(z),verbose=False)
    if not hist:
        C.cur(verbose=False); A.cur(C.ratio,verbose=False)
    B.cost=np.full(B.n,1.5*1.1); B.slip=B.slip_hist*1.1
    return A,B,C
def go(name,delay=1,fill=5,hist=False):
    """returns DataFrame per day: r, side, em"""
    if name=='nas':
        with contextlib.redirect_stdout(io.StringIO()): M=Cur('nas')
        r,sig,src,x=rule.trade(M,delay); return pd.DataFrame({'r':r,'sd':sig[1],'em':sig[0],'src':src,'atr':M.atr,'px':M.dc},index=pd.DatetimeIndex(M.days))
    if name=='gold':
        with contextlib.redirect_stdout(io.StringIO()): M=Cur('gold')
        r,sig,src,x=rule.trade(M,delay); return pd.DataFrame({'r':r,'sd':sig[1],'em':sig[0],'src':src,'atr':M.atr,'px':M.dc},index=pd.DatetimeIndex(M.days))
    if name in('spx','nsxh'):
        M=mk.MktX(name,fill=fill,verbose=False)
        if not hist: M.cur(verbose=False)
        r,sig,src,x=rule.trade(M,delay); return pd.DataFrame({'r':r,'sd':sig[1],'em':sig[0],'src':src,'atr':M.atr,'px':M.dc,'cost':M.cost,'slip':M.slip},index=pd.DatetimeIndex(M.days))
    if name in('dax','stoxx','grx'):
        A,B,C=dax_parts(fill,hist); fr=[]
        for seg,M in (('dax',A),('stoxx',B),('dax',C)):
            r,sig,src,x=rule.trade(M,delay,rule.DE,rule.DEEND); fr.append(pd.DataFrame({'r':r,'sd':sig[1],'em':sig[0],'src':src,'atr':M.atr,'px':M.dc,'cost':M.cost,'slip':M.slip,'seg':seg},index=pd.DatetimeIndex(M.days)))
        d=pd.concat(fr); d=d[~d.index.duplicated()].sort_index()
        return d if name=='grx' else d[d.seg==name]
def Y(d): return d.index.year.values
def main():
    global res
    for nm in (("nas","spx","dax","stoxx","grx","gold") ):
        d=go(nm); d=d[d.index>='2016-01-01']; res[nm]=d
        print(f'{nm:<6} days {len(d)} {d.index[0].date()}..{d.index[-1].date()}  days/yr',d.groupby(d.index.year).size().to_dict())
        if 'cost' in d: 
            k=d.index.year==2026 if nm!='stoxx' else d.index.year==2022
            print(f'       cost model at the end of sample: round trip {d.cost[k].median():.2f} pts, slip/order {d.slip[k].median():.2f} pts, ATR {d.atr[k].median():.1f} pts, SL {0.2*d.atr[k].median():.1f} TP {0.16*d.atr[k].median():.1f} pts, price {d.px[k].median():.0f}')
    print()
    for nm in res: print(f'{nm:<6}',line(Y(res[nm]),res[nm].r.values))
    print('\nby signal source, all years (0=RSI15, 1=10:00 momentum, 2=11:00 open-move+trend)')
    for nm in res:
        d=res[nm]; print(f'{nm:<6}',' | '.join(f"src{s}: n{st(d.r.values[d.src.values==s])['n']} wr{st(d.r.values[d.src.values==s])['wr']:.1f} avg{st(d.r.values[d.src.values==s])['avg']:+.3f}" for s in (0,1,2)),'| long avg %+.3f short avg %+.3f'%(d.r[d.sd>0].mean(),d.r[d.sd<0].mean()))
    print('\nentry delay sensitivity (all years): delay 0/1/2/3 minutes')
    for nm in ('nas','spx','dax','stoxx','gold'):
        out=[]
        for dl in (0,1,2,3):
            d=go(nm,dl); d=d[d.index>='2016-01-01']; p=st(d.r.values); out.append(f"d{dl}: n{p['n']} wr{p['wr']:.1f}% {p['avg']:+.3f}R pf{p['pf']:.2f} t{p['t']:+.2f}")
        print(f'{nm:<6}',' | '.join(out))
    print('\nsensitivity to data/cost handling (all years, delay 1)')
    for nm in ('spx','dax','stoxx'):
        for lab,kw in (('no gap fill',dict(fill=0)),('historical point costs (floor/0.008% of price) instead of 2026 cost/ATR',dict(hist=True)),('zero-cost check',None)):
            if kw is None:
                # gross: add back costs approx -> rerun with tiny cost
                import eng
                continue
            d=go(nm,1,**kw); d=d[d.index>='2016-01-01']; print(f'{nm:<6} {lab:<75}',line(Y(d),d.r.values))
    pickle.dump(res,open('/home/claude/lab/agentC/res.pkl','wb'))
if __name__=='__main__': main()
