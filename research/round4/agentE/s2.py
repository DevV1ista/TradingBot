# late-day momentum: sign(move ref->t) predicts t->15:59 ; train only, raw ATR returns net of cost (no stop)
from lib import *
M=load(); A=M.atr; c=M.ff; n=M.n; tr=(M.y<=2022)&np.isfinite(A); op=M.o[:,T(9,30)]
cst=(M.cost+2*M.slip)/A
sub=[(2016,2018),(2019,2020),(2021,2022)]
def tt(x):
    x=x[np.isfinite(x)]; return (x.mean(),x.mean()/x.std()*len(x)**.5,len(x),100*(x>0).mean()) if len(x)>20 else (np.nan,np.nan,len(x),np.nan)
cnt=0
refs={'open':lambda t:op,'10:00':lambda t:c[:,T(10)-1],'pc':lambda t:M.pc,'12:00':lambda t:c[:,T(12)-1],'60m':lambda t:c[:,t-61],'30m':lambda t:c[:,t-31],'13:00':lambda t:c[:,T(13)-1]}
for (hh,mm) in ((14,30),(15,0),(15,15),(15,30),(15,40),(15,45),(15,50)):
    t=T(hh,mm); ex=c[:,T(15,59)]; en=M.o[:,t+1]
    for rn,rf in refs.items():
        mv=(c[:,t-1]-rf(t))/A
        out=[]
        for th in (0,.2,.4,.6,.8,1.0):
            k=tr&(abs(mv)>th); x=np.sign(mv)*(ex-en)/A-cst; cnt+=1
            m,t_,nn,wr=tt(x[k]); ts=[tt(x[k&(M.y>=a)&(M.y<=b)])[1] for a,b in sub]
            out.append(f'{nn:4d} {wr:3.0f}% {m:+.3f} t{t_:+.1f} ({ts[0]:+.1f},{ts[1]:+.1f},{ts[2]:+.1f})')
        print(f'{hh}:{mm:02d} vs {rn:<5}',' | '.join(out))
print('variants',cnt)
