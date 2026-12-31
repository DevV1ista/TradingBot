from rules import *
P=[(1999,2012),(2013,2015),(2016,2020)]
print('FOMC per yr',{y:int(isf[yr==y].sum()) for y in range(2013,2027)})
for w in (False,True): print(line('preFOMC'+(' noWE' if w else ''),R['preFOMC'](w),P))
print('--- plateau ON_down (noWE)')
z1=ret/np.roll(sig20,1)
for nm,s in (('ret<0',ret<0),('ret<-0.5s',z1<-.5),('ret<-1s',z1<-1),('ret>0 (control)',ret>0),('all nights',one)):
    for k in (2,3,5):
        r=run(s.astype(int),k,mode=1,nowk=True,nolock=True); a=stats(r,1999,2020); print(line(f'ON {nm} k{k}',r,P),'| 99-20 R/y/|dd| %.2f'%(a['Ryr']/abs(a['ddR'])))
print('--- plateau MR_ibs (noWE)')
for th in (.1,.15,.2,.25,.3):
    for x in ('up','ma5','t1'):
        for k in (3,5,8):
            r=run(build(ibs<th,x,one),k,nowk=True); a=stats(r,1999,2020); print(line(f'IBS<{th} x:{x} k{k}',r,P),'| 99-20 R/y/|dd| %.2f'%(a['Ryr']/abs(a['ddR'])))
