# LATE: afternoon momentum into the close, engine-based (R), TRAIN ONLY
from lib import *
M=load(); A=M.atr; c=M.ff; n=M.n
TR=((2016,2018),(2019,2020),(2021,2022),(2016,2022),(2023,2024))
def late(t,ref,th,delay=1):
    mv=(c[:,t-1]-c[:,ref-1])/A; s=np.where(abs(mv)>th,np.sign(mv),0.); return market(M,np.where(s!=0,t,-1),s,delay)
cnt=0; rows=[]
for (hh,mm) in ((14,30),(15,0),(15,15),(15,30)):
    t=T(hh,mm)
    for rn,ref in (('12:00',T(12)),('13:00',T(13)),('11:00',T(11))):
        for th in (.2,.3,.4,.5,.6):
            sig=late(t,ref,th)
            for sl,tp in ((.15,9),(.2,9),(.3,9),(.2,.2),(.3,.3),(.2,.3)):
                r,x=run(M,sig,sl*A,tp*A,T(15,59)); cnt+=1
                z=[st(r[(M.y>=a)&(M.y<=b)]) for a,b in TR]
                rows.append((f'{hh}:{mm:02d}',rn,th,sl,tp,z[3]['n'],z[3]['wr'],z[3]['avg'],z[3]['t'],z[0]['avg'],z[1]['avg'],z[2]['avg'],z[3]['avg']*z[3]['n']/7/52,z[4]['avg'],z[4]['n'],z[4]['t']))
d=pd.DataFrame(rows,columns='t ref th sl tp n wr avg tstat a1618 a1920 a2122 Rwk v_avg v_n v_t'.split())
print('variants',cnt,'share avg>0 train',(d.avg>0).mean(),'share all 3 subperiods >0',((d.a1618>0)&(d.a1920>0)&(d.a2122>0)).mean())
for col in ('t','ref','th','sl','tp'): print(d.groupby(col)[['n','wr','avg','tstat','a1618','a1920','a2122','Rwk']].mean().round(3).to_string())
print(d[(d.t=='15:00')&(d.ref=='12:00')].round(3).to_string())
d.to_pickle('v_s6.pkl')
