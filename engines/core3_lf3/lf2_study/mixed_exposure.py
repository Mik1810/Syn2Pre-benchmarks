"""Deliberately interleave boundary and chronological experiences in one B2.
The extra partial-to-full observation is explicit, never a hidden type tag.
"""
import sys,json,copy
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import observations as obs
from synpre import BipolarOS,coupled
from synpre.actuality import state
root=Path(__file__).parent
samples=json.load(open(root/'samples.json'))

def run(item):
    r,mixed=item; x=np.array(r['frames']);n=384;d=x.shape[1];lab=SimpleNamespace(o=BipolarOS(),max_witnesses=0);cfg={'left':['r']*d,'right':['r']*d,'order':1};I=None
    for j in range(1,n):
        obs.acquire(lab,'seq',cfg,I,[*x[j-1],*x[j]]);I=lab.o.instructions['seq'];core=lab.o.core
        if mixed:
            y=np.r_[x[j-1],x[j]];mask=np.r_[np.ones(d,bool),np.zeros(d,bool)];s=I.dyad_state
            # Both exact and graded actualities use identical retention law.
            a=coupled.psi(I,s,y,mask)[0];b=s['last1'].copy()
            core.maintain_actuality(core.observe(I,experience=(a,b)))
    count=len(I.dyad_state['population']);distributed=sum(k.startswith('[') for k in I.dyad_state['population']);mass=sum(I.dyad_state['population'].values());core.reset_actuality(I);acc=0;loss=0.;coverage=0
    for j in range(n+1,len(x)):
        o=core.observe(I,x[j-2].tolist(),x[j-1].tolist(),kind='sequence',hard=True)
        if o['result']['status']=='contradiction':core.reset_actuality(I)
        else:core.maintain_actuality(o)
        z=core.maintain_actuality(core.observe(I,x[j-1].tolist(),None,kind='sequence',hard=True),commit=False)
        if z['status']=='contradiction':loss-=np.log(1e-12);continue
        mm={};index={v:i for i,v in enumerate(I.symbols)}
        for k,w in zip(z['support'],z['weights']):
            v=tuple(I.plus[index[k]]);mm[v]=mm.get(v,0.)+w
        truth=tuple(x[j]);acc+=max(mm,key=mm.get)==truth;loss-=np.log(max(mm.get(truth,0),1e-12));coverage+=1
    cases=len(x)-n-1
    v=dict(kind=r['kind'],seed=r['seed'],mixed=mixed,B2=count,distributed=distributed,mass=mass,accuracy=acc/cases,logloss=loss/cases,coverage=coverage/cases);print(v,flush=True);return v
if __name__=='__main__':
    jobs=[(r,mixed) for r in samples if r['kind'] in ('binary iid','Thue-Morse','switching process','periodic') and r['seed']<=2 and not r['shuffled'] for mixed in (False,True)]
    with ProcessPoolExecutor(max_workers=3) as e:rows=list(e.map(run,jobs))
    (root/'mixed_exposure.json').write_text(json.dumps(rows,indent=2))
