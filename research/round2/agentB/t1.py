from lib import *
import pickle
M=Mkt('nas'); F,D=pickle.load(open('feat.pkl','rb')); R,X=np.load('oc_0.2_0.16.npz').values()
y=M.y; tr=(y<=2022)&(y>=2016)&np.isfinite(M.atr); va=(y>=2023)&(y<=2024)
def ct(v,mask):   # day-clustered mean and t
    s=np.nansum(np.where(mask,v,0),1); n=mask.sum(1); k=n>0; tot=n.sum()
    if tot<30: return tot,np.nan,np.nan,np.nan
    m=s.sum()/tot; e=(s-m*n)[k]; se=np.sqrt((e**2).sum())/tot; w=np.nansum(np.where(mask,v>0,0))/tot
    return tot,100*w,m,m/se
def mom_out(f): sd=np.sign(f); return np.where(sd>0,R[0],np.where(sd<0,R[1],np.nan))
def binstudy(name,f,edges,sel=None,side=None):
    o=mom_out(f) if side is None else side; a=np.abs(f) if side is None else f
    print(f'--- {name}')
    for lo,hi in zip(edges[:-1],edges[1:]):
        m=(a>=lo)&(a<hi)&np.isfinite(o)
        if sel is not None: m&=sel
        x=ct(o,m&tr[:,None]); z=ct(o,m&va[:,None])
        print(f'  [{lo:6.2f},{hi:6.2f})  train n{x[0]:6d} wr{x[1]:5.1f} avg{x[2]:+.3f} t{x[3]:+.1f}   | val n{z[0]:6d} wr{z[1]:5.1f} avg{z[2]:+.3f} t{z[3]:+.1f}')
E=[0,.1,.2,.3,.45,.6,.8,1.1,9]
for k in ('mo','m60','m30','m15','m120','mpc'): binstudy(k,F[k],E)
binstudy('nz (noise units)',F['nz'],[0,.5,1,1.5,2,2.5,3,4,99])
for k in ('rsi15','rsi5'): binstudy(k+' dist from 50',F[k]-50,[0,5,10,15,20,25,30,35,51])
# position in range: long near high
print('--- pos in day range (long outcome / short outcome)')
for lo,hi in zip([0,.05,.2,.4,.6,.8,.95],[.05,.2,.4,.6,.8,.95,1.01]):
    m=(F['pos']>=lo)&(F['pos']<hi)&(F['rng']>.3); print(f'  pos[{lo},{hi}) long',['%.3f'%v for v in ct(R[0],m&tr[:,None])],'short',['%.3f'%v for v in ct(R[1],m&tr[:,None])])
# time of day for mo>0.3
print('--- time of day, |mo|>.3 momentum')
o=mom_out(F['mo'])
for a in range(0,len(GRID),6):
    m=np.zeros(o.shape,bool); m[:,a:a+6]=True; m&=(np.abs(F['mo'])>.3)&np.isfinite(o)
    g=GRID[a]; print(f'  {(g-360)//60}:{g%60:02d}',['%.3f'%v for v in ct(o,m&tr[:,None])],['%.3f'%v for v in ct(o,m&va[:,None])])
print('--- time of day unconditional long/short')
for a in range(0,len(GRID),6):
    m=np.zeros(o.shape,bool); m[:,a:a+6]=True
    g=GRID[a]; print(f'  {(g-360)//60}:{g%60:02d} L',['%.3f'%v for v in ct(R[0],m&tr[:,None]&np.isfinite(R[0]))],'S',['%.3f'%v for v in ct(R[1],m&tr[:,None]&np.isfinite(R[1]))])
