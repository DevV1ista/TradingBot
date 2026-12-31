from s1 import *
P=[(1986,1998),(1999,2012)]
one=np.ones(n,bool)
for en,x,flt in (('rsi2<5','ma5',one),('rsi2<10','ma5',one),('dn4','ma5',one),('dn3','up',one),('ibs<.2','up',one),('ibs<.2','ma5',one),('rsi2<10','rsi65',C>m200)):
    for k in (1.5,2,3,5,8):
        r=run(build(ent[en],x,flt),k); s=stats(r,1986,2012)
        print(line(f'{en} x:{x} k{k} f{flt.mean():.1f}',r,P),' | all: R/y/|dd| %.2f'%(s['Ryr']/abs(s['ddR'])))
