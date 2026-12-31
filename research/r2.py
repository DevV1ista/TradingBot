from fam import *; import pandas as pd, itertools, sys
from numba import njit
pd.set_option('display.width',260)
@njit(cache=True)
def rsi_mat(f,ln):
    n,k=f.shape; R=np.full((n,k),np.nan); a=1/ln
    for i in range(n):
        u=d=0.
        for j in range(1,k):
            x=f[i,j]-f[i,j-1]
            if not np.isfinite(x): x=0.
            u=u*(1-a)+a*max(x,0.); d=d*(1-a)+a*max(-x,0.)
            R[i,j]=100*u/(u+d) if u+d>1e-9 else 50.
    return R
def rsisig(M,bar,ln,th,s,e,align=None,amin=0.,delay=1):
    R=rsi_mat(M.ff[:,bar-1::bar],ln); j0,j1=-(-s//bar)-1,e//bar-1   # bars that close in [s,e)
    Z=R[:,j0:j1]; mins=(np.arange(j0,j1)+1)*bar
    D=np.where(Z>100-th,1,np.where(Z<th,-1,0))
    if align is not None:
        P=M.ff[:,mins-1]; mv=(P-align[:,None])/M.atr[:,None]; D=np.where(D*mv>amin,D,0)
    k=(D!=0).any(1); j=(D!=0).argmax(1); return market(M,np.where(k,mins[j],-1),np.where(k,D[np.arange(M.n),j],0).astype(float),delay)
if __name__=='__main__':
    M=Cur('nas'); op=M.o[:,T(9,30)]; rows=[]
    for bar,ln,th,(s,e),(an,al,am) in itertools.product((3,5,10,15),(7,10,14,21),(15,20,25,30,35),((T(9,35),T(12)),(T(9,45),T(12)),(T(10),T(12)),(T(9,45),T(15)),(T(10),T(15))),(('none',None,0.),('open',op,0.),('open.1',op,.1),('pc',M.pc,.1))):
        sig=rsisig(M,bar,ln,th,s,e,al,am)
        if (sig[0]>=0)[M.y<=2022].sum()<200: continue
        for sl,q in itertools.product((.12,.15,.18,.22,.25),(.6,.8,1.,1.25)):
            r,x=run(M,sig,sl*M.atr,sl*q*M.atr,T(15,59)); a,b,_=per(M,r)
            rows.append((bar,ln,th,(s//60-6),s%60,e//60-6,an,sl,q,a['n'],a['wr'],a['avg'],a['t'],b['n'],b['wr'],b['avg'],b['t']))
    d=pd.DataFrame(rows,columns='bar ln th sh sm eh al sl q n1 wr1 a1 t1 n2 wr2 a2 t2'.split()); d.to_pickle('r2nas.pkl')
    print(len(d),'share>0 train',(d.a1>0).mean(),'val',(d.a2>0).mean(),'corr',d.a1.corr(d.a2,method='spearman'))
    g=d.groupby(['bar','ln','th','sh','sm','eh','al']).agg(n1=('n1','max'),a1=('a1','mean'),t1=('t1','mean'),wr1=('wr1','mean'),n2=('n2','max'),a2=('a2','mean'),t2=('t2','mean'))
    print(g.sort_values('t1',ascending=False).head(30).round(3).to_string())
    for c in ('bar','ln','th','al','sl','q','eh','sm'): print(d.groupby(c)[['a1','t1','wr1','a2','t2','wr2']].mean().round(3).to_string())
