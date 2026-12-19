"""Constitutive-law tests, followed by the inherited actuality suite."""
from pathlib import Path
import json
import numpy as np
from synpre import plasticity, unified, coupled
from verify_lf2 import run

def verify_plasticity():
    rng=np.random.default_rng(2026121503)
    error=0.
    for _ in range(500):
        c=rng.normal(size=(11,4));q=rng.uniform(0,20,size=c.shape);q[rng.random(c.shape)<.3]=0
        delta=rng.uniform(-1,1,(11,1));m=rng.integers(1,100,(11,1))
        h=c.copy();lp=-.5*c;dh=delta/(1+m)*(1-1/(1+q))
        h+=dh;lp+=-.5*dh
        updated=plasticity.psi(c,q,delta,m)
        error=max(error,float(np.max(abs(h-updated))),float(np.max(abs(lp-plasticity.log_precision(updated)))))
        assert np.array_equal(updated[q==0],c[q==0]);assert np.array_equal(plasticity.psi(c,q,0,m),c)
        assert np.array_equal(plasticity.phi(m),m+1)
    assert error==0
    assert plasticity.psi(0.,float('inf'),1.,1.)==.5
    # Compare zero-contrast exact fast path against the general local update.
    n=5;fast={'population':{},'plastic2':{}};slow={'population':{},'plastic2':{'0:0':[0.,0.]}}
    for _ in range(200):
        p,z=np.eye(n)[rng.integers(0,n,size=2)]
        coupled.acquire2(fast,p,z);coupled.acquire2(slow,p,z)
        assert fast['population']==slow['population'];assert not fast['plastic2'];assert not any(any(v) for v in slow['plastic2'].values())
    # On a mixed population the very same law acquires nonzero contrast.
    for _ in range(50):
        p=rng.dirichlet(np.ones(n));z=np.eye(n)[rng.integers(n)]
        coupled.acquire2(fast,p,z)
    assert fast['plastic2'] and all(len(v)==2 for v in fast['plastic2'].values())
    return {'500_compact_contrast_cases':True,'max_coefficient_error':error,'200_exact_fast_path_acquisitions':True,'mixed_population_nonzero_contrast':True}

if __name__=='__main__':
    report=verify_plasticity();print(json.dumps(report,indent=2));run("lf3_evidence/actuality_verification.json")
