from lib import *
import itertools, time, pickle
SLS=np.array([.08,.10,.12,.14,.16,.20,.25,.30,.35,.40,.50,.60])
TPS=np.array([.08,.10,.12,.16,.20,.25,.30,.40,.50,.60,.80,1.0,1.5,np.inf])
TMS=np.array([30,60,120,240,10000])
VAR=[('none',0,0),('be0.5',.5,0),('be1.0',1.,0),('tr1.0',0,1.),('tr1.5',0,1.5),('tr2.0',0,2.)]
def rvunit(M,sig,win=60):
    """intraday realized-vol unit known at decision time: std of 1-min close diffs in the `win` minutes before the decision bar close,
    rescaled to ATR units by the expanding median of ATR/rv over PRIOR signal days (first 60 signals: own median -> 2016 only)."""
    em,sd,px=sig; U=np.full(M.n,np.nan); idx=np.where((em>=0)&(sd!=0)&np.isfinite(M.atr))[0]
    dec=T(9,30)  # placeholder
    rv=np.full(M.n,np.nan)
    for i in idx:
        d=em[i]-DELAY; x=np.diff(M.ff[i,d-win-1:d]); rv[i]=np.nanstd(x)
    ratio=M.atr[idx]/rv[idx]; k=np.empty(len(idx))
    for j in range(len(idx)): k[j]=np.median(ratio[:60]) if j<60 else np.median(ratio[:j])
    U[idx]=k*rv[idx]; return U
@njit(cache=True)
def gridsim(O,H,L,C,ln,cost,slip,SLS,TPS,TMS,BE,TR,R,W):
    n=len(ln); out=np.empty(n); xk=np.empty(n,np.int64); sl=np.empty(n); tp=np.empty(n); c=0
    for a in range(len(SLS)):
        for b in range(len(TPS)):
            for t in range(len(TMS)):
                for v in range(len(BE)):
                    sl[:]=SLS[a]; tp[:]=TPS[b]; why=np.zeros(n,np.int64)
                    simp(O,H,L,C,ln,cost,slip,sl,tp,TMS[t],BE[v],TR[v],out,xk,why)
                    R[a,b,t,v,:]=out; W[a,b,t,v,:]=why
DELAY=1
def build(M,delay=1,units=('atr','rv','mix')):
    global DELAY; DELAY=delay
    s=cands(M,delay)[NAME]; res={}
    for u in units:
        U=None if u=='atr' else rvunit(M,s) if u=='rv' else np.sqrt(rvunit(M,s)*M.atr)
        P=paths(M,s,U); n=len(P['ln'])
        R=np.empty((len(SLS),len(TPS),len(TMS),len(VAR),n),np.float32); W=np.empty(R.shape,np.int8)
        gridsim(P['O'],P['H'],P['L'],P['C'],P['ln'],P['cost'],P['slip'],SLS,TPS,TMS,np.array([v[1] for v in VAR],float),np.array([v[2] for v in VAR],float),R,W)
        res[u]=dict(R=R,W=W,y=P['y'],idx=P['idx'],slatr=(np.ones(n) if U is None else U[P['idx']]/M.atr[P['idx']]))
    return res
if __name__=='__main__':
    M=Cur('nas'); t=time.time()
    for d in (1,0,2,3):
        res=build(M,d,('atr','rv','mix') if d==1 else ('atr',)); pickle.dump(res,open(f'grid_d{d}.pkl','wb'),protocol=4); print(d,time.time()-t,{u:res[u]['R'].shape for u in res})
    r=pickle.load(open('grid_d1.pkl','rb'))
    print('check base cell',r['atr']['R'][5,3,4,0].mean(), 'rv unit/ATR quantiles',np.quantile(r['rv']['slatr'],[.05,.25,.5,.75,.95]).round(2))
