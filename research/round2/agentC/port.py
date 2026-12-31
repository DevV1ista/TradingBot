import sys; sys.path.insert(0,'/home/claude/lab'); sys.path.insert(0,'/home/claude/lab/agentC')
import numpy as np, pandas as pd, pickle, io, contextlib
from eng import Cur, st, T
import mk, rule, run as RUN
res=pickle.load(open('/home/claude/lab/agentC/res.pkl','rb'))
# gross check (no cost, no slippage)
print('\nGROSS (zero cost, zero slippage), delay 1, all years 2016-2026')
with contextlib.redirect_stdout(io.StringIO()): N=Cur('nas'); G=Cur('gold')
S=mk.MktX('spx',verbose=False); A,B,C=RUN.dax_parts()
def gross(Ms,p=rule.US,end=rule.USEND):
    rs=[]
    for M in Ms:
        M.cost=np.zeros(M.n); M.slip=np.zeros(M.n); r,_,_,_=rule.trade(M,1,p,end); rs.append(r[M.y>=2016])
    return st(np.concatenate(rs))
for nm,p in (('nas',gross([N])),('spx',gross([S])),('dax',gross([A,C],rule.DE,rule.DEEND)),('stoxx',gross([B],rule.DE,rule.DEEND)),('gold',gross([G]))):
    print(f"{nm:<6} n{p['n']} wr{p['wr']:.1f}% {p['avg']:+.3f}R pf{p['pf']:.2f} t{p['t']:+.2f}")
print('\nRELATION TO NASDAQ (common calendar days)')
n=res['nas']
for nm in ('spx','dax','stoxx','gold'):
    d=res[nm]; j=n.join(d,rsuffix='2',how='inner'); both=j.r.notna()&j.r2.notna(); same=both&(j.sd==j.sd2)
    r0=j.r.fillna(0); r20=j.r2.fillna(0)
    print(f"{nm:<6} common days {len(j)} | NAS trades {j.r.notna().sum()} {nm} trades {j.r2.notna().sum()} both {both.sum()} | same direction {same.sum()} = {100*same.sum()/max(1,both.sum()):.0f}% of both-days, {100*same.sum()/max(1,j.r2.notna().sum()):.0f}% of {nm} trades | same dir AND same entry minute {(same&(j.em==j.em2)).sum()} | corr of daily R (no trade=0) {r0.corr(r20):+.2f}, on both-days {j.r[both].corr(j.r2[both]):+.2f}, on same-direction days {j.r[same].corr(j.r2[same]):+.2f} | both win {(same&(j.r>0)&(j.r2>0)).sum()} both lose {(same&(j.r<=0)&(j.r2<=0)).sum()} mixed {(same&((j.r>0)!=(j.r2>0))).sum()}")
print('\nPORTFOLIO, 0.5 % risk per trade, additive (no compounding), common span')
def pf(names,mode='indep',lo='2016-01-04',hi='2026-11-13'):
    fr={}
    for k in names:
        d=res[k]; d=d[(d.index>=lo)&(d.index<=hi)]; fr[k]=d
    idx=sorted(set().union(*[set(d.index) for d in fr.values()])); idx=pd.DatetimeIndex(idx)
    R=pd.DataFrame({k:fr[k].r.reindex(idx) for k in names}); SD=pd.DataFrame({k:fr[k].sd.reindex(idx) for k in names}).where(R.notna())
    EM=pd.DataFrame({k:(fr[k].em-(360 if k in('dax','grx','stoxx') else 0)).reindex(idx) for k in names}).where(R.notna())
    W=R.notna()*0.5
    if mode!='indep':
        for sgn in (1,-1):
            m=(SD==sgn); cnt=m.sum(1)
            if mode=='split': W=W.where(~m,0.5/cnt.clip(lower=1),axis=0) if False else W.mask(m,(0.5/cnt.clip(lower=1)).values[:,None]*np.ones((1,len(names))))
            else:   # causal: full risk for the first same-direction entry of the day, half risk for later ones; simultaneous entries half each
                first=EM.where(m).min(1); nfirst=(EM.where(m).eq(first,axis=0)).sum(1)
                later=m&EM.gt(first,axis=0); tie=m&EM.eq(first,axis=0)&(nfirst.values[:,None]>1)
                W=W.mask(later|tie,0.25)
    pct=(R.fillna(0)*W).sum(1); weeks=((idx[-1]-idx[0]).days+1)/7; eq=pct.cumsum(); dd=(eq-eq.cummax()).min()
    wk=pct.groupby([idx.isocalendar().year.values,idx.isocalendar().week.values]).sum()
    ntr=R.notna().sum().sum(); totR=R.sum().sum()
    yr=pct.groupby(idx.year).sum()
    return dict(trades=ntr,tr_wk=ntr/weeks,R_wk=totR/weeks,pct_wk=pct.sum()/weeks,tot=pct.sum(),maxdd=dd,worst_day=pct.min(),worst_wk=wk.min(),neg_years=int((yr<0).sum()),t_wk=wk.mean()/wk.std()*len(wk)**.5,risk_wk=(W*R.notna()).sum().sum()/weeks)
rows=[]
for names in (['nas'],['nas','spx'],['nas','dax'],['nas','spx','dax'],['nas','spx','dax','gold'],['spx'],['dax']):
    for mode in (('indep',) if len(names)==1 else ('indep','split','causal')):
        p=pf(names,mode); rows.append(dict(portfolio='+'.join(names),risk={'indep':'0.5% each','split':'same-dir share 0.5% (ideal)','causal':'same-dir: later/tied entries 0.25%'}[mode],**p))
d=pd.DataFrame(rows); pd.set_option('display.width',250)
print(d.round(3).to_string(index=False))
print('\nNote R_wk = sum of trade R / weeks (independent of sizing); pct_wk uses the sizing column; maxdd, worst_day, worst_wk in % of account.')
# per-period for portfolio nas vs nas+spx
print('\nper-period % per week (0.5% each):')
for names in (['nas'],['nas','spx'],['nas','dax'],['nas','spx','dax']):
    print('+'.join(names).ljust(14),' | '.join(f"{a}-{b}: {pf(names,'indep',f'{a}-01-01',f'{b}-12-31' if b<2026 else '2026-11-13')['pct_wk']:+.3f}" for a,b in RUN.PS))
