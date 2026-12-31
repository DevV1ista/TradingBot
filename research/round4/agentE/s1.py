from lib import *
M=load(); A=M.atr; c=M.ff; n=M.n
tr=(M.y<=2022)&np.isfinite(A)
pts=[('18:00',1),('20:00',T(20)),('00:00',T(0)),('03:00',T(3)),('04:00',T(4)),('07:00',T(7)),('08:30',T(8,30)),('09:30',T(9,30)),('10:00',T(10)),('10:30',T(10,30)),('11:30',T(11,30)),('13:00',T(13)),('14:00',T(14)),('15:00',T(15)),('15:30',T(15,30)),('16:00',T(16))]
P={k:c[:,t-1] for k,t in pts}; P['18:00']=M.o[:,0]
for k in P: P[k]=np.where(np.isfinite(P[k]),P[k],np.nan)
names=[k for k,_ in pts]
seg={}
for i in range(len(names)-1): seg[f'{names[i]}-{names[i+1]}']=(P[names[i+1]]-P[names[i]])/A
ext={'pc-18:00':(P['18:00']-M.pc)/A,'ON 18:00-09:30':(P['09:30']-P['18:00'])/A,'gap pc-09:30':(P['09:30']-M.pc)/A,'pc-10:00':(P['10:00']-M.pc)/A,'09:30-15:30':(P['15:30']-P['09:30'])/A,'pc-15:30':(P['15:30']-M.pc)/A,'pc-15:00':(P['15:00']-M.pc)/A,'10:00-15:30':(P['15:30']-P['10:00'])/A,'04:00-09:30':(P['09:30']-P['04:00'])/A,'03:00-09:30':(P['09:30']-P['03:00'])/A,
 '09:30-16:00':(P['16:00']-P['09:30'])/A,'15:00-16:00':(P['16:00']-P['15:00'])/A,'10:00-16:00':(P['16:00']-P['10:00'])/A,'13:00-16:00':(P['16:00']-P['13:00'])/A,'18:00-03:00':(P['03:00']-P['18:00'])/A}
prevcash=np.r_[np.nan,((P['16:00']-P['09:30'])/A)[:-1]]; prevcc=np.r_[np.nan,np.nan,(M.dc[1:-1]-M.dc[:-2])]/A
prevloc=np.r_[np.nan,((M.dc-M.dl)/(M.dh-M.dl))[:-1]]-.5; prevlast=np.r_[np.nan,((P['16:00']-P['15:00'])/A)[:-1]]
ext.update({'PREV cash oc':prevcash,'PREV c-c':prevcc,'PREV closeloc':prevloc,'PREV lasthour':prevlast})
seg.update(ext)
def tt(x):
    x=x[np.isfinite(x)]; return (x.mean(),x.mean()/x.std()*len(x)**.5,len(x)) if len(x)>20 else (np.nan,np.nan,len(x))
print('== unconditional drift per segment (ATR units), train by subperiod: mean / t')
sub=[(2016,2018),(2019,2020),(2021,2022)]
for k,v in seg.items():
    if k.startswith('PREV'): continue
    print(f'{k:<14}',' | '.join('%+.4f t%+.1f'%tt(v[tr&(M.y>=a)&(M.y<=b)])[:2] for a,b in sub),' ALL %+.4f t%+.1f'%tt(v[tr])[:2],' absmean %.3f'%np.nanmean(abs(v[tr])))
print('\n== predictor sign -> target (mean of sign(pred)*target), train; t by subperiod')
pairs=[]
order=list(seg.keys())
tg=['08:30-09:30','09:30-10:00','10:00-10:30','10:30-11:30','11:30-13:00','13:00-14:00','14:00-15:00','15:00-15:30','15:30-16:00','09:30-15:30','10:00-15:30','ON 18:00-09:30','18:00-20:00','03:00-04:00','04:00-07:00','07:00-08:30','03:00-09:30','15:00-16:00','13:00-16:00','09:30-16:00','18:00-03:00']
pr=['PREV cash oc','PREV c-c','PREV closeloc','PREV lasthour','pc-18:00','18:00-20:00','18:00-03:00','20:00-00:00','00:00-03:00','03:00-04:00','04:00-07:00','07:00-08:30','08:30-09:30','ON 18:00-09:30','gap pc-09:30','04:00-09:30','09:30-10:00','pc-10:00','10:00-10:30','10:30-11:30','11:30-13:00','13:00-14:00','14:00-15:00','15:00-15:30','09:30-15:30','pc-15:30','pc-15:00','10:00-15:30']
def endmin(k):
    k=k.split()[-1]; b=k.split('-')[-1]; return {'18:00':0}.get(b, None) if ':' not in b else (int(b[:2])-18)%24*60+int(b[3:])
def startmin(k):
    k=k.split()[-1]; a=k.split('-')[0]; return (int(a[:2])-18)%24*60+int(a[3:])
rows=[]
for p in pr:
    pe=-1 if p.startswith('PREV') else (0 if p=='pc-18:00' else endmin(p))
    for t_ in tg:
        if startmin(t_)<pe: continue
        x=np.sign(seg[p])*seg[t_]
        a=[tt(x[tr&(M.y>=a)&(M.y<=b)])[1] for a,b in sub]; m,t,_=tt(x[tr])
        # big predictor only (|pred| above train median)
        med=np.nanmedian(abs(seg[p][tr])); mb,tb,_=tt(x[tr&(abs(seg[p])>med)])
        rows.append((p,t_,m,t,*a,mb,tb))
d=pd.DataFrame(rows,columns='pred target mean t t1618 t1920 t2122 meanBig tBig'.split())
print(len(d),'pairs; |t|>2:',(abs(d.t)>2).sum(),' expected by chance ~',round(len(d)*.0455,1))
print(d[(abs(d.t)>1.8)|(abs(d.tBig)>2.2)].round(3).to_string())
d.to_pickle('s1.pkl')
