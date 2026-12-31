from rules import *
F={ 'ibs':lambda w: run(build(ibs<.2,'up',one),5,nowk=w),
    'ondown':lambda w: run((ret<0).astype(int),3,mode=1,nowk=w),
    'prefomc':lambda w: run(pre.astype(int),3,nowk=w)}
start={'ibs':'1999-03-10','ondown':'1999-03-10','prefomc':'1994-01-03'}
bh_ret=np.nan_to_num(ret)-FIN*np.r_[0,nights[:-1]]     # long index CFD, financing charged, no stop
def dd(x): e=np.cumsum(x); return (e-np.maximum.accumulate(np.r_[0,e])[1:]).min()
def tab(name,res,w,rows):
    day,inpos,tr=res; k0=date>=start[name]; f=safe(day[k0]); 
    L=min(.03/abs(bh_ret[k0].min()),.08/abs(dd(bh_ret[k0])))
    print(f'\n=== {name} {"no-weekend" if w else "weekend allowed"} | history from {start[name]} | safe risk per trade (1R) = {f:.2f}% of account (worst day {day[k0].min():.2f}R, maxDD {dd(day[k0]):.2f}R) | B&H safe leverage {L:.3f}x')
    print('period      trades  win%   avgR    PF   t    R/yr  %/yr  %/wk  maxDD%  worstday%  TiM%  hold(d) stop%  | B&H %/yr (same-history safe lev) excess  corr(B&H)')
    for lab,a,b in rows:
        k=pm(a,b)&k0
        if k.sum()<20: continue
        s=stats((np.where(k0,day,0),inpos,tr[date[tr[:,1].astype(int)]>=start[name]]),a,b)
        if s['n']<3: print(lab,'n',s['n']); continue
        ny=k.sum()/252; py=f*day[k].sum()/ny; bhy=100*L*bh_ret[k].sum()/ny
        print(f"{lab:10s} {s['n']:6d} {s['wr']:5.1f} {s['avgR']:+.3f} {s['pf']:5.2f} {s['t']:+5.2f} {day[k].sum()/ny:+6.2f} {py:+5.2f} {py/52:+.3f} {f*dd(day[k]):6.2f} {f*day[k].min():8.2f}  {100*inpos[k].mean():5.1f} {s['hold']:5.2f} {s['stopped']:5.1f}  | {bhy:+6.2f} {py-bhy:+6.2f}  {np.corrcoef(day[k],bh_ret[k])[0,1]:+.2f}")
    return f
rows=[('design',1986,2012),('valid',2013,2020),('HOLDOUT',2021,2026),('2016-26',2016,2026),('all',1986,2026)]+[(str(y),y,y) for y in range(2016,2027)]
D={}
for nm in F:
    for w in (False,True):
        r=F[nm](w); f=tab(nm,r,w,rows); D[(nm,w)]=(np.where(date>=start[nm],r[0],0),f)
        pd.DataFrame({'date':date,'pnl_R':np.round(D[(nm,w)][0],5)}).to_csv(X+f'final_{nm}{"_noWE" if w else ""}.csv',index=False)
print('\n=== B&H unlevered index CFD (financing 0.02%/night): %/yr and maxDD by period')
for lab,a,b in rows[:5]:
    k=pm(a,b)&(date>='1999-03-10'); print(lab,'%+.1f%%/yr  maxDD %.1f%%  worst day %.1f%%  (price-only return %+.1f%%/yr)'%(100*bh_ret[k].sum()/(k.sum()/252),100*dd(bh_ret[k]),100*bh_ret[k].min(),100*np.nan_to_num(ret)[k].sum()/(k.sum()/252)))
k=pm(2016,2026); L=min(.03/abs(bh_ret[k].min()),.08/abs(dd(bh_ret[k]))); print('B&H sized on 2016-2026 only: lev %.3f -> %+.2f%%/yr'%(L,100*L*bh_ret[k].sum()/(k.sum()/252)))
print('\n=== correlations of daily P&L (1999-03..2026-11) and equal-risk combination (noWE variants)')
k0=date>='1999-03-10'; M=np.c_[[D[(nm,True)][0][k0] for nm in F]].T; print(pd.DataFrame(M,columns=list(F)).corr().round(2).to_string())
for combo in (('ibs','ondown','prefomc'),('ibs','prefomc'),('ibs','ondown')):
    for w in (True,False):
        c=sum(D[(nm,w)][0] for nm in combo); f=safe(c[k0]); out=f'combo {"+".join(combo)} {"noWE" if w else "WE"}: safe 1R={f:.2f}%'
        for lab,a,b in rows[:5]:
            k=pm(a,b)&k0; ny=k.sum()/252; out+=f' | {lab} {f*c[k].sum()/ny:+.2f}%/yr dd {f*dd(c[k]):.1f}%'
        print(out)
        if combo==('ibs','ondown','prefomc'): print('   by year %/yr:',' '.join(f'{y}:{f*c[yr==y].sum():+.1f}' for y in range(2016,2027)),'| corr to B&H %.2f'%np.corrcoef(c[k0],bh_ret[k0])[0,1])
