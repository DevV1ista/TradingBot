from r2 import *; import pandas as pd, sys
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
name=sys.argv[1]; M=Cur(name); A=M.atr; c=M.ff; n=M.n; g=name=='gold'
R5,R15,R5b=rsi_mat(c[:,4::5],21),rsi_mat(c[:,14::15],14),rsi_mat(c[:,4::5],7)
def rv(a,b): return np.nanmax(M.h[:,a:b],1)-np.nanmin(M.l[:,a:b],1)
prevret=np.r_[np.nan,(M.dc-M.do)[:-1]]/A; prng=np.r_[np.nan,(M.dh-M.dl)[:-1]]/A
def feats(t):
    p=c[:,t-1]; op=M.o[:,T(9,30)] if t>T(9,30) else c[:,0]; a0=T(9,30) if t>T(9,30) else 0
    hi=np.nanmax(M.h[:,a0:t],1); lo=np.nanmin(M.l[:,a0:t],1); mean=np.nanmean(c[:,a0:t],1)
    F={}   # signed (direction) features: flip with side ; unsigned: volatility
    F['open']=(p-op)/A; F['pc']=(p-M.pc)/A; F['m15']=(p-c[:,t-16])/A; F['m5']=(p-c[:,t-6])/A; F['m60']=(p-c[:,t-61])/A
    F['mean']=(p-mean)/A; F['pos']=(p-lo)/np.maximum(hi-lo,1e-9)-.5; F['rsi5']=R5[:,t//5-1]/100-.5; F['rsi15']=R15[:,t//15-1]/100-.5; F['rsi7']=R5b[:,t//5-1]/100-.5
    F['ma20']=(p-M.ma[20])/A; F['ma5']=(p-M.ma[5])/A; F['ma50']=(p-M.ma[50])/A; F['prev']=prevret; F['ph']=(p-M.ph)/A; F['pl']=(p-M.pl)/A
    U={'rng':(hi-lo)/A,'on':rv(0,T(9,30) if t>T(9,30) else t)/A,'prng':prng,'v30':rv(t-30,t)/A}
    return F,U
times=[T(3),T(4),T(5),T(7),T(8),T(9),T(9,45),T(10),T(10,30),T(11),T(12)] if g else [T(9,45),T(10),T(10,15),T(10,30),T(11),T(11,30),T(12),T(13),T(14),T(14,45)]
res=[]
for sl,q in ((.12,1.),(.15,.8),(.18,.8),(.2,1.),(.25,.8),(.25,1.)):
    X=[];Y=[];D=[];TT=[];S=[]
    for t in times:
        F,U=feats(t)
        for s in (1,-1):
            r,_=run(M,market(M,np.full(n,t),np.full(n,float(s))),sl*A,q*sl*A,T(15,59) if t>=T(9,30) else T(14))
            f={k:v*s for k,v in F.items()}; f['ph']=(F['ph'] if s>0 else -F['pl']); f['pl']=(F['pl'] if s>0 else -F['ph'])
            f|=U; f['side']=np.full(n,s); f['t']=np.full(n,t/100); f['aopen']=abs(F['open'])*np.sign(f['open']); f['ov']=f['open']*U['v30']
            X.append(pd.DataFrame(f)); Y.append(r); D.append(np.arange(n)); TT.append(np.full(n,t)); S.append(np.full(n,s))
    X=pd.concat(X,ignore_index=True); Y=np.concatenate(Y); D=np.concatenate(D); TT=np.concatenate(TT); S=np.concatenate(S)
    ok=np.isfinite(Y)&np.isfinite(X.values).all(1); X,Y,D,TT=X[ok],Y[ok],D[ok],TT[ok]; yr=M.y[D]
    for mn in ('lin','gbm'):
        P=np.full(len(Y),np.nan)
        for y in range(2019,2027):
            tr=yr<y; te=yr==y
            m=make_pipeline(StandardScaler(),Ridge(3000)) if mn=='lin' else HistGradientBoostingRegressor(max_depth=3,learning_rate=.03,max_iter=120,min_samples_leaf=400,l2_regularization=50)
            m.fit(X[tr],Y[tr]); P[te]=m.predict(X[te]); 
        for th in (0.,.03,.06,.1):
            k=np.where(P>th)[0]; k=k[np.lexsort((TT[k],D[k]))]; _,u=np.unique(D[k],return_index=True); k=k[u]  # first qualifying trade of day
            out=np.full(n,np.nan); out[D[k]]=Y[k]
            ps=[st(out[(M.y>=a)&(M.y<=b)]) for a,b in((2019,2022),(2023,2024),(2025,2026))]
            print(f'{name} SL{sl} RR{q} {mn} >{th:<4}',' | '.join(f"n{p['n']:4d} wr{p['wr']:3.0f} avg{p['avg']:+.3f} t{p['t']:+.1f}" for p in ps[:2]),flush=True)
