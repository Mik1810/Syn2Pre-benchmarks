"""Core 03 causal tests, using the existing School observation adapter."""
import json, tempfile, copy
from pathlib import Path
import numpy as np
from lecture import live
from synpre import BipolarOS, Instruction
import observations as obs
from synpre.actuality import state

def gen(n,rng,p=.92):
    x=rng.integers(0,2,size=n,dtype=np.int8)
    for t in range(2,n):x[t]=x[t-1]^x[t-2]^int(rng.random()>p)
    return x

def run():
    rows=[];checks={}
    for seed in range(3):
        rng=np.random.default_rng(501203+seed);tr=gen(500,rng);te=gen(300,rng)
        c=live.new('cycle'+str(seed));lab=c.lab
        for l in (':new',':sequence cycle 1 s',':learn'):live.cmd(c,l)
        obs.observe(lab,' '.join(map(str,tr)));I=lab.o.instructions['cycle'];core=lab.o.core
        assert sum(state(I)['edges'].values())==len(tr)-2
        live.cmd(c,':freeze');live.cmd(c,':context');assert not state(I)['b1'] and state(I)['edges']
        b1ok=ok=used=0;loss=loss0=0.
        for i,v in enumerate(te):
            obs.observe(lab,str(v))
            if i>=1:
                aa=state(I);assert abs(sum(aa['b1'].values())-1)<1e-10
                if aa['b2']:
                    marg={}
                    for k,w in aa['b2'].items():j=k.split(':')[1];marg[j]=marg.get(j,0.)+w
                    assert set(marg)==set(aa['b1']) and all(abs(marg[j]-aa['b1'][j])<1e-10 for j in marg)
            if 1<=i<len(te)-1:
                before=copy.deepcopy(state(I));q=obs.observe(lab,'?');q0=obs.observe(lab,str(v)+' ?');assert before==state(I)
                pred=int(q['completed'][-1]);p0=int(q0['completed'][-1]);y=int(te[i+1]);ok+=pred==y;b1ok+=p0==y;used+=q['actuality']['temporal_used'];
                p=q['symbol_weights']['1'].get(str(y),0.);p0=q0['symbol_weights']['1'].get(str(y),0.);loss-=np.log(max(p,1e-12));loss0-=np.log(max(p0,1e-12))
            if i==150:
                with tempfile.TemporaryDirectory() as td:
                    p=Path(td)/'s.json';lab.o.save(p);new=BipolarOS.load(p);J=new.instructions['cycle'];assert J.dump()==I.dump();
                    e=obs.encode([str(v),None],['s','s'],I.provenance['vocabulary']);m=I.minus.shape[1]
                    r=core.maintain_actuality(core.observe(I,e[:m],e[m:],kind='sequence',hard=True),commit=False)
                    r2=new.core.maintain_actuality(new.core.observe(J,e[:m],e[m:],kind='sequence',hard=True),commit=False);assert r==r2
        n=len(te)-2;rows.append(dict(seed=seed,cases=n,live_accuracy=ok/n,independent_accuracy=b1ok/n,temporal_coverage=used/n,live_logloss=loss/n,independent_logloss=loss0/n,temporal_objects=len(state(I)['edges'])))
        print(rows[-1],flush=True)
    # Independent records do not learn transitions; observed data does not advance on probe.
    c=live.new('records');lab=c.lab
    for l in (':new',':relation rr r s',':learn','0 A','1 B',':freeze'):live.cmd(c,l)
    I=lab.o.instructions['rr'];before=copy.deepcopy(state(I));obs.observe(lab,'0 ?');assert state(I)==before
    obs.observe(lab,'0 A');assert state(I)['events']==before['events']+1 and not state(I)['edges']
    checks.update(checkpoint=True,probe_nonmutation=True,context_reset_preserves_edges=True,b2_marginal_equals_b1=True,independent_records_no_temporal_edges=True,frozen_live_input_advances=True)
    result=dict(runs=rows,mean={k:float(np.mean([r[k] for r in rows])) for k in ['live_accuracy','independent_accuracy','temporal_coverage','live_logloss','independent_logloss']},checks=checks)
    Path('actuality_results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result['mean'],indent=2))
if __name__=='__main__':run()
