# cash-session long bias by cross-day context / calendar ; train only ; ATR net of cost
from lib import *
M=load(); A=M.atr; c=M.ff; n=M.n; tr=(M.y<=2022)&np.isfinite(A)
cst=(M.cost+2*M.slip)/A
sub=[(2016,2018),(2019,2020),(2021,2022)]
def tt(x):
    x=x[np.isfinite(x)]; return (x.mean(),x.mean()/x.std()*len(x)**.5,len(x),100*(x>0).mean()) if len(x)>20 else (np.nan,np.nan,len(x),np.nan)
prev_oc=np.r_[np.nan,((M.dc-M.do)/A)[:-1]]; prev_cc=np.r_[np.nan,np.nan,(M.dc[1:-1]-M.dc[:-2])]/A
prev2=np.r_[np.nan,prev_cc[:-1]]; prev3=np.r_[np.nan,prev2[:-1]]
loc=np.r_[np.nan,((M.dc-M.dl)/(M.dh-M.dl))[:-1]]
rg=(M.dh-M.dl); prg=np.r_[np.nan,rg[:-1]]
nr7=np.array([False]*8+[prg[i]<=np.min(prg[i-6:i+1]) for i in range(8,n)])   # yesterday narrowest of last 7
wr7=np.array([False]*8+[prg[i]>=np.max(prg[i-6:i+1]) for i in range(8,n)])
pph=np.r_[np.nan,M.ph[:-1]]; ppl=np.r_[np.nan,M.pl[:-1]]; inside=(M.ph<pph)&(M.pl>ppl)
gap=(M.o[:,T(9,30)]-M.pc)/A; opn=M.o[:,T(9,30)]
D=pd.DatetimeIndex(M.days); dom=D.day.values; ym=D.year.values*12+D.month.values
tdm=np.zeros(n,int); 
for i in range(1,n): tdm[i]=1 if ym[i]!=ym[i-1] else tdm[i-1]+1     # trading day of month (1=first)
last=np.r_[ym[1:]!=ym[:-1],False]
tom=last|(tdm<=3)
on=(opn-M.o[:,5])/A
conds={'all':np.ones(n,bool),'prev cc<0':prev_cc<0,'prev cc>0':prev_cc>0,'prev cc<-.5':prev_cc<-.5,'prev cc<-1':prev_cc<-1,'prev cc>.5':prev_cc>.5,'prev cc>1':prev_cc>1,'2 down':(prev_cc<0)&(prev2<0),'3 down':(prev_cc<0)&(prev2<0)&(prev3<0),'2 up':(prev_cc>0)&(prev2>0),'3 up':(prev_cc>0)&(prev2>0)&(prev3>0),
 'vxn>22':M.vxn>22,'vxn<=18':M.vxn<=18,'vxn>30':M.vxn>30,'loc<.25':loc<.25,'loc>.75':loc>.75,'trend20 up':M.trend[20]>0,'trend20 dn':M.trend[20]<0,'trend50 up':M.trend[50]>0,'trend50 dn':M.trend[50]<0,
 'pc<ma5':M.pc<M.ma[5],'pc>ma5':M.pc>M.ma[5],'up20 & pc<ma5':(M.trend[20]>0)&(M.pc<M.ma[5]),'up50 & 2down':(M.trend[50]>0)&(prev_cc<0)&(prev2<0),
 'mon':M.dow==0,'tue':M.dow==1,'wed':M.dow==2,'thu':M.dow==3,'fri':M.dow==4,'turn of month':tom,'not tom':~tom,'NR7 yday':nr7,'WR7 yday':wr7,'inside yday':inside,
 'gap>.3':gap>.3,'gap<-.3':gap<-.3,'gap>.6':gap>.6,'gap<-.6':gap<-.6,'open>PH':opn>M.ph,'open<PL':opn<M.pl,'gap up after down':(gap>.2)&(prev_cc<-.3),'gap dn after up':(gap<-.2)&(prev_cc>.3),'gap dn after down':(gap<-.2)&(prev_cc<-.3),'gap up after up':(gap>.2)&(prev_cc>.3)}
cnt=0
for (a,an),(b,bn) in [((T(9,31),'09:31'),(T(15,59),'15:59')),((T(10,1),'10:01'),(T(15,59),'15:59')),((T(9,31),'09:31'),(T(11),'11:00')),((T(13),'13:00'),(T(15,59),'15:59')),((T(3,1),'03:01'),(T(15,59),'15:59'))]:
    print(f'--- long {an} -> {bn}   (n wr mean t | subperiod t)')
    x0=(c[:,b]-M.o[:,a])/A
    for cn,k in conds.items():
        cnt+=1; x=x0-cst; m,t_,nn,wr=tt(x[tr&k]); ts=[tt(x[tr&k&(M.y>=y0)&(M.y<=y1)])[1] for y0,y1 in sub]
        fl=' <<<' if abs(t_)>2 and min(ts)*max(ts)>0 else ''
        print(f'{cn:<18} {nn:4d} {wr:3.0f}% {m:+.3f} t{t_:+.1f} ({ts[0]:+.1f},{ts[1]:+.1f},{ts[2]:+.1f}){fl}')
print('variants',cnt)
