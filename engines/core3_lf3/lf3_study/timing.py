import json,time,sys
from types import SimpleNamespace
import numpy as np
import observations as obs
from synpre import BipolarOS
samples=json.load(open(sys.argv[1]));names=['binary iid','16-symbol iid','sine phase table','English text','nested trees'];out=[]
for r in samples:
 if r['kind'] not in names or r['seed']!=0 or r['shuffled']:continue
 x=np.array(r['frames']);n=384;d=x.shape[1];lab=SimpleNamespace(o=BipolarOS(),max_witnesses=0);cfg={'left':['r']*d,'right':['r']*d,'order':1};I=None;t=time.perf_counter()
 for j in range(1,n):
  obs.acquire(lab,'seq',cfg,I,[*x[j-1],*x[j]]);I=lab.o.instructions['seq']
 train=time.perf_counter()-t;core=lab.o.core;core.reset_actuality(I);t=time.perf_counter()
 for j in range(n+1,len(x)):
  o=core.observe(I,x[j-2].tolist(),x[j-1].tolist(),kind='sequence',hard=True)
  if o['result']['status']=='contradiction':core.reset_actuality(I)
  else:core.maintain_actuality(o)
  core.maintain_actuality(core.observe(I,x[j-1].tolist(),None,kind='sequence',hard=False),commit=False)
 test=time.perf_counter()-t;out.append(dict(family=r['kind'],train=train,test=test,bytes=len(json.dumps(I.dump(),separators=(',',':')).encode())))
json.dump(out,open(sys.argv[2],'w'))
