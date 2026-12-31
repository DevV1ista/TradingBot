import pickle,pandas as pd,numpy as np
for name in('gold','nas'):
    R=pickle.load(open(f'res_{name}.pkl','rb'))
    d=pd.DataFrame([r[:5]+sum(r[5:],()) for r in R],columns=['sig','filt','sl','rr','timex']+[f'{a}{b}' for b in '123' for a in('n','wr','avg','t','pf')])
    d.to_pickle(f'd_{name}.pkl')
    print('=====',name,len(d),'share avg>0 train',(d.avg1>0).mean().round(3),'val',(d.avg2>0).mean().round(3),'t1>2',(d.t1>2).sum(),'t1>3',(d.t1>3).sum())
    for th in (1,2,2.5,3,3.5):
        k=d[(d.t1>th)&(d.n1>=150)]; print(' train t>',th,len(k),'-> val mean avgR %.3f, share>0 %.2f'%(k.avg2.mean(),(k.avg2>0).mean()))
    # robust per signal set: mean of avg across exits
    g=d.groupby(['sig','filt']).agg(n1=('n1','max'),a1=('avg1','mean'),t1=('t1','mean'),n2=('n2','max'),a2=('avg2','mean'),t2=('t2','mean'),pos1=('avg1',lambda x:(x>0).mean()))
    print('corr of signal avg train vs val',g.a1.corr(g.a2,method='spearman').round(3))
    k=g[(g.n1>=200)].sort_values('t1',ascending=False).head(30); print(k.round(3).to_string())
