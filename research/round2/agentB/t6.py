from t3 import *
nv=0
def sub(d,r,lab):
    yy=y[d]; print(f'  {lab:<40}',' | '.join(f"{((yy>=a)&(yy<=b)).sum():4d} {100*(r[(yy>=a)&(yy<=b)]>0).mean():3.0f}% {r[(yy>=a)&(yy<=b)].mean():+.3f}" for a,b in PS),' R/wk %.2f %.2f td %.1f %.1f'%tuple(np.array(summ(d,r))[[5,11,3,9]]))
tw=((GRID<=T(14)))[None,:]*ok[:,None]
A=(F['rsi15']>=75)
def L(cond,pos=.9): return (cond&(F['pos']>=pos)&tw).astype(np.int64)
def Sh(cond,pos=.9): return -(cond&(F['pos']<=1-pos)&tw).astype(np.int64)
print('mpc threshold plateau, long (mpc>=th, mo>0, pos>=.9), cap3 cool15')
for th in (.2,.4,.5,.6,.7,.8,1.,1.3):
    d,g,s,r,k=ev(L((F['mpc']>=th)&(F['mo']>0)),3,15); nv+=1; sub(d,r,f'long mpc>={th}')
print('without mo>0 / without pos')
d,g,s,r,k=ev(L((F['mpc']>=.6)),3,15); nv+=1; sub(d,r,'long mpc>=.6 (no mo cond)')
d,g,s,r,k=ev(L((F['mpc']>=.6)&(F['mo']>0),0),3,15); nv+=1; sub(d,r,'long mpc>=.6 mo>0 no pos filter')
for p in (.8,.95): d,g,s,r,k=ev(L((F['mpc']>=.6)&(F['mo']>0),p),3,15); nv+=1; sub(d,r,f'long mpc>=.6 mo>0 pos>={p}')
print('mirror shorts')
for th in (.4,.6,.8,1.): d,g,s,r,k=ev(Sh((F['mpc']<=-th)&(F['mo']<0)),3,15); nv+=1; sub(d,r,f'short mpc<=-{th}')
print('F1 = long: (rsi15>=75 | mpc>=.6&mo>0) & pos>=.9 ; cap/cool')
C1=L(A|((F['mpc']>=.6)&(F['mo']>0)))
for cap,cool in ((1,0),(2,15),(3,0),(3,15),(3,30),(5,15),(9,15)): d,g,s,r,k=ev(C1,cap,cool); nv+=1; sub(d,r,f'F1 cap{cap} cool{cool}')
d,g,s,r,k=ev(C1,3,15); yy=y[d]; print('F1 by year',{int(v):(int((yy==v).sum()),round(100*(r[yy==v]>0).mean()),round(float(r[yy==v].sum()),1)) for v in range(2016,2025)})
for i in range(3): sub(d[k==i],r[k==i],f'F1 trade #{i+1} of day')
tm=GRID[g]
for a,b in ((T(9,35),T(10)),(T(10),T(11)),(T(11),T(12)),(T(12),T(13)),(T(13),T(14,1))): m=(tm>=a)&(tm<b); sub(d[m],r[m],f'F1 entry {(a-360)//60}:{a%60:02d}')
for lab,m in (('tr20 up',D['tr20'][d]>0),('tr20 down',D['tr20'][d]<0),('gap>.1',D['gap'][d]>.1),('gap<=.1',D['gap'][d]<=.1),('atrp<.5',D['atrp'][d]<.5),('atrp>=.5',D['atrp'][d]>=.5),('prev day up',D['pd'][d]>0),('prev day down',D['pd'][d]<0)): sub(d[m],r[m],'F1 '+lab)
for dw in range(5): m=D['dow'][d]==dw; sub(d[m],r[m],f'F1 dow{dw}')
print('F1 with other exits')
for sl,tp in ((.2,.2),(.25,.2),(.15,.12),(.3,.3)):
    R2,X2=np.load(f'oc_{sl}_{tp}.npz').values(); d,g,s,r,k=ev(C1,3,15,False,R2,X2); nv+=1; sub(d,r,f'F1 SL{sl} TP{tp}')
print('variants',nv)
