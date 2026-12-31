from lib import *
np.set_printoptions(linewidth=200,precision=3,suppress=True)
M=Cur('nas'); s=cands(M)[NAME]; P=paths(M,s); H,L,C,ln=P['H'],P['L'],P['C'],P['ln']; n=len(ln)
Cf=C.copy()
for k in range(1,Cf.shape[1]):
    b=np.isnan(Cf[:,k]); Cf[b,k]=Cf[b,k-1]
mfe=np.fmax.accumulate(np.nan_to_num(H,nan=-9),1); mae=np.fmin.accumulate(np.nan_to_num(L,nan=9),1)
print('n',n,'median minutes available to 15:59',np.median(ln))
print('--- unconditional (no stops) path, ATR units, gross of exit cost; horizon | n alive | mean close | t | median close | P(close>0) | MFE q25/50/75/90 | MAE q25/50/75/90')
for hz in (5,15,30,60,120,180,240,330):
    a=ln>=hz; c=Cf[a,hz-1]; f=mfe[a,hz-1]; d=-mae[a,hz-1]
    print(f'{hz:4d} {a.sum():5d} mean{c.mean():+.4f} t{c.mean()/c.std()*a.sum()**.5:+.2f} med{np.median(c):+.4f} P+{(c>0).mean():.3f} | MFE',np.quantile(f,[.25,.5,.75,.9]).round(3),'| MAE',np.quantile(d,[.25,.5,.75,.9]).round(3))
ec=np.array([Cf[i,ln[i]-1] for i in range(n)]); ef=np.array([mfe[i,ln[i]-1] for i in range(n)]); ed=-np.array([mae[i,ln[i]-1] for i in range(n)])
print('EOD   mean%+.4f t%+.2f med%+.4f P+%.3f'%(ec.mean(),ec.mean()/ec.std()*n**.5,np.median(ec),(ec>0).mean()),'MFE',np.quantile(ef,[.1,.25,.5,.75,.9]).round(3),'MAE',np.quantile(ed,[.1,.25,.5,.75,.9]).round(3))
print('EOD mean by period:',{p:round(float(ec[(P['y']>=p[0])&(P['y']<=p[1])].mean()),4) for p in((2016,2018),(2019,2021),(2022,2024),(2025,2026))})
print('--- P(MFE>=x before MAE<=-y) first-touch matrix (bar order, ambiguous=stop first), no time limit other than EOD; rows SL y, cols TP x; value = P(tp first) / P(neither)')
xs=(.08,.12,.16,.2,.3,.4,.6,.8,1.0); ys=(.08,.12,.16,.2,.25,.3,.4,.6)
print('      '+' '.join(f'{x:>9}' for x in xs))
for y in ys:
    row=[]
    for x in xs:
        r,xk,why=go(P,y,x); row.append(f'{(why==2).mean():.2f}/{(why==0).mean():.2f}')
    print(f'{y:5} '+' '.join(f'{z:>9}' for z in row))
print('breakeven P needed incl costs (tp/(tp+sl) adj): shown as avg R instead')
for y in ys:
    print(f'{y:5} '+' '.join(f'{go(P,y,x)[0].mean():+9.3f}' for x in xs))
print('--- speed: minutes to first touch of +x (among those that touch before EOD, no stop)')
for x in (.08,.16,.3,.5):
    hit=(H>=x); a=hit.any(1); k=hit.argmax(1)[a]; print(f'+{x}: P touch {a.mean():.3f} minutes q25/50/75/90',np.quantile(k,[.25,.5,.75,.9]))
for x in (.08,.16,.2,.3,.5):
    hit=(L<=-x); a=hit.any(1); k=hit.argmax(1)[a]; print(f'-{x}: P touch {a.mean():.3f} minutes q25/50/75/90',np.quantile(k,[.25,.5,.75,.9]))
print('--- time of MFE / MAE (minute index of extreme within trade to EOD): q25/50/75', np.quantile(mfe.argmax(1)*0+np.array([np.nanargmax(H[i,:ln[i]]) for i in range(n)]),[.25,.5,.75]), np.quantile(np.array([np.nanargmin(L[i,:ln[i]]) for i in range(n)]),[.25,.5,.75]))
print('--- current exit (SL.2 TP.16): exit minute quantiles by outcome')
r,xk,why=go(P,.2,.16)
for w,nm in((2,'TP'),(1,'SL'),(0,'time')): print(nm,(why==w).sum(),'minutes q10/25/50/75/90',np.quantile(xk[why==w],[.1,.25,.5,.75,.9]), 'avgR %.3f'%r[why==w].mean())
print('MAE of eventual TP winners before TP (ATR): q50/75/90/95', np.quantile([-np.nanmin(L[i,:xk[i]+1]) for i in np.where(why==2)[0]],[.5,.75,.9,.95]).round(3))
print('MFE of eventual SL losers before SL: q50/75/90/95', np.quantile([np.nanmax(H[i,:xk[i]+1]) for i in np.where(why==1)[0]],[.5,.75,.9,.95]).round(3))
print('--- conditional drift: given trade still open (no SL.2/TP.16 hit) at minute k, remaining move close[k]->EOD in ATR, split by open PnL sign')
for k in (15,30,60,120,240):
    a=(xk>k)&(ln>k+5); rem=ec[a]-Cf[a,k]; cur=Cf[a,k]
    print(k,'n',a.sum(),'rem mean %+.4f t%+.2f'%(rem.mean(),rem.mean()/rem.std()*a.sum()**.5),'| cur>0: n%d %+.4f | cur<=0: n%d %+.4f'%((cur>0).sum(),rem[cur>0].mean(),(cur<=0).sum(),rem[cur<=0].mean()))
print('--- unconditional: after first reaching +x (close basis), further move to EOD from x (continuation vs giveback)')
for x in (.08,.16,.3,.5,.8):
    hit=(Cf>=x)&(np.arange(Cf.shape[1])[None,:]<ln[:,None]); a=hit.any(1); k=hit.argmax(1); rem=ec[a]-Cf[a,k[a]]
    print(f'+{x}: n{a.sum()} rem mean {rem.mean():+.4f} t{rem.mean()/rem.std()*a.sum()**.5:+.2f} P(rem>0) {(rem>0).mean():.3f}')
for x in (.08,.16,.3,.5):
    hit=(Cf<=-x)&(np.arange(Cf.shape[1])[None,:]<ln[:,None]); a=hit.any(1); k=hit.argmax(1); rem=ec[a]-Cf[a,k[a]]
    print(f'-{x}: n{a.sum()} rem mean {rem.mean():+.4f} t{rem.mean()/rem.std()*a.sum()**.5:+.2f} P(rem>0) {(rem>0).mean():.3f}')
print('--- by entry hour: n, EOD mean, 60m mean'); hr=(P['em']-360)//60
for h in (9,10,11): a=hr==h; print(h,a.sum(),'%+.4f'%ec[a].mean(),'%+.4f'%Cf[a,59].mean(), 'cur exit avgR %+.3f wr %.1f'%(r[a].mean(),100*(r[a]>0).mean()))
for sd in (1,-1): a=P['sd']==sd; print('side',sd,a.sum(),'EOD %+.4f'%ec[a].mean(),'cur exit avgR %+.3f wr %.1f'%(r[a].mean(),100*(r[a]>0).mean()))
