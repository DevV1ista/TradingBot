from fam import *; import itertools, pandas as pd
G=Cur('gold'); N=Mkt('nas'); rows=[]
def add(nm,sig,end,sls=(.12,.18,.25,.35),qs=(.6,.8,1,1.5,2,3)):
    for fn,m in filters(G,sig[1]).items():
        s=apply(sig,m)
        for a,q in itertools.product(sls,qs):
            r,x=run(G,s,a*G.atr,a*q*G.atr,end); p=per(G,r); 
            if p[0]['n']>150: rows.append((nm,fn,a,q)+tuple(v for z in p[:2] for v in(z['n'],z['wr'],z['avg'],z['t'])))
n=G.n
for (h1,h2,dl,eh) in itertools.product((18,19,20,22,0),(1,2,3,4,7,8),(120,240,420),(12,14,16)):
    a,b=T(h1),T(h2)
    if b-a<60: continue
    hi,lo=rng(G,a,b); w=(hi-lo)/G.atr
    for lab,ok in(('w<.4',w<.4),('w.4-.8',(w>=.4)&(w<.8)),('any',w>0)):
        em=np.empty(n,np.int64); sd=np.empty(n); px=np.empty(n)
        end=min(T(eh),T(15,59)); stopfill(G.o,G.h,G.l,np.where(ok,hi,np.nan),np.where(ok,lo,np.nan),b,min(b+dl,end-30),em,sd,px,G.slip)
        add(f'brk {h1}-{h2} {lab} dl{dl} end{eh}',(em,sd,px),end)
d=pd.DataFrame(rows,columns='sig filt sl q n1 wr1 a1 t1 n2 wr2 a2 t2'.split()); d.to_pickle('g2.pkl')
print(len(d),'train>0',(d.a1>0).mean(),'val>0',(d.a2>0).mean(),'corr',d.a1.corr(d.a2,method='spearman'))
for th in(1,1.5,2,2.5): k=d[d.t1>th]; print('t1>',th,len(k),'val avg',k.a2.mean(),'share>0',(k.a2>0).mean())
print(d[d.wr1>54].sort_values('t1',ascending=False).drop_duplicates(['sig','filt']).head(12).round(3).to_string())
print(d.groupby('q')[['a1','wr1','a2','wr2']].mean().round(3).to_string())
