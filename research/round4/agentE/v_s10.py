# opposite-regime ideas + stop-and-reverse + open-direction alternation, TRAIN ONLY
from lib import *
M=load(); A=M.atr; c=M.ff; n=M.n; idx=np.arange(n); op=M.o[:,T(9,30)]
TR=((2016,2018),(2019,2020),(2021,2022),(2016,2022),(2023,2024))
cnt=0; rows=[]
def ev(name,sig,end=T(15,59),EX=((.35,.40),(.30,9.),(.20,.20))):
    global cnt
    for sl,tp in EX:
        r,x=run(M,sig,sl*A,tp*A,end); cnt+=1; z=[st(r[(M.y>=a)&(M.y<=b)]) for a,b in TR]
        rows.append((name,sl,tp,z[3]['n'],z[3]['wr'],z[3]['avg'],z[3]['t'],z[0]['avg'],z[1]['avg'],z[2]['avg'],z[3]['avg']*z[3]['n']/7/52,z[4]['avg'],z[4]['n'],z[4]['t']))
def mk(t,s,delay=1): return market(M,np.where(s!=0,t,-1),s.astype(float),delay)
r0,x0,s0=current(M); em0,sd0,_=s0; raw=cands(M)['ENS r15+m10+m11']; emr=raw[0]
lowv=~(M.vxn>30)
for (hh,mm) in ((12,0),(13,0),(14,0)):
    t=T(hh,mm); nos=lowv&((emr<0)|(emr>t)); mv=(c[:,t-1]-op)/A; mvp=(c[:,t-1]-M.pc)/A; m60=(c[:,t-1]-c[:,t-61])/A
    hi=np.nanmax(M.h[:,T(9,30):t],1); lo=np.nanmin(M.l[:,T(9,30):t],1); pos=(c[:,t-1]-lo)/(hi-lo)
    for th in (.1,.2):
        ev(f'Q no-signal day {hh}:00 fade move from open>{th}',mk(t,np.where(nos&(abs(mv)>th),-np.sign(mv),0)))
        ev(f'Q no-signal day {hh}:00 follow move from open>{th}',mk(t,np.where(nos&(abs(mv)>th),np.sign(mv),0)))
    ev(f'Q no-signal day {hh}:00 fade range position (top/bottom 20%)',mk(t,np.where(nos&(pos>.8),-1,np.where(nos&(pos<.2),1,0))))
    ev(f'Q no-signal day {hh}:00 fade move vs prev close>.2',mk(t,np.where(nos&(abs(mvp)>.2),-np.sign(mvp),0)))
    ev(f'Q no-signal day {hh}:00 long only',mk(t,np.where(nos,1,0)))
# stop-and-reverse / re-entry after current-rule exit before 13:30
lost=np.isfinite(r0)&(r0<-.5)&(x0<T(13,30)); won=np.isfinite(r0)&(r0>.5)&(x0<T(13,30))
ev('SAR after current stop-out: reverse',market(M,np.where(lost,x0+1,-1),np.where(lost,-sd0,0.)))
ev('SAR after current stop-out: re-enter same',market(M,np.where(lost,x0+1,-1),np.where(lost,sd0,0.)))
ev('SAR after current TP: re-enter same',market(M,np.where(won,x0+1,-1),np.where(won,sd0,0.)))
ev('SAR after current TP: reverse',market(M,np.where(won,x0+1,-1),np.where(won,-sd0,0.)))
for d in (30,60):
    ev(f'SAR after current stop-out +{d}min: reverse',market(M,np.where(lost,x0+d,-1),np.where(lost,-sd0,0.)))
    ev(f'SAR after current TP +{d}min: same',market(M,np.where(won,x0+d,-1),np.where(won,sd0,0.)))
# alternation of opening direction
for (a,b,nm) in ((T(9,30),T(10),'09:30-10:00'),(T(9,30),T(10,30),'09:30-10:30'),(T(9,30),T(9,45),'09:30-09:45')):
    ret=c[:,b-1]-M.o[:,a]; p=np.r_[np.nan,ret[:-1]]/A
    for th in (0,.15,.3):
        ev(f'ALT fade yesterday {nm} dir >{th}',mk(a,np.nan_to_num(np.where(abs(p)>th,-np.sign(p),0))),b,EX=((.35,.40),(.30,9.),(.20,.20),(.5,9.)))
        ev(f'ALT fade yesterday {nm} dir >{th} hold to close',mk(a,np.nan_to_num(np.where(abs(p)>th,-np.sign(p),0))),T(15,59),EX=((.35,.40),(.5,9.)))
d=pd.DataFrame(rows,columns='name sl tp n wr avg tstat a1618 a1920 a2122 Rwk v_avg v_n v_t'.split())
print('variants',cnt,'share avg>0',(d.avg>0).mean(),'all3>0',((d.a1618>0)&(d.a1920>0)&(d.a2122>0)).mean(),'t>2:',(d.tstat>2).sum())
g=d.groupby('name',sort=False).agg(n=('n','max'),wr=('wr','mean'),avg=('avg','mean'),t=('tstat','mean'),tmax=('tstat','max'),a1618=('a1618','mean'),a1920=('a1920','mean'),a2122=('a2122','mean'),Rwk=('Rwk','mean'))
print(g.round(3).to_string()); d.to_pickle('v_s10.pkl')
print(d[d.name.str.startswith('ALT fade yesterday 09:30-10:00')].round(3).to_string())
