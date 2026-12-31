import sys; sys.path.insert(0,'/home/claude/lab'); sys.path.insert(0,'/home/claude/lab/agentC')
import numpy as np
from eng import Cur, run, st, T
import fin, mk, rule
M=Cur('nas'); r,x=run(M,fin.cands(M)['ENS r15+m10+m11'],.2*M.atr,.16*M.atr,T(15,59)); print('reference eng.Cur + fin.cands :',st(r), 'years',M.y.min(),M.y.max(),'last day',M.days[-1])
r2,_,_,_=rule.trade(M); print('my rule.py on eng.Cur        :',st(r2),'identical',np.array_equal(np.nan_to_num(r,nan=-9),np.nan_to_num(r2,nan=-9)))
for fill in (0,5):
    X=mk.MktX('nas',fill=fill).cur(); r3,_,_,_=rule.trade(X); print(f'my MktX(nas,fill={fill}) + rule.py :',st(r3[X.y>=2016]))
X=mk.MktX('nsxh').cur(); r3,_,_,_=rule.trade(X); print('raw HistData NSX (my clock, no Dukascopy fill):',st(r3[X.y>=2016]))
