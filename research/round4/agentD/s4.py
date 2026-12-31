from s1 import *
import warnings; warnings.filterwarnings('ignore')
P=[(1986,1998),(1999,2012)]; cnt=0
def pr(name,res,a=1999):
    global cnt; cnt+=1; s=stats(res,a,2012)
    print(line(name,res,P),' | R/y/|dd| %.2f'%(s['Ryr']/abs(s['ddR'])) if s['n']>3 else '')
tr200=C>m200
# FOMC dates
f1=pd.read_csv(X+'ext/marcburri_ScrapeFOMC/FOMCData.csv'); f2=pd.read_csv(X+'ext/marcburri_ScrapeFOMC/FOMCDataCurrent.csv'); f3=pd.read_csv(X+'ext/ArchieR7_fedratecalc-open-data/data/fomc-decisions.csv')
f=pd.concat([f1,f2]); f=f[(f.Meeting=='Meeting')]; fd=sorted(set(f.End.astype(str))|set(f3.decision_date.astype(str)))
fd=[d for d in fd if d>='1994-01-01']; print('FOMC meetings per year:',pd.Series([d[:4] for d in fd]).value_counts().sort_index().to_dict())
isf=np.isin(date,fd); pre=np.r_[isf[1:],False]   # decision day before announcement day
print('--- pre-FOMC (close before -> decision on announcement day), design 1994-2012')
pr('preFOMC 1d',run(pre.astype(int),3),1994)
pr('preFOMC 1d overnight only',run(pre.astype(int),3,mode=1),1999)
pr('FOMC day -> next',run(isf.astype(int),3),1994)
print('--- gap rules open->decision same day (1999-2012), no stop, net of costs; in units of sigma20(t-1)')
g=np.r_[np.nan,O[1:]/C[:-1]-1]; oc=C/O-1; s1=np.roll(sig20,1); k=pm(1999,2012)&np.isfinite(g)&np.isfinite(s1)
def rep(nm,m,side):
    global cnt; cnt+=1
    x=(side*oc[k&m]-COST-2*SLIP)/(3*s1[k&m]); 
    print(f'{nm:34s} n{len(x):5d} wr{100*(x>0).mean():3.0f} aR{x.mean():+.3f} t{x.mean()/x.std()*len(x)**.5:+.2f} R/y{x.sum()/14:+.1f}')
z=g/s1
for th in (0.5,1.0,1.5):
    rep(f'gap<-{th}s fade(long)',z<-th,1); rep(f'gap>+{th}s fade(short)',z>th,-1)
rep('all days long open->close',np.ones(n,bool),1); rep('gap<-0.5s & >ma200(t-1) long',(z<-.5)&np.roll(tr200,1),1); rep('gap>0.5s & <ma200(t-1) short',(z>.5)&~np.roll(tr200,1),-1)
print('--- own ideas')
vl=np.roll(vix,1); vma=pd.Series(vl).rolling(10).mean().values
z1=ret/np.roll(sig20,1)
pr('ON ret<-1s',run((z1<-1).astype(int),3,mode=1)); pr('ON ret<-0.5s',run((z1<-.5).astype(int),3,mode=1)); pr('ON ret<-1.5s',run((z1<-1.5).astype(int),3,mode=1))
pr('ON down day Mon-Thu',run(((ret<0)&(dow<4)).astype(int),3,mode=1)); pr('ON dn2',run((streak>=2).astype(int),3,mode=1)); pr('ON dn3 Mon-Thu',run(((streak>=3)&(dow<4)).astype(int),3,mode=1))
pr('ON down day & >ma200',run(((ret<0)&tr200).astype(int),3,mode=1)); pr('ON down day & <ma200',run(((ret<0)&~tr200).astype(int),3,mode=1))
pr('ON down day & VIX(t-1)>25',run(((ret<0)&(vl>25)).astype(int),3,mode=1)); pr('ON down day & VIX(t-1)<25',run(((ret<0)&(vl<=25)).astype(int),3,mode=1))
pr('1d hold after down day (C->C)',run((ret<0).astype(int),3)); pr('1d hold after ret<-1s',run((z1<-1).astype(int),3))
pr('Turnaround: Mon down&Fri down ->Tue',run(((dow==0)&(streak>=2)).astype(int),3))
pr('VIX>1.1*ma10 & >ma200, x:ma5',run(build((vl>1.1*vma),'ma5',tr200),3)); pr('VIX>1.1*ma10 x:t3',run(build((vl>1.1*vma),'t3',np.ones(n,bool)),3))
pr('10d-low close & >ma200 x:ma5',run(build(C<=pd.Series(C).rolling(10).min().values,'ma5',tr200),3))
pr('SHORT rsi2>95 & <ma200 x:1d',run(-((r2>95)&~tr200).astype(int),3)); pr('SHORT rsi2>90 & <ma200 x:1d',run(-((r2>90)&~tr200).astype(int),3)); pr('SHORT up3 & <ma200 1d',run(-((pd.Series(ret>0).rolling(3).sum().values==3)&~tr200).astype(int),3))
pr('SHORT overnight after up day <ma200',run(-((ret>0)&~tr200).astype(int),3,mode=1))
pr('TOM -1..+3 k5',run(((tde:=0) or 0) if False else np.zeros(n,int),3)) if False else None
print('variants',cnt)
