from cand import *
M=load(); n=M.n
print('BASE RATES in validation 2023-24 (engine-based grids, all variants):')
tot=pos=0
for f,nm in (('s6','late-day momentum grid'),('s8','ER trend grid'),('s7','structural families'),('s10','quiet/SAR/alternation')):
    d=pd.read_pickle(f'v_{f}.pkl'); d=d[d.v_n>=20]; tot+=len(d); pos+=(d.v_avg>0).sum()
    top=d[d.tstat>2]
    print(f'{nm:<26} variants {len(d):4d}  train>0 {100*(d.avg>0).mean():3.0f}%  val>0 {100*(d.v_avg>0).mean():3.0f}%  val mean avgR {d.v_avg.mean():+.3f} | train t>2: {len(top):3d}, of these val>0 {100*(top.v_avg>0).mean():3.0f}%, val mean {top.v_avg.mean():+.3f} | spearman(train avg,val avg) {d.avg.corr(d.v_avg,method="spearman"):+.2f}')
print('all engine variants',tot,'val>0',pos, '%.0f%%'%(100*pos/tot))
PS=((2016,2018),(2019,2020),(2021,2022),(2016,2022),(2023,2024))
def L(r,lab):
    k=(M.y>=2023)&(M.y<=2024)
    print(f'{lab:<30}',' | '.join(f"{z['n']:4d} {z['wr']:3.0f}% {z['avg']:+.3f} t{z['t']:+.1f}" for z in [st(r[(M.y>=a)&(M.y<=b)]) for a,b in PS]),' val Rwk %.3f'%(np.nansum(r[k])/2/52))
r0=current(M)[0]; L(r0,'current')
for d in (0,1,2,3): L(retp(M,d)[0],f'RE-TP delay {d}')
for d in (0,1,2,3): L(trend(M,d)[0],f'TREND delay {d}')
for d in (0,1,2,3): L(late(M,d)[0],f'LATE delay {d}')
L(trend(M,1,vx=False)[0],'TREND no vxn filter')
for y in (2023,2024):
    print(y,' '.join(f'{nm} {np.nansum(r[M.y==y]):+.1f}R' for nm,r in (('cur',r0),('retp',retp(M)[0]),('trend',trend(M)[0]),('late',late(M)[0]))))
