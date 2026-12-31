# structural families, engine-based (R), TRAIN ONLY
from lib import *
M=load(); A=M.atr; c=M.ff; n=M.n; idx=np.arange(n); op=M.o[:,T(9,30)]
TR=((2016,2018),(2019,2020),(2021,2022),(2016,2022),(2023,2024))
EX=((.35,.40),(.30,9.),(.20,.20))
cnt=0; rows=[]
def ev(name,sig,end=T(15,59)):
    global cnt
    for sl,tp in EX:
        r,x=run(M,sig,sl*A,tp*A,end); cnt+=1; z=[st(r[(M.y>=a)&(M.y<=b)]) for a,b in TR]
        rows.append((name,sl,tp,z[3]['n'],z[3]['wr'],z[3]['avg'],z[3]['t'],z[0]['avg'],z[1]['avg'],z[2]['avg'],z[3]['avg']*z[3]['n']/7/52,z[4]['avg'],z[4]['n'],z[4]['t']))
def mk(t,s,delay=1): return market(M,np.where(s!=0,t,-1),s.astype(float),delay)
def first(cond,a): k=cond.any(1); return np.where(k,cond.argmax(1)+a+1,-1)
# U: efficiency ratio trend day
for (hh,mm) in ((11,30),(12,30),(13,30)):
    t=T(hh,mm); seg=c[:,T(9,30)-1:t][:, ::5]; net=seg[:,-1]-seg[:,0]; path=np.abs(np.diff(seg,axis=1)).sum(1); er=np.abs(net)/path; mv=net/A
    for th in (.3,.4,.5):
        ev(f'U ER>{th} mv>.3 {hh}:{mm:02d} mom',mk(t,np.where((er>th)&(abs(mv)>.3),np.sign(mv),0)))
    ev(f'U ER<.15 mv>.3 {hh}:{mm:02d} mom',mk(t,np.where((er<.15)&(abs(mv)>.3),np.sign(mv),0)))
    ev(f'U ER<.15 mv>.3 {hh}:{mm:02d} fade',mk(t,np.where((er<.15)&(abs(mv)>.3),-np.sign(mv),0)))
# V: quiet-day fade: at t0 the cash range so far < q ATR ; afterwards first 1-min close beyond range hi/lo by 0 -> fade (and breakout version)
for (hh,mm) in ((11,0),(12,0),(13,0)):
    t0=T(hh,mm); hi=np.nanmax(M.h[:,T(9,30):t0],1); lo=np.nanmin(M.l[:,T(9,30):t0],1); w=(hi-lo)/A
    C=c[:,t0:T(15)]
    for q in (.5,.7):
        ok=(w<q)[:,None]
        u=first((C>hi[:,None])&ok,t0); d=first((C<lo[:,None])&ok,t0); uu=np.where(u<0,9999,u); dd=np.where(d<0,9999,d); dec=np.minimum(uu,dd); s=np.where(dec==9999,0,np.where(uu<dd,1,-1))
        ev(f'V quiet<{q} at {hh}:00 breakout follow',market(M,np.where(dec==9999,-1,dec),s.astype(float)))
        ev(f'V quiet<{q} at {hh}:00 breakout fade',market(M,np.where(dec==9999,-1,dec),-s.astype(float)))
    for q in (1.0,):
        ok=(w>q)[:,None]
        u=first((C>hi[:,None])&ok,t0); d=first((C<lo[:,None])&ok,t0); uu=np.where(u<0,9999,u); dd=np.where(d<0,9999,d); dec=np.minimum(uu,dd); s=np.where(dec==9999,0,np.where(uu<dd,1,-1))
        ev(f'V wide>{q} at {hh}:00 breakout follow',market(M,np.where(dec==9999,-1,dec),s.astype(float)))
        ev(f'V wide>{q} at {hh}:00 breakout fade',market(M,np.where(dec==9999,-1,dec),-s.astype(float)))
# T: 08:30 news reaction
r5=(c[:,T(8,35)-1]-c[:,T(8,30)-1])/A; r60=(c[:,T(9,30)-1]-c[:,T(8,30)-1])/A
for th in (.1,.2):
    ev(f'T news 5m>{th} follow at 08:36',mk(T(8,35),np.where(abs(r5)>th,np.sign(r5),0)),T(9,30))
    ev(f'T news 5m>{th} follow at 09:31',mk(T(9,30),np.where(abs(r5)>th,np.sign(r5),0)))
    ev(f'T news 5m>{th} fade at 09:31',mk(T(9,30),np.where(abs(r5)>th,-np.sign(r5),0)))
    ev(f'T premkt 8:30-9:30>{th+.1:.1f} follow 09:31',mk(T(9,30),np.where(abs(r60)>th+.1,np.sign(r60),0)))
    ev(f'T news 5m>{th}, 10:00 confirms -> follow',mk(T(10),np.where((abs(r5)>th)&(np.sign(c[:,T(10)-1]-op)==np.sign(r5)),np.sign(r5),0)))
    ev(f'T news 5m>{th}, 10:00 opposes -> follow cash',mk(T(10),np.where((abs(r5)>th)&(np.sign(c[:,T(10)-1]-op)==-np.sign(r5)),-np.sign(r5),0)))
