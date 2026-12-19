"""Conformance of the actual LF2 kernel, not the archived LF1 verifier."""
import copy,json,tempfile
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from synpre import BipolarOS
from synpre import unified,coupled,field
from synpre.actuality import state
import observations as obs


def new():return SimpleNamespace(o=BipolarOS(),max_witnesses=0)
def educate(rows,order=1,typ='r'):
    lab=new();I=None;cfg={'left':[typ]*order,'right':[typ],'order':order}
    for row in rows:
        obs.acquire(lab,'x',cfg,I,row);I=lab.o.instructions['x']
    return lab,I

def run(output_path="lf2_study/verification.json"):
    rng=np.random.default_rng(20261215);checks={};max_error=0.
    # Compare one population of whole actualities with its independent dense
    # contraction. In particular a distributed witness is not its atoms.
    for _ in range(500):
        n=int(rng.integers(2,15));pop={};M=np.zeros((n,n));p0=None
        for _ in range(int(rng.integers(1,15))):
            p=rng.random(n)*(rng.random(n)>.4);q=rng.random(n)*(rng.random(n)>.4)
            if not p.sum():p[0]=1
            if not q.sum():q[-1]=1
            p/=p.sum();q/=q.sum();unified.acquire(pop,p,q);M+=np.outer(p,q)
        s=rng.random(n);s/=s.sum();e=rng.random(n)*(rng.random(n)>.3)
        a,r=unified.reflect_realize(pop,s,e,n);d=M.sum(1);ref=(np.divide(s,d,out=np.zeros(n),where=d>0)@M)*e
        if ref.sum():ref/=ref.sum()
        err=float(np.max(abs(r-ref)));max_error=max(max_error,err);assert err<1e-12
    checks['dense_sparse_distributed_equivalence_500']=True
    p=np.array([.5,.5]);q=np.array([1.,0.]);pop={};k=unified.acquire(pop,p,q);unified.acquire(pop,p,q);unified.acquire(pop,q,q)
    assert len(pop)==2 and pop[k]==2 and k.startswith('[')
    checks['whole_distributed_actualities_retained']=True
    pop={};n=520
    for i in range(n):unified.acquire(pop,np.eye(1,n,i).ravel(),np.eye(1,n,(i+1)%n).ravel())
    assert len(pop)==520;assert len(obs.types('r*600'))==600
    checks['no_32_slot_or_512_coordinate_limit']=True
    runs=[]
    for seed in range(3):
        rg=np.random.default_rng(seed+501203);x=rg.integers(0,2,size=800)
        for i in range(2,len(x)):x[i]=x[i-1]^x[i-2]^int(rg.random()>.92)
        lab,I=educate([[int(x[i-1]),int(x[i])] for i in range(1,500)]);core=lab.o.core
        assert sum(I.dyad_state['population'].values())==498
        core.reset_actuality(I);scores=[0,0];count=0
        for i in range(501,len(x)-1):
            o=core.observe(I,[int(x[i-1])],[int(x[i])],kind='sequence',hard=True);core.maintain_actuality(o)
            before=copy.deepcopy(I.dump());q=core.maintain_actuality(core.observe(I,[int(x[i])],None,kind='sequence',hard=True),commit=False)
            assert I.dump()==before
            p0=core.execute(I,[int(x[i])],None,hard=True)
            scores[0]+=int(p0['plus'][0]>=.5)==x[i+1];scores[1]+=int(q['plus'][0]>=.5)==x[i+1];count+=1
        runs.append(dict(seed=seed,cases=count,independent=scores[0]/count,live=scores[1]/count))
        before=I.dump()
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'s.json';lab.o.save(path);J=BipolarOS.load(path).instructions['x'];assert J.dump()==before
        mass=copy.deepcopy(I.dyad_state['population']);core.reset_actuality(I);assert not state(I)['b1'] and I.dyad_state['population']==mass
    checks['probe_nonmutation_checkpoint_reset']=True
    # Interleave a distributed observed experience with chronological witnesses;
    # both share exactly one address space and one population.
    lab,I=educate([[0.,1.],[1.,0.],[0.,1.]])
    core=lab.o.core;p=np.array([.4,.6]);q=np.array([.7,.3]);before=copy.deepcopy(I.dump());o=core.observe(I,experience=(p,q));assert I.dump()==before
    core.maintain_actuality(o);assert len(I.dyad_state['population'])==3 and any(k.startswith('[') for k in I.dyad_state['population'])
    checks['mixed_actuality_acquisition_same_population']=True
    # Same raw data in new measurement units; no external temperature tuning.
    a=rng.normal(size=50);b=a**2+.03*rng.normal(size=len(a));l1=new();l2=new();cfg={'left':['r'],'right':['r'],'order':None};A=B=None
    for u,v in zip(a,b):
        obs.acquire(l1,'z',cfg,A,[float(u),float(v)]);A=l1.o.instructions['z'];obs.acquire(l2,'z',cfg,B,[float(u*17),float(v*3)]);B=l2.o.instructions['z']
    for u in rng.normal(size=20):
        r1=l1.o.core.execute(A,[float(u)],None,temperature=.01);r2=l2.o.core.execute(B,[float(u*17)],None,temperature=10.)
        assert abs(r1['plus'][0]-r2['plus'][0]/3)<1e-9
    checks['unit_and_temperature_invariance']=True
    assert set(A.dyad_state).isdisjoint({'P1','Y2','P2','mass2','h2','lp2','actuality3','edges'})
    checks['no_secondary_B2_store']=True
    result=dict(checks=checks,max_dense_error=max_error,recurrence=runs)
    print(json.dumps(result,indent=2));Path(output_path).write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':run()
