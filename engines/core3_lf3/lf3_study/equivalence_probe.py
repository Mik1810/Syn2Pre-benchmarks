"""Run unchanged against residual-gated prototype or LF3."""
import json,sys,time,os
from types import SimpleNamespace
import numpy as np
from synpre import BipolarOS,coupled
import observations as obs
rng=np.random.default_rng(2026121503)
results={}
# B1 actual acquisition; real and categorical, changing encodings, repeated rows.
for typ in ('r','s'):
 cfg={'left':[typ,typ],'right':[typ],'order':None}
 lab=SimpleNamespace(o=BipolarOS(),max_witnesses=0);I=None
 rows=rng.integers(0,5,(100,3)).tolist()
 if typ=='s':rows=[[str(v) for v in x] for x in rows]
 t=time.perf_counter()
 for row in rows:
  obs.acquire(lab,'x',cfg,I,row);I=lab.o.instructions['x']
 elapsed=time.perf_counter()-t
 q=[]
 for row in rows[::5]:
  x=obs.encode(row[:2]+[None],cfg['left']+cfg['right'],I.provenance['vocabulary']);m=I.minus.shape[1]
  q.append(lab.o.core.execute(I,x[:m],x[m:]))
 d=I.dump();s=d['dyad_state'];contrast=s['contrast1'] if 'contrast1' in s else s['h1'];params=s['plastic2'];params={k:v[:2] for k,v in params.items() if any(v[:2])}
 results[typ]=dict(mass=d['mass'],contrast=contrast,params=params,pop=s['population'],queries=q,bytes=len(json.dumps(d,separators=(',',':'))),train=elapsed)
# B2 mixed singleton and distributed actualities, including reverse learning.
for family in ('exact','mixed'):
 n=7;pats=np.eye(n)
 if family=='mixed':
  pats=np.r_[pats,rng.dirichlet(np.ones(n),size=10)]
 pop={'population':{},'plastic2':{}};t=time.perf_counter()
 for i in range(220):
  p,q=pats[rng.integers(len(pats),size=2)]
  coupled.acquire2(pop,p,q)
 elapsed=time.perf_counter()-t
 queries=[]
 for j in range(40):
  p=rng.dirichlet(np.ones(n));e=rng.random(n);b,r=coupled.reflect2(pop,p,e,n);queries.append([b,r.tolist()])
 params=pop['plastic2'];results[family]=dict(pop=pop['population'],params={k:v[:2] for k,v in params.items() if any(v[:2])},queries=queries,bytes=len(json.dumps(pop,separators=(',',':'))),train=elapsed)
json.dump(results,open(sys.argv[1],'w'))
