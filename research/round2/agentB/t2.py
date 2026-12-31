from lib import *
import pickle
M=Mkt('nas'); F,D=pickle.load(open('feat.pkl','rb')); R,X=np.load('oc_0.2_0.16.npz').values()
y=M.y; tr=(y<=2022)&(y>=2016)&np.isfinite(M.atr); va=(y>=2023)&(y<=2024)
def ct(v,mask):
    s=np.nansum(np.where(mask,v,0),1); n=mask.sum(1); k=n>0; tot=n.sum()
    if tot<30: return tot,np.nan,np.nan,np.nan
    m=s.sum()/tot; e=(s-m*n)[k]; se=np.sqrt((e**2).sum())/tot; w=np.nansum(np.where(mask,v>0,0))/tot
    return tot,100*w,m,m/se
def P(lab,o,m):
    m=m&np.isfinite(o); x=ct(o,m&tr[:,None]); z=ct(o,m&va[:,None])
    print(f'  {lab:<34} train n{x[0]:6d} wr{x[1]:5.1f} avg{x[2]:+.3f} t{x[3]:+.1f} | val n{z[0]:6d} wr{z[1]:5.1f} avg{z[2]:+.3f} t{z[3]:+.1f}')
base={'rsi15>=75':np.where(F['rsi15']>=75,1,np.where(F['rsi15']<=25,-1,0)),
      'rsi5>=75':np.where(F['rsi5']>=75,1,np.where(F['rsi5']<=25,-1,0)),
      'nz>=1.5':np.where(F['nz']>=1.5,1,np.where(F['nz']<=-1.5,-1,0)),
      'mo>=.6':np.where(F['mo']>=.6,1,np.where(F['mo']<=-.6,-1,0)),
      'mpc>=.6&mo same':np.where((F['mpc']>=.6)&(F['mo']>0),1,np.where((F['mpc']<=-.6)&(F['mo']<0),-1,0)),
      'pos>=.8 rng>.3':np.where((F['pos']>=.8)&(F['rng']>.3),1,np.where((F['pos']<=.2)&(F['rng']>.3),-1,0))}
pickle.dump(base,open('base.pkl','wb'))
ones=np.ones_like(F['mo'],bool)
for nm,S in base.items():
    o=np.where(S>0,R[0],np.where(S<0,R[1],np.nan)); a=S!=0
    print('=====',nm); P('all',o,a); P('long',o,S>0); P('short',o,S<0)
    for k in (20,50): P(f'with trend{k}',o,a&(S==D[f'tr{k}'][:,None])); P(f'against trend{k}',o,a&(S==-D[f'tr{k}'][:,None]))
    g=D['gap'][:,None]*S; P('gap with >.1',o,a&(g>.1)); P('gap small',o,a&(np.abs(g)<=.1)); P('gap against',o,a&(g<-.1))
    p=D['pd'][:,None]*S; P('prev day same dir',o,a&(p>0)); P('prev day opp dir',o,a&(p<0))
    for lo,hi in ((0,.33),(.33,.66),(.66,1.01)): P(f'atr pctile [{lo},{hi})',o,a&((D['atrp']>=lo)&(D['atrp']<hi))[:,None])
    for lo,hi in ((0,.8),(.8,1.1),(1.1,9)): P(f'5d range/ATR [{lo},{hi})',o,a&((D['atr5']>=lo)&(D['atr5']<hi))[:,None])
    for lo,hi in ((0,.3),(.3,.45),(.45,9)): P(f'first30 rng [{lo},{hi})',o,a&((D['r30']>=lo)&(D['r30']<hi))[:,None]&(GRID>=T(10))[None,:])
    for lo,hi in ((0,.5),(.5,.8),(.8,9)): P(f'overnight rng [{lo},{hi})',o,a&((D['on']>=lo)&(D['on']<hi))[:,None])
    for d in range(5): P(f'dow {d}',o,a&(D['dow']==d)[:,None])
    for lo,hi in ((T(9,35),T(10)),(T(10),T(11)),(T(11),T(12)),(T(12),T(13)),(T(13),T(14)),(T(14),T(15,1))): P(f'time {(lo-360)//60}:{lo%60:02d}',o,a&((GRID>=lo)&(GRID<hi))[None,:])
    # agreement: m60 same sign and strong
    P('m60 agrees >.2',o,a&(F['m60']*S>.2)); P('m60 <0 (pullback)',o,a&(F['m60']*S<0)); P('m15 agrees>.1',o,a&(F['m15']*S>.1)); P('m15 against',o,a&(F['m15']*S<0))
    P('at day extreme pos>.9',o,a&(np.where(S>0,F['pos'],1-F['pos'])>.9)); P('not at extreme <.7',o,a&(np.where(S>0,F['pos'],1-F['pos'])<.7))
