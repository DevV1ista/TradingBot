from lib import *
import pickle,itertools
M=Mkt('nas'); F,D=pickle.load(open('feat.pkl','rb')); R,X=np.load('oc_0.2_0.16.npz').values()
y=M.y; ok=np.isfinite(M.atr)&(y>=2016)
ext=lambda S:np.where(S>0,F['pos'],1-F['pos'])
def sigdef(kind,th,posf,trf,lo,t0,t1):
    if kind=='rsi15': f=F['rsi15']-50; S=np.where(f>=th-50,1,np.where(f<=50-th,-1,0))
    elif kind=='rsi5': f=F['rsi5']-50; S=np.where(f>=th-50,1,np.where(f<=50-th,-1,0))
    elif kind=='rsi5|15': S=np.where((F['rsi5']>=th)|(F['rsi15']>=th),1,np.where((F['rsi5']<=100-th)|(F['rsi15']<=100-th),-1,0))
    elif kind=='nz': S=np.where(F['nz']>=th,1,np.where(F['nz']<=-th,-1,0))
    S=S*((GRID>=t0)&(GRID<=t1))[None,:]*ok[:,None]
    if posf: S=S*(ext(S)>=posf)
    if trf: S=S*(S==D['tr20'][:,None])
    if lo==1: S=S*(S>0)
    if lo==2: S=np.where(S<0,S*(D['tr20'][:,None]<0),S)   # shorts only in downtrend
    return S.astype(np.int64)
def ev(S,cap,cool=0,same=False,R=R,X=X):
    d,g,s,r,k=pick(S,R,X,GRID,cap,cool,same); return d,g,s,r,k
def summ(d,r):
    yy=y[d]; out=[]
    for a,b in ((2016,2022),(2023,2024)):
        m=(yy>=a)&(yy<=b); v=r[m]; ds=np.bincount(d[m],weights=v,minlength=M.n)[(y>=a)&(y<=b)&ok]
        wk=ds.size/5; out+= [m.sum(),100*(v>0).mean(),v.mean(),ds.mean()/ds.std()*ds.size**.5, m.sum()/wk, v.sum()/wk]
    return out
if __name__=='__main__':
    rows=[]
    for kind,ths in (('rsi15',(70,75,80)),('rsi5',(70,75,80)),('rsi5|15',(75,80)),('nz',(1.5,2,2.5))):
        for th,posf,trf,lo,t1,cap in itertools.product(ths,(0,.9),(0,1),(0,1,2),(T(14),T(15)),(1,2,3,9)):
            S=sigdef(kind,th,posf,trf,lo,T(9,35),t1); d,g,s,r,k=ev(S,cap); rows.append((kind,th,posf,trf,lo,(t1-360)//60,cap,*summ(d,r)))
    df=pd.DataFrame(rows,columns='kind th pos tr lo t1 cap n1 wr1 a1 t1d tpw1 rpw1 n2 wr2 a2 t2d tpw2 rpw2'.split()); df.to_pickle('g3.pkl')
    print(len(df),'variants; share a1>0 %.2f a2>0 %.2f ; spearman a1/a2 %.2f rpw %.2f'%((df.a1>0).mean(),(df.a2>0).mean(),df.a1.corr(df.a2,method='spearman'),df.rpw1.corr(df.rpw2,method='spearman')))
    for c in ('kind','pos','tr','lo','t1','cap'): print(df.groupby(c)[['n1','wr1','a1','t1d','tpw1','rpw1','wr2','a2','t2d','tpw2','rpw2']].mean().round(3).to_string())
    print(df.groupby(['kind','th'])[['n1','wr1','a1','t1d','tpw1','rpw1','wr2','a2','t2d','rpw2']].mean().round(3).to_string())
    print(df.sort_values('t1d',ascending=False).head(25).round(3).to_string())
