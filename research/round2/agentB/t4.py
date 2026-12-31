from t3 import *
df=pd.read_pickle('g3.pkl')
print('baseline-like reference: see t0. Focus family rsi15, tr=0, t1=15')
q=df[(df.kind=='rsi15')&(df.tr==0)&(df.t1==15)]
print(q.pivot_table(index=['th','pos','lo'],columns='cap',values=['a1','rpw1','a2','rpw2']).round(3).to_string())
def sub(d,r,lab):
    yy=y[d]; print(f'  {lab:<40}',' | '.join(f"{((yy>=a)&(yy<=b)).sum():4d} {100*(r[(yy>=a)&(yy<=b)]>0).mean():3.0f}% {r[(yy>=a)&(yy<=b)].mean():+.3f}" for a,b in PS))
print('periods:',PS)
nv=0
for th in (72,75,78,80):
    for posf in (0,.8,.9,.95,.999):
        S=sigdef('rsi15',th,posf,0,0,T(9,35),T(15)); d,g,s,r,k=ev(S,9); nv+=1; sub(d,r,f'rsi15>={th} pos>={posf} cap9 L+S')
S=sigdef('rsi15',75,.9,0,0,T(9,35),T(15)); d,g,s,r,k=ev(S,9)
print('by trade index within day'); 
for i in range(5): sub(d[k==i],r[k==i],f'k={i}')
sub(d[k>=5],r[k>=5],'k>=5')
print('long/short x trend20'); tr=D['tr20'][d]
for sd in (1,-1):
    for w in (1,-1): m=(s==sd)&(tr*sd==w); sub(d[m],r[m],f"{'long' if sd>0 else 'short'} {'with' if w>0 else 'against'} tr20")
print('by entry time'); tm=GRID[g]
for a,b in ((T(9,35),T(10)),(T(10),T(11)),(T(11),T(12)),(T(12),T(13)),(T(13),T(14)),(T(14),T(15,1))): m=(tm>=a)&(tm<b); sub(d[m],r[m],f'{(a-360)//60}:{a%60:02d}')
print('by year (train+val only)'); yy=y[d]
print({int(v):(int((yy==v).sum()),round(float(r[yy==v].sum()),1)) for v in range(2016,2025)})
print('cooldown / same-direction variants')
for cool in (0,5,15,30):
    for same in (False,True): d2,g2,s2,r2,k2=ev(S,9,cool,same); nv+=1; sub(d2,r2,f'cool{cool} same{same}')
print('unions with pos>=.9')
ex=lambda S:S*(ext(S)>=.9)
A=sigdef('rsi15',75,0,0,0,T(9,35),T(15)); B=sigdef('rsi5',75,0,0,0,T(9,35),T(15)); C=sigdef('nz',2,0,0,0,T(9,35),T(15)); C15=sigdef('nz',1.5,0,0,0,T(9,35),T(15))
def U(*a): 
    s=sum(a); return np.sign(s).astype(np.int64)
for lab,S2 in (('rsi15',A),('rsi5',B),('nz2',C),('nz1.5',C15),('rsi15|rsi5',U(A,B)),('rsi15|nz2',U(A,C)),('rsi15|rsi5|nz2',U(A,B,C)),('rsi15&nz1.5',(A*(A==C15))),('rsi15&rsi5',A*(A==B)),('rsi15 & |mpc|>.6',A*(F['mpc']*A>.6)),('rsi15 & m60>.2',A*(F['m60']*A>.2))):
    d2,g2,s2,r2,k2=ev(ex(S2).astype(np.int64),9); nv+=1; sub(d2,r2,lab+' pos.9 cap9'); print('      ',np.round(summ(d2,r2),3))
print('variants here',nv)
