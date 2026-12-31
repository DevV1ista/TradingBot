import lib
from final import F,start,bh_ret,dd
from rules import *
def alpha(day,k):
    x=bh_ret[k]; y=day[k]; A=np.c_[np.ones(k.sum()),x]; b,res,_,_=np.linalg.lstsq(A,y,rcond=None); e=y-A@b; se=np.sqrt(e.var(ddof=2)*np.linalg.inv(A.T@A)[0,0]); return b[0]*252,b[1],b[0]/se
print('beta-adjusted alpha (R/yr), beta (R per 100% index move /100), alpha t-stat; regression of daily P&L on B&H daily return net of financing')
for nm in F:
    for w in (True,False):
        d=F[nm](w)[0]; out=f'{nm:8s} {"noWE" if w else "WE  "}'
        for lab,a,b in (('design',1986,2012),('valid',2013,2020),('holdout',2021,2026),('all',1986,2026)):
            k=pm(a,b)&(date>=start[nm]); al,be,t=alpha(d,k); out+=f' | {lab} raw {d[k].sum()/(k.sum()/252):+.2f} alpha {al:+.2f}R/yr t{t:+.2f}'
        print(out)
print('\ncost sensitivity (noWE): spread+commission and slippage x2, financing x1.5 -> R/yr design/valid/holdout')
lib.COST*=2; lib.SLIP*=2; lib.FIN*=1.5
import importlib
def rr(sig,**kw):
    sd=np.maximum(kw.pop('k')*sig20,.004); sd=np.where(np.isfinite(sd),sd,0.)
    return lib.core(C,O,H,L,src,mi,mo,fo,fh,fl,nights,lastwk,np.nan_to_num(np.asarray(sig,float)).astype(np.int64),sd,True,kw.get('mode',0),0,False,False,lib.COST,lib.SLIP,lib.FIN)
for nm,r in (('ibs',rr(build(ibs<.2,'up',one),k=5)),('ondown',rr((ret<0).astype(int),k=3,mode=1)),('prefomc',rr(pre.astype(int),k=3))):
    d=np.where(date>=start[nm],r[0],0); print(nm,' '.join(f'{lab} {d[pm(a,b)&(date>=start[nm])].sum()/((pm(a,b)&(date>=start[nm])).sum()/252):+.2f}' for lab,a,b in (('design',1986,2012),('valid',2013,2020),('holdout',2021,2026))),'| 2016-26 %+.2f'%(d[pm(2016,2026)].sum()/(pm(2016,2026).sum()/252)))
