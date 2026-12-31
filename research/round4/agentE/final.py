from cand import *
M=load(); n=M.n; z=lambda r:np.nan_to_num(r)
PS=((2016,2018,'2016-18'),(2019,2020,'2019-20'),(2021,2022,'2021-22'),(2023,2024,'2023-24'),(2025,2025,'2025'),(2026,2026,'2026'),(2016,2026,'all'))
D=pd.DatetimeIndex(M.days); weeks=(D[-1]-D[0]).days/7; print('weeks %.1f'%weeks)
def wk(k): return (D[k][-1]-D[k][0]).days/7
def table(r,nm):
    print(f'\n##### {nm}')
    print('period    trades  win%   avgR    PF     t   trades/wk  R/wk   maxDD  lose-streak')
    for a,b,lab in PS:
        k=(M.y>=a)&(M.y<=b); s=st(r[k]); w=wk(k)
        print(f"{lab:<9} {s['n']:5d}  {s['wr']:4.1f}  {s['avg']:+.3f}  {s['pf']:.2f}  {s['t']:+.2f}   {s['n']/w:5.2f}   {np.nansum(r[k])/w:+.3f}  {dd(r[k]):5.1f}   {streak(r[k])}")
    print('per-year R: '+'  '.join(f'{y}:{np.nansum(r[M.y==y]):+.1f}' for y in range(2016,2027)))
r0=current(M)[0]; table(r0,'CURRENT rule')
R={'retp':retp,'trend':trend}
out={}
for nm,f in R.items():
    r=f(M,1)[0]; out[nm]=r; table(r,nm.upper()+' (delay 1)')
    print('entry-delay sensitivity (all years / 2025-26):')
    for d in (0,1,2,3):
        q=f(M,d)[0]; s=st(q); h=st(q[M.y>=2025]); print(f"  delay {d}: n{s['n']} win {s['wr']:.1f}% avg {s['avg']:+.3f} R/wk {np.nansum(q)/weeks:+.3f} t{s['t']:+.2f} | 2025-26 n{h['n']} win {h['wr']:.1f}% avg {h['avg']:+.3f}")
print('\n##### correlation and combination (each at 1R risk)')
def comb(r,lab):
    r=z(r); yrs=[r[M.y==y].sum() for y in range(2016,2027)]
    print(f'{lab:<24} R/wk {r.sum()/weeks:+.3f}  maxDD {dd(r):5.1f}  worst day {r.min():+.2f}  losing years {sum(v<0 for v in yrs)}  daily mean/std {r.mean()/r.std():.3f}  | R/wk 2016-22 {r[M.y<=2022].sum()/wk(M.y<=2022):+.3f} 2023-24 {r[(M.y>=2023)&(M.y<=2024)].sum()/wk((M.y>=2023)&(M.y<=2024)):+.3f} 2025-26 {r[M.y>=2025].sum()/wk(M.y>=2025):+.3f}')
    print('     per-year: '+'  '.join(f'{y}:{v:+.1f}' for y,v in zip(range(2016,2027),yrs)))
comb(r0,'current alone')
for nm,r in out.items():
    f=np.isfinite(r)&np.isfinite(r0)
    print(f'{nm}: daily corr with current (all days, 0 when flat) {np.corrcoef(z(r),z(r0))[0,1]:+.2f}; on days both trade {np.corrcoef(r[f],r0[f])[0,1]:+.2f}; share of {nm} trades on days the current rule also trades {f.sum()/np.isfinite(r).sum():.0%}; weekly corr {pd.Series(z(r),index=D).resample("W").sum().corr(pd.Series(z(r0),index=D).resample("W").sum()):+.2f}')
    comb(z(r0)+z(r),f'current + {nm}')
print('corr retp-trend %.2f'%np.corrcoef(z(out['retp']),z(out['trend']))[0,1]); comb(z(r0)+z(out['retp'])+z(out['trend']),'current + both')
for nm,r in (('current',r0),('retp',out['retp']),('trend',out['trend'])):
    pd.DataFrame({'date':M.days,'pnl_R':np.round(z(r),4)}).to_csv(f'final_{nm}.csv',index=False)
print('saved'); import os; print([f for f in os.listdir('.') if f.startswith('final_')])
# how many TP exits / what share of retp by side
r,x=retp(M,1); s=np.isfinite(r); print('retp exits at 15:59 share %.2f'%((x[s]==T(15,59)).mean()))
