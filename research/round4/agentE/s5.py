# cross-asset: NAS vs SPX relative strength, DAX lead ; train only ; ATR net of cost, hold to 15:59 (or +120min)
from lib import *
M=load(); A=M.atr; c=M.ff; n=M.n; tr=(M.y<=2022)&np.isfinite(A)
cst=(M.cost+2*M.slip)/A
sub=[(2016,2018),(2019,2020),(2021,2022)]
def tt(x):
    x=x[np.isfinite(x)]; return (x.mean(),x.mean()/x.std()*len(x)**.5,len(x),100*(x>0).mean()) if len(x)>20 else (np.nan,np.nan,len(x),np.nan)
def other(name):
    z=np.load('/home/claude/lab/'+name+'.npz'); ix=pd.Series(np.arange(len(z['days'])),index=z['days']).reindex(M.days).values
    ok=np.isfinite(ix); C=np.full((n,1440),np.nan); C[ok]=z['c'][ix[ok].astype(int)]
    for m in range(1,1440):
        k=np.isnan(C[:,m]); C[k,m]=C[k,m-1]
    return C
S=other('spx'); Dx=other('dax'); print('spx days matched',np.isfinite(S[:,T(10)]).sum(),'dax',np.isfinite(Dx[:,T(10)]).sum())
op=T(9,30); cnt=0
ln=np.log(c); ls=np.log(S); ld=np.log(Dx)
atrp=A/M.pc
# rolling beta of NAS vs SPX daily cash returns (60d, lagged)
rn=ln[:,T(15,59)]-ln[:,op]; rs=ls[:,T(15,59)]-ls[:,op]
beta=np.full(n,np.nan)
for i in range(60,n):
    a=rn[i-60:i]; b=rs[i-60:i]; k=np.isfinite(a)&np.isfinite(b); beta[i]=(a[k]*b[k]).sum()/(b[k]*b[k]).sum() if k.sum()>30 else np.nan
print('beta median',np.nanmedian(beta))
for (hh,mm) in ((10,0),(10,30),(11,0),(12,0),(13,0),(14,0)):
    t=T(hh,mm)
    for refn,ref in (('open',op),('60m',t-60)):
        if ref<op: continue
        dn=(ln[:,t-1]-ln[:,ref])/atrp; ds=beta*(ls[:,t-1]-ls[:,ref])/atrp; rel=dn-ds   # NAS excess move in ATR units
        for endn,e in (('close',T(15,59)),('+120',min(t+120,T(15,59)))):
            fut=(c[:,e]-M.o[:,t+1])/A
            out=[]
            for nm,sg in (('rel>0 long/short',np.sign(rel)),('rel>.1',np.where(abs(rel)>.1,np.sign(rel),0)),('rel>.2',np.where(abs(rel)>.2,np.sign(rel),0)),
                          ('rel agrees w/ move>.2',np.where((abs(rel)>.1)&(np.sign(rel)==np.sign(dn))&(abs(dn)>.2),np.sign(dn),0)),('rel opposes move>.2 (follow NAS move)',np.where((np.sign(rel)!=np.sign(dn))&(abs(dn)>.2),np.sign(dn),0)),
                          ('spx moved>.2atr, nas lags (follow spx)',np.where((abs(ds)>.2)&(np.sign(rel)!=np.sign(ds))&(abs(rel)>.1),np.sign(ds),0))):
                cnt+=1; k=tr&(sg!=0); x=sg*fut-cst; m,t_,nn,wr=tt(x[k]); ts=[tt(x[k&(M.y>=a)&(M.y<=b)])[1] for a,b in sub]
                out.append(f'{nm}: {nn:4d} {wr:3.0f}% {m:+.3f} t{t_:+.1f} ({ts[0]:+.1f},{ts[1]:+.1f},{ts[2]:+.1f})')
            print(f'{hh}:{mm:02d} ref {refn} end {endn}\n   '+'\n   '.join(out))
# DAX lead: DAX move 03:00-09:30 (its own session) vs NAS same window -> NAS cash session
print('--- DAX / Europe lead')
for (a,b,nm) in ((T(3),T(9,30),'03:00-09:30'),(T(3),T(8),'03:00-08:00'),(T(8),T(9,30),'08:00-09:30'),(T(9,30),T(11,30),'09:30-11:30 (EU close)')):
    dd=(ld[:,b-1]-ld[:,a]); dn=(ln[:,b-1]-ln[:,a]); 
    sd_=pd.Series(dd).rolling(60).std().shift(1).values; sn=pd.Series(dn).rolling(60).std().shift(1).values
    rel=dd/sd_-dn/sn
    for endn,e in (('close',T(15,59)),('+120',b+120)):
        fut=(c[:,e]-M.o[:,b+1])/A; out=[]
        for nm2,sg in (('dax sign',np.sign(dd)),('dax>1sd',np.where(abs(dd/sd_)>1,np.sign(dd),0)),('dax rel nas>.5sd (nas catches up)',np.where(abs(rel)>.5,np.sign(rel),0)),('rel>1sd',np.where(abs(rel)>1,np.sign(rel),0))):
            cnt+=1; k=tr&(sg!=0); x=sg*fut-cst; m,t_,nn,wr=tt(x[k]); ts=[tt(x[k&(M.y>=y0)&(M.y<=y1)])[1] for y0,y1 in sub]
            out.append(f'{nm2}: {nn:4d} {wr:3.0f}% {m:+.3f} t{t_:+.1f} ({ts[0]:+.1f},{ts[1]:+.1f},{ts[2]:+.1f})')
        print(f'{nm} end {endn}\n   '+'\n   '.join(out))
print('variants',cnt)
