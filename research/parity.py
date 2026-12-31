import sys,os,json,tempfile; sys.path[:0]=['.','..']
from fin import *; import pandas as pd, watcher as W
from datetime import timedelta, date
from pathlib import Path
M=Mkt('nas'); s=cands(M)['ENS r15+m10+m11']; r,x=run(M,s,.25*M.atr,.30*M.atr,T(15,59)); VX=np.load('round3/feat.npz')['vxn_level']; r[VX>30]=np.nan
part=int(sys.argv[1]); tmp=Path(tempfile.mkdtemp()); K=40.
class Fake(W.LiveData):
    def __init__(self,clock,i):
        super().__init__(clock); self.i=i; d=pd.Timestamp(M.days[i]); st=(d-pd.Timedelta(hours=6)).tz_localize('America/New_York')
        ix=pd.DatetimeIndex([st+pd.Timedelta(minutes=k) for k in range(1440)])
        self.a=pd.DataFrame({'open':M.o[i],'high':M.h[i],'low':M.l[i],'close':M.c[i]},index=ix).dropna()
        dd=pd.DatetimeIndex(M.days[i-60:i]); self.dd=pd.DataFrame({'open':M.do[i-60:i],'high':M.dh[i-60:i],'low':M.dl[i-60:i],'close':M.dc[i-60:i]},index=dd)
        self.q_=self.a[self.a.index>=d.tz_localize('America/New_York')+pd.Timedelta(hours=4)]/K; self.x_=self.a.between_time('09:30','15:59'); self.x_=self.x_[self.x_.index.date==d.date()]
    def vxn(s): return float(VX[s.i]) if np.isfinite(VX[s.i]) else None
    def qqq(s): return s.done(s.q_)
    def ndx(s): return s.done(s.x_)
    def nq(s): return (s.a+55)[s.a.index<=s.clock.now()-timedelta(minutes=11)]
    def qqq_daily(s): return s.dd/K
    def ndx_daily(s): return s.dd
rows=[]
ids=[i for i in range(M.n) if M.y[i]>=2026][part::4]
for i in ids:
    day=date.fromisoformat(M.days[i]); 
    if W.us_closed(day): continue
    c=W.Clock(W.ny_time(day,9,25,10)); msgs=[]; b=W.Bot(Fake(c,i),c,lambda m:msgs.append(m) or True,day,tmp)
    while c.t<W.ny_time(day,16,2):
        b.tick(); mi=c.t.minute%15
        c.t+=timedelta(minutes=1 if (mi<=2 or mi>=13 or c.t.hour==16 or (c.t.hour,c.t.minute)>=(15,48)) else min(5,13-mi))
    n=b.s['nas']; bt=np.isfinite(r[i])
    rows.append((M.days[i],bt,n.get('pnl') is not None,s[1][i] if bt else 0,n.get('side',0),round(float(r[i]),2) if bt else None,round(n['pnl']/(n['r']*n['upp']),2) if n.get('pnl') is not None else None,W.us_early(day)))
    if i==ids[-1] or (len(rows)==5): print('\n---\n'.join(msgs))
d=pd.DataFrame(rows,columns='day bt bot sb sl Rbt Rbot early'.split()); d.to_pickle(f'par{part}.pkl')
