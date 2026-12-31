from s1 import *
import warnings; warnings.filterwarnings('ignore')
tr200=C>m200; one=np.ones(n,bool)
ym=yr*100+mon; tdm=np.zeros(n,int); tde=np.zeros(n,int)
for u in np.unique(ym):
    ix=np.where(ym==u)[0]; tdm[ix]=np.arange(1,len(ix)+1); tde[ix]=np.arange(len(ix),0,-1)
# last (incomplete) month: trading-days-to-end unknown from data -> use NYSE calendar knowledge: data ends 2026-11-27, last Nov session is 2026-11-30
tde[ym==ym[-1]]+=1
FOMC2324=['2023-02-01','2023-03-22','2023-05-03','2023-06-14','2023-07-26','2023-09-20','2023-11-01','2023-12-13','2024-01-31','2024-03-20','2024-05-01','2024-06-12','2024-07-31','2024-09-18','2024-11-07','2024-12-18']  # typed from memory (not in the repos)
f1=pd.read_csv(X+'ext/marcburri_ScrapeFOMC/FOMCData.csv'); f2=pd.read_csv(X+'ext/marcburri_ScrapeFOMC/FOMCDataCurrent.csv'); f3=pd.read_csv(X+'ext/ArchieR7_fedratecalc-open-data/data/fomc-decisions.csv')
f=pd.concat([f1,f2]); f=f[(f.Meeting=='Meeting')]; fd=sorted(set(f.End.astype(str).str[:10])|set(f3.decision_date.astype(str))|set(FOMC2324))
isf=np.isin(date,fd); pre=np.r_[isf[1:],False]
R={ 'ON_down':lambda w: run((ret<0).astype(int),3,mode=1,nowk=w),
    'ON_dn3':lambda w: run((streak>=3).astype(int),3,mode=1,nowk=w),
    'ON_down_ma200':lambda w: run(((ret<0)&tr200).astype(int),3,mode=1,nowk=w),
    'TOM':lambda w: run(((tde<=1)|(tdm<3)).astype(int),3,ds=True,nolock=True,nowk=w),
    'preFOMC':lambda w: run(pre.astype(int),3,nowk=w),
    'MR_rsi2':lambda w: run(build(r2<5,'ma5',one),5,nowk=w),
    'MR_dn4':lambda w: run(build(streak>=4,'ma5',one),3,nowk=w),
    'MR_ibs':lambda w: run(build(ibs<.2,'up',one),5,nowk=w),
    'TR_ma50':lambda w: run(np.where(np.arange(n)>260,C>sma(50),False).astype(int),3,ds=True,nolock=True,nowk=w),
    'BH':lambda w: run(one.astype(int),3,ds=True,nolock=True,nowk=w)}
if __name__=='__main__':
    P=[(1999,2012),(2013,2015),(2016,2020)]
    for nm,fn in R.items():
        for w in (False,True):
            r=fn(w); s=stats(r,2013,2020); print(line(nm+(' noWE' if w else ''),r,P),'| val R/y/|dd| %.2f'%(s['Ryr']/abs(s['ddR'])))
