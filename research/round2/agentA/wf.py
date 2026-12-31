from lib import *; from grid import SLS,TPS,TMS,VAR
import pickle
np.set_printoptions(linewidth=220,precision=3,suppress=True)
G=pickle.load(open('grid_d1.pkl','rb')); UN=['atr','rv','mix']
R=np.stack([G[u]['R'] for u in UN]).astype(np.float64); W=np.stack([G[u]['W'] for u in UN]); y=G['atr']['y']   # [u,sl,tp,tm,var,trade]
def stats(m):
    r=R[...,m]; mu=r.mean(-1); sd=r.std(-1); return mu,mu/sd,(r>0).mean(-1)
def smooth(a):
    """3x3 mean over SL,TP axes (1,2), edge-aware"""
    p=np.pad(a,((0,0),(1,1),(1,1),(0,0),(0,0)),constant_values=np.nan); s=np.zeros_like(a); c=np.zeros_like(a)
    for i in range(3):
        for j in range(3):
            q=p[:,i:i+a.shape[1],j:j+a.shape[2]]; k=np.isfinite(q); s+=np.where(k,q,0); c+=k
    return s/c
def lab(ix): u,a,b,t,v=ix; return f"{UN[u]} SL{SLS[a]:.2f} TP{TPS[b]:.2f} T{TMS[t] if TMS[t]<9999 else 'EOD'} {VAR[v][0]}"
mu,sh,wr=stats(np.ones(len(y),bool)); n=len(y)
if __name__=='__main__':
    print('=== IN-SAMPLE 2016-2026 surface, ATR units, T=EOD, no BE/trail. rows SL, cols TP')
    for nm,a,f in(('avg R',mu,'%+.3f'),('t-stat',sh*n**.5,'%+.2f'),('win %',wr*100,'%.0f')):
        print(nm); print('       '+' '.join(f'{x:>6}' for x in TPS))
        for i,s_ in enumerate(SLS): print(f'{s_:6.2f} '+' '.join(f'{f%a[0,i,j,4,0]:>6}' for j in range(len(TPS))))
    print('=== marginals (mean over all other dims of per-cell t-stat / avgR / win%)')
    for ax,nm,labs in((0,'unit',UN),(1,'SL',SLS),(2,'TP',TPS),(3,'tmax',TMS),(4,'variant',[v[0] for v in VAR])):
        o=tuple(k for k in range(5) if k!=ax); print(nm,[(str(l),round(float(a),2),round(float(b),3),round(float(c)*100)) for l,a,b,c in zip(labs,(sh*n**.5).mean(o),mu.mean(o),wr.mean(o))])
    print('share of cells with avgR>0: %.2f ; t>2: %.3f ; t>3: %.3f ; cells %d'%((mu>0).mean(),(sh*n**.5>2).mean(),(sh*n**.5>3).mean(),mu.size))
    print('=== in-sample top 12 cells by t'); o=np.argsort(-sh.ravel())[:12]
    for k in o: ix=np.unravel_index(k,sh.shape); print(lab(ix),'avg%+.3f t%+.2f wr%.0f'%(mu[ix],sh[ix]*n**.5,wr[ix]*100))
    print('=== in-sample top 5 by avg R'); o=np.argsort(-mu.ravel())[:5]
    for k in o: ix=np.unravel_index(k,sh.shape); print(lab(ix),'avg%+.3f t%+.2f wr%.0f'%(mu[ix],sh[ix]*n**.5,wr[ix]*100))
    print('=== variants at fixed ATR SL.25 T=EOD: avgR/t/wr by TP'); 
    for v in range(len(VAR)): print(f'{VAR[v][0]:6}',' '.join(f'{mu[0,6,j,4,v]:+.3f}/{sh[0,6,j,4,v]*n**.5:.1f}/{wr[0,6,j,4,v]*100:.0f}' for j in (3,5,7,9,11,13)))
    print('=== tmax at ATR SL.25 no variant'); 
    for t in range(5): print(f'{TMS[t]:6}',' '.join(f'{mu[0,6,j,t,0]:+.3f}/{sh[0,6,j,t,0]*n**.5:.1f}/{wr[0,6,j,t,0]*100:.0f}' for j in (3,5,7,9,11,13)))
    print('=== units at SL.25 T=EOD none'); 
    for u in range(3): print(f'{UN[u]:6}',' '.join(f'{mu[u,6,j,4,0]:+.3f}/{sh[u,6,j,4,0]*n**.5:.1f}/{wr[u,6,j,4,0]*100:.0f}' for j in (3,5,7,9,11,13)))
def wfrun(obj='sh',fam=None,minwr=None,verbose=True,first=2019):
    out=np.full(n,np.nan); picks=[]
    for Y in range(first,2027):
        tr=y<Y; te=y==Y; m_,s_,w_=stats(tr); a=smooth(s_ if obj=='sh' else m_).copy(); ws=smooth(w_)
        if fam is not None: a[~fam]=-np.inf
        if minwr is not None: a[ws<minwr]=-np.inf
        ix=np.unravel_index(np.argmax(a),a.shape); out[te]=R[ix][te]; picks.append((Y,lab(ix),m_[ix],w_[ix]*100,R[ix][te].mean(),100*(R[ix][te]>0).mean(),ix))
    if verbose:
        for p in picks: print('  %d %-36s train avg%+.3f wr%.0f | test avg%+.3f wr%.0f'%p[:6])
    return out,picks
if __name__=='__main__':
    F=np.zeros(mu.shape,bool); F[0,:,:,4,0]=True; F2=np.zeros(mu.shape,bool); F2[0,:,:,:,0]=True; F3=np.zeros(mu.shape,bool); F3[0]=True
    oos=y>=2019
    res={}
    for nm,kw in(('WF Sharpe, full family',dict()),('WF avgR, full family',dict(obj='mu')),('WF Sharpe, ATR SLxTP only (EOD, no BE/trail)',dict(fam=F)),('WF Sharpe, ATR SLxTPxtime',dict(fam=F2)),('WF Sharpe, ATR all variants',dict(fam=F3)),
                 ('WF Sharpe, win>=55',dict(minwr=.55)),('WF Sharpe, win>=60',dict(minwr=.60)),('WF Sharpe, win>=65',dict(minwr=.65)),('WF Sharpe, win>=70',dict(minwr=.70))):
        print('###',nm); o,p=wfrun(**kw); r=o[oos]; s=S(r); d=dd(r); res[nm]=o
        print('  STITCHED OOS 2019-26: n%d wr%.1f avg%+.4f pf%.2f t%+.2f maxDD %.1fR streak %d'%(s['n'],s['wr'],s['avg'],s['pf'],s['t'],d[0],d[1]))
    b=R[0,5,3,4,0]; s=S(b[oos]); print('### current exit SL.20 TP.16 on same OOS years: n%d wr%.1f avg%+.4f pf%.2f t%+.2f'%(s['n'],s['wr'],s['avg'],s['pf'],s['t']))
    print('### mean over ALL cells in OOS years (random pick): avg %+.4f ; median cell t %.2f'%(R[...,oos].mean(), np.median(R[...,oos].mean(-1)/R[...,oos].std(-1)*oos.sum()**.5)))
    # paired difference WF vs current
    for nm in res:
        d_=res[nm][oos]-b[oos]; print('paired diff vs current: %-46s %+.4f R/trade t=%.2f'%(nm,d_.mean(),d_.mean()/d_.std()*len(d_)**.5))
    pickle.dump(res,open('wf_res.pkl','wb'))
