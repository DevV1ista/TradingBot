# ER (smooth trend) family, TRAIN ONLY
from lib import *
M=load(); A=M.atr; c=M.ff; n=M.n; idx=np.arange(n); op=M.o[:,T(9,30)]
TR=((2016,2018),(2019,2020),(2021,2022),(2016,2022),(2023,2024))
def er_at(t,start=T(9,30),step=5):
    seg=c[:,start-1:t][:, ::step]; net=seg[:,-1]-seg[:,0]; path=np.abs(np.diff(seg,axis=1)).sum(1); return np.abs(net)/np.maximum(path,1e-9), net/A
def sig_at(t,eth,mth,delay=1,step=5):
    er,mv=er_at(t,step=step); s=np.where((er>eth)&(abs(mv)>mth),np.sign(mv),0.); return market(M,np.where(s!=0,t,-1),s,delay),s
cnt=0; rows=[]
for (hh,mm) in ((10,30),(11,0),(11,30),(12,0),(12,30),(13,0),(13,30),(14,0)):
    t=T(hh,mm)
    for eth in (.2,.3,.35,.4,.45,.5):
        for mth in (.2,.3,.4):
            sig,_=sig_at(t,eth,mth)
            for sl,tp in ((.35,.40),(.30,9.),(.25,.25),(.35,9.)):
                r,x=run(M,sig,sl*A,tp*A,T(15,59)); cnt+=1; z=[st(r[(M.y>=a)&(M.y<=b)]) for a,b in TR]
                rows.append((f'{hh}:{mm:02d}',eth,mth,sl,tp,z[3]['n'],z[3]['wr'],z[3]['avg'],z[3]['t'],z[0]['avg'],z[1]['avg'],z[2]['avg'],z[3]['avg']*z[3]['n']/7/52,z[4]['avg'],z[4]['n'],z[4]['t']))
d=pd.DataFrame(rows,columns='t eth mth sl tp n wr avg tstat a1618 a1920 a2122 Rwk v_avg v_n v_t'.split())
print('variants',cnt,'share avg>0',(d.avg>0).mean(),'all3>0',((d.a1618>0)&(d.a1920>0)&(d.a2122>0)).mean())
for col in ('t','eth','mth'): print(d.groupby(col)[['n','wr','avg','tstat','a1618','a1920','a2122','Rwk']].mean().round(3).to_string())
print(d.groupby(['sl','tp'])[['n','wr','avg','tstat','a1618','a1920','a2122','Rwk']].mean().round(3).to_string())
print(d.groupby(['t','eth'])[['avg']].mean().unstack().round(3).to_string())
print(d.groupby(['t','eth'])[['n']].mean().unstack().round(0).to_string())
print(d.groupby(['t','eth'])[['tstat']].mean().unstack().round(1).to_string())
d.to_pickle('v_s8.pkl')
# ER distribution
for t in (T(11,30),T(12,30)):
    er,mv=er_at(t); print('ER quantiles',np.nanquantile(er,[.1,.25,.5,.75,.9]).round(3),' corr(er,|mv|)',np.corrcoef(er[np.isfinite(mv)],abs(mv[np.isfinite(mv)]))[0,1].round(2))
