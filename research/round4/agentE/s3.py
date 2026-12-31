# overnight long drift and conditioning; train only; ATR units net of cost (x1 and x2 cost)
from lib import *
M=load(); A=M.atr; c=M.ff; n=M.n; tr=(M.y<=2022)&np.isfinite(A)
cst=(M.cost+2*M.slip)/A
sub=[(2016,2018),(2019,2020),(2021,2022)]
def tt(x):
    x=x[np.isfinite(x)]; return (x.mean(),x.mean()/x.std()*len(x)**.5,len(x),100*(x>0).mean()) if len(x)>20 else (np.nan,np.nan,len(x),np.nan)
prev_oc=np.r_[np.nan,((M.dc-M.do)/A)[:-1]]; prev_cc=np.r_[np.nan,np.nan,(M.dc[1:-1]-M.dc[:-2])]/A
prev2=np.r_[np.nan,prev_cc[:-1]]
loc=np.r_[np.nan,((M.dc-M.dl)/(M.dh-M.dl))[:-1]]
lasth=np.r_[np.nan,((c[:,T(16)-1]-c[:,T(15)-1])/A)[:-1]]
conds={'all':np.ones(n,bool),'prev cc<0':prev_cc<0,'prev cc>0':prev_cc>0,'prev cc<-.5':prev_cc<-.5,'prev cc<-1':prev_cc<-1,'prev cc>.5':prev_cc>.5,'prev cc>1':prev_cc>1,'2 down':(prev_cc<0)&(prev2<0),'2 up':(prev_cc>0)&(prev2>0),
 'vxn>22':M.vxn>22,'vxn<=18':M.vxn<=18,'vxn>30':M.vxn>30,'loc<.25':loc<.25,'loc>.75':loc>.75,'lasth<-.15':lasth<-.15,'lasth>.15':lasth>.15,'trend20 up':M.trend[20]>0,'trend20 dn':M.trend[20]<0,'mon':M.dow==0,'tue':M.dow==1,'wed':M.dow==2,'thu':M.dow==3,'fri':M.dow==4}
print('dow check', np.unique(M.dow,return_counts=True), M.days[:3], M.dow[:3])
cnt=0
for (a,an),(b,bn) in [((5,'18:05'),(T(3),'03:00')),((5,'18:05'),(T(9,29),'09:29')),((T(0),'00:00'),(T(3),'03:00')),((T(1),'01:00'),(T(3,30),'03:30')),((T(20),'20:00'),(T(3),'03:00')),((T(3),'03:00'),(T(9,29),'09:29')),((T(4),'04:00'),(T(8,29),'08:29'))]:
    print(f'--- long {an} -> {bn}   (n wr mean t | subperiod t | mean@2xcost)')
    x0=(c[:,b]-M.o[:,a])/A
    for cn,k in conds.items():
        cnt+=1; x=x0-cst; m,t_,nn,wr=tt(x[tr&k]); ts=[tt(x[tr&k&(M.y>=y0)&(M.y<=y1)])[1] for y0,y1 in sub]
        print(f'{cn:<12} {nn:4d} {wr:3.0f}% {m:+.3f} t{t_:+.1f} ({ts[0]:+.1f},{ts[1]:+.1f},{ts[2]:+.1f})  2x:{m-np.nanmean(cst):+.3f}')
print('variants',cnt)
