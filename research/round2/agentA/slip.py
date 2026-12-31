from lib import *
M=Cur('nas'); M.slip=M.slip*3; s=cands(M)[NAME]; P=paths(M,s); INF=np.inf
print('slippage x3 (entry and stop/time exits), spread unchanged, 2016-26 | 2023-26')
for nm,a in(('A SL.20 TP.16',(.2,.16)),('B SL.40 TP.20',(.4,.2)),('B2 SL.40 TP.20 tr1',(.4,.2,10000,0.,1.)),('C SL.35 TP.40',(.35,.4)),('D SL.30 noTP',(.3,INF)),('E SL.35 TP1 be.5',(.35,1.,10000,.5))):
    r=go(P,*a)[0]; k=P['y']>=2023; print(f'{nm:<20} avgR%+.4f wr%.1f t%+.2f | avgR%+.4f t%+.2f'%(S(r)['avg'],S(r)['wr'],S(r)['t'],S(r[k])['avg'],S(r[k])['t']))