# SQ: midday squeeze: 60-min range (t-60..t) < q*ATR at t in 11:30..14:00 step 30 -> first breakout of that range in next 60 min
for q in (.10,.15):
    best=np.full(n,9999); side=np.zeros(n)
    for t in range(T(11,30),T(14,1),30):
        hi=np.nanmax(M.h[:,t-60:t],1); lo=np.nanmin(M.l[:,t-60:t],1); ok=((hi-lo)/A<q)[:,None]; C=c[:,t:t+60]
        u=first((C>hi[:,None])&ok,t); d=first((C<lo[:,None])&ok,t); uu=np.where(u<0,9999,u); dd=np.where(d<0,9999,d); dec=np.minimum(uu,dd); s=np.where(dec==9999,0,np.where(uu<dd,1,-1))
        k=(dec<best); side=np.where(k,s,side); best=np.where(k,dec,best)
    ev(f'SQ 60m range<{q} breakout follow',market(M,np.where(best==9999,-1,best),side.astype(float)))
    ev(f'SQ 60m range<{q} breakout fade',market(M,np.where(best==9999,-1,best),-side.astype(float)))
    mvo=np.sign(c[idx,np.clip(best-1,0,1439)]-op)
    ev(f'SQ 60m range<{q} breakout in day direction',market(M,np.where((best!=9999)&(side==mvo),best,-1),side.astype(float)))
# ND: N-day high/low breakout during cash session (first 1-min close beyond)
for N in (5,20):
    hh_=np.array([np.nan if i<N else M.dh[i-N:i].max() for i in range(n)]); ll_=np.array([np.nan if i<N else M.dl[i-N:i].min() for i in range(n)])
    C=c[:,T(9,30):T(15)]; ins=(op<hh_)&(op>ll_)
    u=first((C>hh_[:,None])&ins[:,None],T(9,30)); d=first((C<ll_[:,None])&ins[:,None],T(9,30)); uu=np.where(u<0,9999,u); dd=np.where(d<0,9999,d); dec=np.minimum(uu,dd); s=np.where(dec==9999,0,np.where(uu<dd,1,-1))
    ev(f'ND {N}d hi/lo breakout follow',market(M,np.where(dec==9999,-1,dec),s.astype(float))); ev(f'ND {N}d hi/lo breakout fade',market(M,np.where(dec==9999,-1,dec),-s.astype(float)))
    ev(f'ND {N}d high breakout long only',market(M,np.where(s>0,dec,-1),np.where(s>0,1.,0.))); ev(f'ND {N}d low break buy (fade)',market(M,np.where(s<0,dec,-1),np.where(s<0,1.,0.)))
    ev(f'ND open above {N}d high -> long 10:00',mk(T(10),np.where(op>hh_,1,0))); ev(f'ND open below {N}d low -> long 10:00',mk(T(10),np.where(op<ll_,1,0)))
# SEAS: same-interval seasonality
for (a,b,nm) in ((T(15,30),T(15,59),'15:30-16:00'),(T(15),T(15,59),'15:00-16:00'),(T(9,30),T(10),'09:30-10:00'),(T(14),T(15),'14:00-15:00')):
    ret=c[:,b]-c[:,a-1]; p=np.r_[np.nan,ret[:-1]]; p5=pd.Series(ret).rolling(5).mean().shift(1).values
    ev(f'SEAS {nm} sign of yesterday',mk(a,np.nan_to_num(np.sign(p))),b); ev(f'SEAS {nm} sign of 5d mean',mk(a,np.nan_to_num(np.sign(p5))),b)
# HV: high-VXN regime (VXN>30): reversed current signal, dip-buy / fade vs open
r0,x0,s0=current(M); em,sd,px=cands(M)['ENS r15+m10+m11']; hv=M.vxn>30
ev('HV vxn>30 current signal (follow)',market(M,np.where(hv&(em>=0),em-1,-1),np.where(hv,sd,0.)))
ev('HV vxn>30 current signal reversed',market(M,np.where(hv&(em>=0),em-1,-1),np.where(hv,-sd,0.)))
for (hh,th) in ((11,.4),(12,.5),(13,.5)):
    mv=(c[:,T(hh)-1]-op)/A
    ev(f'HV vxn>30 fade move from open>{th} at {hh}:00',mk(T(hh),np.where(hv&(abs(mv)>th),-np.sign(mv),0)))
    ev(f'LV vxn<=18 fade move from open>{th} at {hh}:00',mk(T(hh),np.where((M.vxn<=18)&(abs(mv)>th),-np.sign(mv),0)))
d=pd.DataFrame(rows,columns='name sl tp n wr avg tstat a1618 a1920 a2122 Rwk v_avg v_n v_t'.split())
print('variants',cnt,'share avg>0',(d.avg>0).mean(),'share all 3 subperiods>0',((d.a1618>0)&(d.a1920>0)&(d.a2122>0)).mean(),' |t|>2:',(abs(d.tstat)>2).sum())
g=d.groupby('name',sort=False).agg(n=('n','max'),wr=('wr','mean'),avg=('avg','mean'),t=('tstat','mean'),tmax=('tstat','max'),a1618=('a1618','mean'),a1920=('a1920','mean'),a2122=('a2122','mean'),Rwk=('Rwk','mean'))
print(g.round(3).to_string()); d.to_pickle('v_s7.pkl')
