import sys; sys.path.insert(0,'/home/claude/lab')
from fin import *
import pandas as pd, pickle, os
pd.set_option('display.width',250)
def load():
    p='/home/claude/lab/agentE/M.pkl'
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    M=Cur('nas'); M.vxn=np.load('/home/claude/lab/round3/feat.npz')['vxn_level']; pickle.dump(M,open(p,'wb')); return M
def current(M,delay=1):
    s=cands(M,delay)['ENS r15+m10+m11']; em,sd,px=s; k=~(M.vxn>30); s=(np.where(k,em,-1),np.where(k,sd,0.),px)
    r,x=run(M,s,.35*M.atr,.40*M.atr,T(15,59)); return r,x,s
PS=((2016,2018),(2019,2020),(2021,2022),(2016,2022),(2023,2024))
def line(M,r,lab,ps=PS):
    print(f'{lab:<50}',' | '.join(f"{z['n']:4d} {z['wr']:3.0f}% {z['avg']:+.3f} t{z['t']:+.1f}" for z in [st(r[(M.y>=a)&(M.y<=b)]) for a,b in ps]))
