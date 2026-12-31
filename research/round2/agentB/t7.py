from t3 import *
Mc=Cur('nas')
# classic noise band: 30-min checkpoints 10:00..15:30, hold while outside band, exit at band re-entry or 15:59
cp=np.arange(T(10),T(15,31),30); op=M.o[:,T(9,30)]; P=M.ff[:,cp-1]; am=np.abs(P/op[:,None]-1); sg=np.full(am.shape,np.nan)
for i in range(14,M.n): sg[i]=am[i-14:i].mean(0)
@njit(cache=True)
def nb(o,ff,cp,P,sg,op,pc,atr,cost,slip,mult,longonly,stopatr):
    D=[];Rr=[];S=[]
    for i in range(len(op)):
        if not np.isfinite(atr[i]) or not np.isfinite(sg[i,0]) or not np.isfinite(pc[i]): continue
        pos=0; e=0.
        for j in range(len(cp)):
            ub=max(op[i],pc[i])*(1+mult*sg[i,j]); lb=min(op[i],pc[i])*(1-mult*sg[i,j]); p=P[i,j]
            want=1 if p>ub else (-1 if p<lb else 0)
            if longonly and want<0: want=0
            px=o[i,cp[j]+1]
            if not np.isfinite(px): px=ff[i,cp[j]]
            if pos!=0 and want!=pos:
                D.append(i); Rr.append(((px-e)*pos-2*slip[i]-cost[i])/atr[i]); S.append(pos); pos=0
            if pos==0 and want!=0: pos=want; e=px
        if pos!=0:
            px=ff[i,cp[-1]+29+0]  # 15:59 close
            D.append(i); Rr.append(((px-e)*pos-2*slip[i]-cost[i])/atr[i]); S.append(pos)
    return np.array(D),np.array(Rr),np.array(S)
print('classic noise band, P&L in ATR units per trade (divide by 0.2 for R-equivalent at 0.2 ATR risk; no hard stop)')
for mult in (1.,1.5):
    for lo in (False,True):
        d,r,s=nb(M.o,M.ff,cp,P,sg,op,M.pc,M.atr,Mc.cost,Mc.slip,mult,lo,0.); yy=y[d]
        print(f'mult{mult} longonly{lo}',' | '.join(f"{((yy>=a)&(yy<=b)).sum():4d} {100*(r[(yy>=a)&(yy<=b)]>0).mean():3.0f}% {r[(yy>=a)&(yy<=b)].mean():+.4f} t{st(r[(yy>=a)&(yy<=b)])['t']:+.1f}" for a,b in PS))
# F2 two-sided and delay sensitivity (train/val only)
def sub(d,r,lab):
    yy=y[d]; print(f'  {lab:<40}',' | '.join(f"{((yy>=a)&(yy<=b)).sum():4d} {100*(r[(yy>=a)&(yy<=b)]>0).mean():3.0f}% {r[(yy>=a)&(yy<=b)].mean():+.3f}" for a,b in PS),' R/wk %.2f %.2f td %.1f %.1f'%tuple(np.array(summ(d,r))[[5,11,3,9]]))
tw=((GRID<=T(14)))[None,:]*ok[:,None]
LG=((F['rsi15']>=75)|((F['mpc']>=.6)&(F['mo']>0)))&(F['pos']>=.9)&tw
SH=((F['mpc']<=-.6)&(F['mo']<0))&(F['pos']<=.1)&tw
F1=LG.astype(np.int64); F2=(LG*1-SH*1).astype(np.int64)
np.savez('final_sig.npz',F1=F1,F2=F2)
d,g,s,r,k=ev(F1,3,15); sub(d,r,'F1 long only'); d,g,s,r,k=ev(F2,3,15); sub(d,r,'F2 long+short'); sub(d[s<0],r[s<0],'  F2 shorts'); yy=y[d]
print('F2 by year',{int(v):(int((yy==v).sum()),round(float(r[yy==v].sum()),1)) for v in range(2016,2025)})
for dl in (0,2,3):
    R2,X2=outcomes(Mc,.2,.16,dl); np.savez(f'oc_d{dl}.npz',R=R2,X=X2)
    for nm,S in (('F1',F1),('F2',F2)): d,g,s,r,k=ev(S,3,15,False,R2,X2); sub(d,r,f'{nm} delay {dl}')
