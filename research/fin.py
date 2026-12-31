from r2 import *
def cands(M,delay=1):
    A=M.atr;c=M.ff;n=M.n;op=M.o[:,T(9,30)]
    def mom(t,ref,th,tr=None):
        mv=(c[:,t-1]-ref)/A; s=np.where(abs(mv)>th,np.sign(mv),0.); 
        if tr: s=np.where(s==M.trend[tr],s,0.)
        return market(M,np.where(s!=0,t,-1),s,delay)
    def first_of(*ss):
        E=np.array([np.where(s[0]<0,9999,s[0]) for s in ss]); j=E.argmin(0); i=np.arange(n)
        return np.where(E.min(0)==9999,-1,E.min(0)),np.array([s[1] for s in ss])[j,i],np.array([s[2] for s in ss])[j,i]
    r12=rsisig(M,15,14,20,T(9,30),T(12),None,0,delay); r15=rsisig(M,15,14,20,T(9,30),T(15),None,0,delay); r25=rsisig(M,15,14,25,T(9,30),T(15),None,0,delay)
    m10=mom(T(10),c[:,T(10)-61],.2); m11=mom(T(11),op,.2,20); r5=rsisig(M,5,14,20,T(9,30),T(12),None,0,delay)
    return {'rsi15<20 -12h':r12,'rsi15<20 -15h':r15,'rsi15<25 -15h':r25,'rsi5<20 -12h':r5,'mom10 60m':m10,'mom11 open tr20':m11,'ENS r15+m10':first_of(r15,m10),'ENS r15+m11':first_of(r15,m11),'ENS r15+m10+m11':first_of(r15,m10,m11),'ENS r25+m11':first_of(r25,m11)}
if __name__=='__main__':
    M=Cur('nas')
    for nm,s in cands(M).items():
        for sl in (.15,.2,.25):
            for q in (.6,.8,1.):
                r,x=run(M,s,sl*M.atr,sl*q*M.atr,T(15,59)); p=per(M,r,((2016,2019),(2020,2022),(2023,2024)))
                print(f'{nm:<18} SL{sl:<4} q{q:<3}',' | '.join(f"n{z['n']:4d} wr{z['wr']:3.0f} avg{z['avg']:+.3f} t{z['t']:+.1f}" for z in p),' ALL avg%+.3f wr%.0f t%.1f'%tuple(st(r[M.y<=2024])[k] for k in('avg','wr','t')))
