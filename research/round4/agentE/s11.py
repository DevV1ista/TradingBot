from cand import *
M=load(); tr=M.y<=2022; n=M.n
TR=((2016,2018),(2019,2020),(2021,2022),(2016,2022))
def L(r,lab):
    print(f'{lab:<44}',' | '.join(f"{z['n']:4d} {z['wr']:3.0f}% {z['avg']:+.3f} t{z['t']:+.1f}" for z in [st(r[(M.y>=a)&(M.y<=b)]) for a,b in TR]),' Rwk %.3f dd %.1f'%(np.nansum(r[tr])/7/52,dd(r[tr])))
r0,x0,s0=current(M); L(r0,'current')
for vx in (True,False):
    for d in (0,1,2,3): L(trend(M,d,vx=vx)[0],f'TREND vx={vx} delay {d}')
for d in (0,1,2,3): L(retp(M,d)[0],f'RE-TP delay {d}')
for d in (0,1,2,3): L(late(M,d)[0],f'LATE delay {d}')
rt=trend(M)[0]; rr=retp(M)[0]; rl=late(M)[0]
z=lambda r:np.nan_to_num(r)
print('train daily corr: trend-current %.2f retp-current %.2f late-current %.2f trend-retp %.2f trend-late %.2f'%tuple(np.corrcoef(z(a)[tr],z(b)[tr])[0,1] for a,b in ((rt,r0),(rr,r0),(rl,r0),(rt,rr),(rt,rl))))
for nm,r in (('current',r0),('cur+TREND',z(r0)+z(rt)),('cur+RETP',z(r0)+z(rr)),('cur+LATE',z(r0)+z(rl)),('cur+TREND+LATE',z(r0)+z(rt)+z(rl))):
    r=z(r)[tr]; print(f'{nm:<16} Rwk {r.sum()/7/52:.3f} dd {dd(r):.1f} worst day {r.min():.2f} sharpe/day {r.mean()/r.std():.3f}')
# TREND exit sanity on train (few)
for sl,tp in ((.25,.25),(.35,.40),(.30,9.),(.35,.6),(.5,9.)): L(trend(M,1,sl,tp)[0],f'TREND exit sl{sl} tp{tp}')
