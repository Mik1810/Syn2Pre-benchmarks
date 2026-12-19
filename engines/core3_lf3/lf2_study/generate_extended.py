"""Deterministic extension of the archived newborn survey."""
import numpy as np,json
from pathlib import Path
root=Path(__file__).parent
original=json.load(open(root/'samples.json'));out=[]
for i,r in enumerate(original):
    if r['kind'] in ('Italian text','English text') and r['seed']<=2:
        out.append({**r,'kind':'categorical '+r['kind'],'frames':[[str(int(v)) for v in x] for x in r['frames']],'origin_index':i})
def tree(rng,depth):
    label='ABC'[int(rng.integers(3))];out=['open'+label]
    if depth>0 and rng.random()<.78:
        for _ in range(2):out+=tree(rng,depth-1)
    else:out+=['leaf']
    return out+['close'+label]
def forest(rng):
    a=[]
    while len(a)<480:a+=tree(rng,int(rng.integers(2,7)))+['end']
    return a[:480]
def graph(rng,mode):
    if mode=='graph branching':
        adj=[[1,2],[2,4],[3,5],[0,6],[1,6],[2,4],[0,3]];x=int(rng.integers(7));a=[x]
        for _ in range(479):x=int(rng.choice(adj[x]));a.append(x)
    else:
        x=int(rng.integers(7));direction=int(rng.choice([-1,1]));a=[x]
        for _ in range(479):
            if x==0 and rng.random()<.2:direction=-direction
            x=(x+direction)%7;a.append(x)
    return list(map(str,a))
for seed in range(5):
    for name in ('typed DFS trees','graph branching','graph direction'):
        rng=np.random.default_rng(20261215+seed*3+('typed DFS trees','graph branching','graph direction').index(name));a=forest(rng) if name=='typed DFS trees' else graph(rng,name)
        for shuffle in (False,True):
            b=a.copy()
            if shuffle:b=list(rng.permutation(b[:384]))+list(rng.permutation(b[384:]))
            out.append(dict(kind=name,seed=seed,shuffled=shuffle,quantum=0,frames=[[v] for v in b]))
(root/'extended_samples.json').write_text(json.dumps(out))
