from s1 import *
import warnings; warnings.filterwarnings('ignore')
P=[(1986,1998),(1999,2012)]; cnt=0
one=np.ones(n,int); upd=(ret>0); dnd=(ret<0); tr200=C>m200
def pr(name,res):
    global cnt; cnt+=1; s=stats(res,1986,2012) if 'ON' not in name and 'OC' not in name else stats(res,1999,2012)
    print(line(name,res,P),' | R/y/|dd| %.2f'%(s['Ryr']/abs(s['ddR'])) if s['n']>3 else '')
print('--- benchmark buy&hold (daily 3-sigma stop reset, re-enter next day), financing charged')
pr('B&H ds k3',run(one,3,ds=True,nolock=True)); pr('B&H ds k5',run(one,5,ds=True,nolock=True))
print('--- overnight (close->next open), mode 1; only 1999+ has opens')
for nm,s in (('all',one),('after down day',dnd),('after up day',upd),('>ma200',tr200),('<ma200',~tr200),('rsi2<10',r2<10),('rsi2<25',r2<25),('ibs<.2',ibs<.2),('dn3',streak>=3),('Mon-Thu',dow<4),('Fri',dow==4)):
    pr('ON '+nm,run(s.astype(int),3,mode=1))
print('--- overnight gross of financing check: all nights mean ret %')
g=np.where(src>=1,np.r_[np.nan,O[1:]/C[:-1]-1],np.nan); oc=np.where(src>=1,C/O-1,np.nan)
for a,b in ((1999,2012),):
    k=pm(a,b); print(a,b,'mean overnight %.4f%%  mean open-to-close %.4f%%  cost+fin per night ~%.4f%%'%(100*np.nanmean(g[k]),100*np.nanmean(oc[k]),100*(COST+2*SLIP+FIN*1.45)))
print('--- turn of month: long from decision on trading day -a (1=last day of month) to decision on trading day +b')
tdm=np.zeros(n,int); tde=np.zeros(n,int)  # trading day of month from start (1..), from end (1=last)
ym=yr*100+mon
for u in np.unique(ym):
    ix=np.where(ym==u)[0]; tdm[ix]=np.arange(1,len(ix)+1); tde[ix]=np.arange(len(ix),0,-1)
tde[ym==ym[-1]]=99
for a in (1,2,3,5):
    for b in (1,2,3,4):
        s=((tde<=a)|(tdm<b)).astype(int)   # position held on decisions tde<=a ... tdm<=b-1 -> exits at decision tdm==b
        pr(f'TOM -{a}..+{b}',run(s,3,ds=True,nolock=True))
pr('TOM -1..+3 >ma200',run((((tde<=1)|(tdm<3))&tr200).astype(int),3,ds=True,nolock=True))
pr('rest-of-month (not -2..+3)',run((~((tde<=2)|(tdm<3))).astype(int),3,ds=True,nolock=True))
print('--- day of week: long from decision day X to next decision')
for d in range(5): pr('DOW hold after '+'MonTueWedThuFri'[3*d:3*d+3],run((dow==d).astype(int),3))
print('--- trend / time-series momentum (daily-reset stop, re-entry)')
m50=sma(50); m100=sma(100); mom=lambda k: C>np.roll(C,k)
for nm,s in (('C>ma200',tr200),('C>ma100',C>m100),('C>ma50',C>m50),('ma50>ma200',m50>m200),('mom252',mom(252)),('mom126',mom(126)),('mom63',mom(63)),('mom21',mom(21))):
    s=np.where(np.arange(n)>260,s,False)
    for k in (3,):
        pr('TR '+nm,run(s.astype(int),k,ds=True,nolock=True))
    pr('TR L/S '+nm,run(np.where(np.arange(n)>260,np.where(s,1,-1),0),3,ds=True,nolock=True))
print('--- volatility conditioned long')
med=pd.Series(sig20).expanding(500).median().values; vl=np.roll(vix,1)
for nm,s in (('sig20<exp.median',sig20<med),('sig20>exp.median',sig20>med),('VIX(t-1)<20',vl<20),('VIX(t-1)>25',vl>25),('sig20<med & >ma200',(sig20<med)&tr200)):
    pr('VOL '+nm,run(np.nan_to_num(s).astype(int),3,ds=True,nolock=True))
print('--- intraday open->close after gap (1999+), entry cash open, exit decision; computed directly, stop 3 sigma via day L/H approx')
