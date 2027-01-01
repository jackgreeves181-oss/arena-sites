"""Checks on kill_zone_study.py: random prices must give about zero, a planted effect must show up, and a separate plain recount must match.
Usage (from this folder, after running the study): python3 kill_zone_validate.py"""
import sys,json; sys.path.insert(0,'.'); sys.argv=['x','/tmp/kz']
import numpy as np,pandas as pd, datetime as dt
from zoneinfo import ZoneInfo
import kill_zone_study as k
from concurrent.futures import ProcessPoolExecutor
def sim(seed,pull=0.0):
    rng=np.random.default_rng(seed); n=96*1060; sub=15
    st=rng.standard_t(4,size=n*sub)*0.0003
    p=np.round(30000*np.exp(np.cumsum(st)),2).reshape(n,sub)
    o=np.r_[30000,p[:-1,-1]]
    d=pd.DataFrame(dict(o=o,h=np.maximum(p.max(1),o),l=np.minimum(p.min(1),o),c=p[:,-1]),index=pd.date_range('2024-01-01',periods=n,freq='15min',tz='UTC'))
    r={}
    for nme,(s,l) in k.NAMED.items():
        w=k.windows(d,15,s,l)
        if pull:  # planted effect: an extra 5% of untouched levels get touched
            for c in('hi','lo'): w[c]=w[c]|(rng.random(len(w))<pull)
        r[nme]=k.summary(w,500)
    return r
def naive(sym,mins,fn):
    d,_=fn(sym); d=d[~d.index.duplicated()].sort_index(); N=ZoneInfo('America/New_York'); out={}
    bars=[(t.to_pydatetime().astimezone(N),h,l) for t,h,l in zip(d.index,d.h,d.l)]
    for nme,(s,l) in k.NAMED.items():
        days={}
        for t,h,lo in bars:
            sh=t.replace(tzinfo=None)-dt.timedelta(hours=s); days.setdefault(sh.date(),[]).append((sh.hour<l,h,lo))
        ks=sorted(days); nn=hh=ll=0; cur=None
        for day in ks:
            b=days[day]; i=[x for x in b if x[0]]; a=[x for x in b if not x[0]]
            if i:
                if cur and cur[2]==l*60//mins and cur[3]: nn+=1;hh+=cur[4];ll+=cur[5]
                cur=[max(x[1] for x in i),min(x[2] for x in i),len(i),0,False,False]
            if cur:
                for _,h,lo in a: cur[3]=1;cur[4]|=h>cur[0];cur[5]|=lo<cur[1]
        out[nme]=(nn,round(100*hh/nn,2),round(100*ll/nn,2))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex:
        nul=list(ex.map(sim,range(24))); pl=list(ex.map(sim,range(100,108),[.15]*8))
        n1=ex.submit(naive,'BTCUSDT',15,k.binance); n2=ex.submit(naive,'NQ=F',60,k.yahoo)
        D=np.array([x['diff'] for r in nul for x in r.values()]); CI=np.array([x['ci'] for r in nul for x in r.values()])
        print('null mean',D.mean().round(2),'se',(D.std()/len(D)**.5).round(2),'excl zero',((CI[:,0]>0)|(CI[:,1]<0)).mean().round(3),'level',np.mean([x['level'] for r in nul for x in r.values()]).round(1))
        P=[x for r in pl for x in r.values()]; print('planted mean',np.mean([x['diff'] for x in P]).round(2),'detected',np.mean([x['ci'][0]>0 for x in P]))
        R=json.load(open('results-kill-zones.json'))
        for nme,f in(('BTCUSDT',n1),('Nasdaq futures (NQ)',n2)):
            for z,v in f.result().items(): q=R[nme]['windows'][z]; print(nme,z,v,(q['windows'],q['high'],q['low']))
    hrs=[(m,l,[R[m]['by_hour'][str(l)][h]['diff'] for h in R[m]['by_hour'][str(l)]]) for m in R for l in(2,3,4)]
    for m,l,x in hrs: print(m,l,'hours',len(x),'min',min(x),'median',np.median(x).round(2),'max',max(x))
    W=[(m,z,v) for m in R for z,v in R[m]['windows'].items()]
    print('total',sum(v['windows'] for _,_,v in W),'mean diff',np.mean([v['diff'] for _,_,v in W]).round(2),'below',[(m,z) for m,z,v in W if v['ci'][1]<0],'above',[(m,z) for m,z,v in W if v['ci'][0]>0], 'max diff',max(v['diff'] for *_,v in W),'level range',min(v['level'] for *_,v in W),max(v['level'] for *_,v in W), 'either range',min(100-v['neither'] for *_,v in W),max(100-v['neither'] for *_,v in W))
