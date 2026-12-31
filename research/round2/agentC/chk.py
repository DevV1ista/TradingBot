import numpy as np, warnings; warnings.filterwarnings('ignore')
O='/home/claude/lab/agentC/'
def T(h,m=0): return (h*60+m+360)%1440
def hm(x): return f'{(x//60-6)%24:02d}:{x%60:02d}'
for n,op in(('spx',T(9,30)),('nsxh',T(9,30)),('dax',T(9))):
    z=np.load(O+n+'.npz'); d=z['days']; r=z['h']-z['l']; c=z['c']
    ym=np.array([x[:7] for x in d]); yr=np.array([x[:4] for x in d]); mo=np.array([int(x[5:7]) for x in d])
    # per month: rank of the open minute among all minutes 07:00-17:00 by jump ratio (range vs mean of previous 5 minutes)
    tot=0; top1=0; top3=0; bad=[]
    for m in sorted(set(ym)):
        k=ym==m
        if k.sum()<10 or m<'2016': continue
        a=np.nanmean(r[k]/np.nanmedian(c[k],1)[:,None],0); prev=np.r_[np.full(5,np.nan),np.convolve(a,np.ones(5)/5,'valid')][:1440]; j=np.nan_to_num(a/prev)
        w=np.arange(T(7),T(17)); rk=(j[w]>j[op]).sum(); tot+=1; top1+=rk==0; top3+=rk<3
        # compare to +-60 min
        if not (j[op]>j[op-60] and j[op]>j[op+60]): bad.append(m)
    print(n,'open',hm(op),'months',tot,'open minute is the largest jump 07-17h in',top1,'top-3 in',top3,'| months where +-60min has a larger jump:',bad)
    for lab,mm in(('winter(Dec-Feb)',[12,1,2]),('summer(May-Aug)',[5,6,7,8]),('DST-gap weeks Mar',[3]),('Oct/Nov',[10,11])):
        s=[]
        for y in sorted(set(yr)):
            k=(yr==y)&np.isin(mo,mm)
            if k.sum()<8 or y<'2016': continue
            a=np.nanmean(r[k]/np.nanmedian(c[k],1)[:,None],0); j=np.nan_to_num(a/np.r_[np.full(5,np.nan),np.convolve(a,np.ones(5)/5,'valid')][:1440])
            s.append(hm(np.argmax(j[T(7):T(17)])+T(7)))
        print('   ',lab,'largest jump per year 2016..2026:',s)
a=np.load('/home/claude/lab/nas.npz'); b=np.load(O+'nsxh.npz'); da={x:i for i,x in enumerate(a['days'])}; tot=0; same=0; n=0
for j,dd in enumerate(b['days']):
    if dd in da:
        x=a['c'][da[dd]]; y=b['c'][j]; k=np.isfinite(x)&np.isfinite(y); tot+=k.sum(); same+=(np.abs(x[k]-y[k])<1e-6).sum(); n+=1
print('NSX rebuilt with my clock rule vs nas.npz: days',n,'common bars',tot,'identical close share %.4f'%(same/tot))
