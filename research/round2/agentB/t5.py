from t3 import *
nv=0
def sub(d,r,lab):
    yy=y[d]; print(f'  {lab:<44}',' | '.join(f"{((yy>=a)&(yy<=b)).sum():4d} {100*(r[(yy>=a)&(yy<=b)]>0).mean():3.0f}% {r[(yy>=a)&(yy<=b)].mean():+.3f}" for a,b in PS),' R/wk %.2f %.2f td %.1f %.1f'%tuple(np.array(summ(d,r))[[5,11,3,9]]))
print('LONG ONLY, pos>=.9, family plateau (th x end x cap x cool)')
for th in (70,72,75,78,80):
    for t1 in (T(14),T(15)):
        for cap,cool in ((1,0),(2,15),(3,15),(9,15),(3,0),(9,0)):
            S=sigdef('rsi15',th,.9,0,1,T(9,35),t1); d,g,s,r,k=ev(S,cap,cool); nv+=1; sub(d,r,f'th{th} end{(t1-360)//60} cap{cap} cool{cool}')
S=sigdef('rsi15',75,.9,0,1,T(9,35),T(14)); d,g,s,r,k=ev(S,3,15); yy=y[d]
print('by year',{int(v):(int((yy==v).sum()),round(100*(r[yy==v]>0).mean()),round(float(r[yy==v].sum()),1)) for v in range(2016,2025)})
print('same, SHORT only'); 
for th in (70,75,80):
    S=sigdef('rsi15',th,.9,0,0,T(9,35),T(14)); S=S*(S<0); d,g,s,r,k=ev(S,3,15); nv+=1; sub(d,r,f'short th{th}'); yy=y[d]
    print('   by year',{int(v):(int((yy==v).sum()),round(float(r[yy==v].sum()),1)) for v in range(2016,2025)})
print('other long-only signals pos>=.9 cap3 cool15 end14')
ex=lambda S:(S*(ext(S)>=.9)*(S>0)*(GRID<=T(14))[None,:]).astype(np.int64)
A=sigdef('rsi15',75,0,0,0,T(9,35),T(15)); B=sigdef('rsi5',75,0,0,0,T(9,35),T(15)); C=sigdef('nz',2,0,0,0,T(9,35),T(15)); C15=sigdef('nz',1.5,0,0,0,T(9,35),T(15)); C1=sigdef('nz',1,0,0,0,T(9,35),T(15))
mp=lambda th:np.where((F['mpc']>=th)&(F['mo']>0),1,0)*ok[:,None]
one=np.ones_like(A)*ok[:,None]
for lab,S2 in (('any (pos>=.9 only)',one),('rsi15>=75',A),('rsi5>=75',B),('nz>=1',C1),('nz>=1.5',C15),('nz>=2',C),('mpc>=.6&mo>0',mp(.6)),('mpc>=.3&mo>0',mp(.3)),('rsi15|rsi5',np.sign(A+B)),('rsi15|nz2',np.sign(A+C)),('rsi15|mpc.6',np.sign((A>0)+mp(.6))),('rsi15&mpc.6',A*mp(.6)),('rsi15&mpc.3',A*mp(.3)),('rsi15|rsi5|nz2|mpc.6',np.sign((A>0)*1+(B>0)+(C>0)+mp(.6)))):
    d,g,s,r,k=ev(ex(S2),3,15); nv+=1; sub(d,r,lab)
print('variants',nv)
