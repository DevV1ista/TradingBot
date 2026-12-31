import sys,pickle,time; from fam import *
name=sys.argv[1]; M=Cur(name); rows=[]; t0=time.time(); ns=0
tr=(M.y<=2022); P=[tr,(M.y>=2023)&(M.y<=2024),M.y>=2025]
def fast(r,k):
    r=r[k]; r=r[np.isfinite(r)]; n=len(r)
    if n<10: return (n,0,0,0,0)
    s=r.sum(); return (n,100*(r>0).mean(),r.mean(),r.mean()/(r.std()+1e-9)*n**.5,r[r>0].sum()/max(1e-9,-r[r<=0].sum()))
for nm,sig,end in signals(M):
    for fn,mask in filters(M,sig[1]).items():
        s=apply(sig,mask); ns+=1
        if (s[0]>=0).sum()<250: continue
        for a in SLS:
            for q in RR:
                r,x=run(M,s,a*M.atr,q*a*M.atr,end); f=np.isfinite(r); te=100*(x[f]==end).mean()
                rows.append((nm,fn,a,q,te)+tuple(fast(r,k) for k in P))
pickle.dump(rows,open(f'res_{name}.pkl','wb')); print(name,'signal sets',ns,'configs',len(rows),round(time.time()-t0),'s')
