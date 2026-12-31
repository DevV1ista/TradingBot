from lib import *
import itertools
r2=rsi(2); m5=sma(5); m200=sma(200); up=C>np.roll(C,1); dn=C<np.roll(C,1)
streak=np.zeros(n,int)
for i in range(1,n): streak[i]=streak[i-1]+1 if dn[i] else 0
ent={'rsi2<5':r2<5,'rsi2<10':r2<10,'rsi2<15':r2<15,'rsi2<25':r2<25,'dn2':streak>=2,'dn3':streak>=3,'dn4':streak>=4,'ibs<.1':ibs<.1,'ibs<.2':ibs<.2,'ibs<.3':ibs<.3,
     'ma5-0.5s':(C/m5-1)<-0.5*sig20,'ma5-1s':(C/m5-1)<-1.0*sig20,'ma5-1.5s':(C/m5-1)<-1.5*sig20}
def build(e,x,flt):
    """state machine: enter when e&flt, exit rule x"""
    s=np.zeros(n,int); p=0; h=0
    for i in range(n):
        if p==0:
            if e[i] and flt[i]: p=1; h=0
        else:
            h+=1
            if (x=='ma5' and C[i]>m5[i]) or (x=='rsi65' and r2[i]>65) or (x=='up' and up[i]) or (x[0]=='t' and x[1:].isdigit() and h>=int(x[1:])) or h>=10: p=0
            if p==0 and e[i] and flt[i] and x[0]=='t': p=1; h=0
        s[i]=p
    return s
if __name__=='__main__':
    P=[(1986,1998),(1999,2012)]; cnt=0
    for fn,flt in (('all',np.ones(n,bool)),('>ma200',C>m200)):
        for en,e in ent.items():
            for x in ('ma5','rsi65','up','t1','t3','t5'):
                cnt+=1; print(line(f'{en} x:{x} {fn}',run(build(e,x,flt),3.0),P))
    print('variants',cnt)
