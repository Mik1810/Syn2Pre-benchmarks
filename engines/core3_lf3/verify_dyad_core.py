"""Verification of actual graded branch and explicitly labelled compatibility paths."""
import os,json,copy,tempfile,hashlib,sys
from pathlib import Path
import numpy as np
from synpre import Core, Instruction, BipolarOS
from syn2lab import Syn2Lab
from unified_lab import Controller
from school.bench import digest
from verify import tests, composition_trials, developmental_trial
from lecture import live
from synpre.core import boundary
import observations as obs
ROOT=Path(__file__).parent
os.chdir(ROOT)
os.environ['SYNPRE_CORE']='dyad'
os.environ['SYNPRE_DYAD_FEEDBACK']='1'
res={}
def ck(name,val=True):
 assert val,name
 res[name]=True;print('PASS',name,flush=True)

def train(name,rows,scheme='r* s'):
 c=live.new(name)
 for l in (':new',':relation '+name+' '+scheme,':learn'):live.cmd(c,l)
 for row in rows:live.cmd(c,' '.join(map(str,row)))
 live.cmd(c,':freeze');return c

# Small exact compatibility checks on the unchanged structural interface.
res['legacy_semantics']=tests();ck('legacy structural, grid and pending-feedback checks')
res['legacy_composition_correct']=sum(r['correct'] for r in composition_trials());ck('legacy 12 composition trials',res['legacy_composition_correct']==48)
res['legacy_development']=developmental_trial();ck('legacy developmental curriculum')
# Typed expansion, repeated witness, and persistence with both maps.
c=train('small',[[1.,2.,'A'],[3.,4.,'B'],[1.,2.,'A'],[0.,0.,'C']]);I=c.lab.o.instructions['small'];s=I.dyad_state
ck('newborn acquired B1 and B2',s['events']==4 and len(I.symbols)==3 and len(s['mass2'])>0 and s['Y2'].shape[1]==6)
ck('categorical expansion retains prior connections',s['h1'].shape==(3,5) and I.mass.tolist()==[2.,1.,1.])
ck('hard exact compatibility and contradiction',c.lab.o.core.execute(I,[1.,2.],None,hard=True)['plus']==[1.,0.,0.] and c.lab.o.core.execute(I,[999.,999.],None,hard=True)['status']=='contradiction')
# Compare actual feedback, not merely a readout of B2.
raw=np.genfromtxt('lecture/data/wine_train_raw.csv',delimiter=',',dtype=str,skip_header=1);test=np.genfromtxt('lecture/data/wine_test_raw.csv',delimiter=',',dtype=str,skip_header=1)
trainrows=[[*map(float,row[:-1]),row[-1]] for row in raw];testrows=[[*map(float,row[:-1]),row[-1]] for row in test]
base=train('wine_raw',trainrows);J=base.lab.o.instructions['wine_raw'];core=base.lab.o.core;before=digest(base.lab.o)
ck('both psi fields evolve',np.std(J.dyad_state['lp1'])>0 and np.std(J.dyad_state['lp2'])>0)
# No target leakage: only pass encoded observed input and an absent symbolic boundary.
qs=[row[:-1] for row in testrows];pred=[];passive=[];erased=[];feedback_change=[];b2_cycle_change=[];temps=[]
E=Instruction.load(copy.deepcopy(J.dump()));n=len(E.symbols);E.dyad_state['Y2']=np.empty((0,2*n));E.dyad_state['P2']=np.empty((0,2*n));E.dyad_state['h2']=np.empty((0,2*n));E.dyad_state['lp2']=np.empty((0,2*n));E.dyad_state['mass2']=np.empty(0);E.dyad_state['last2']=np.empty(0)
for x in qs:
 r=core.execute(J,x,temperature=.00001);r2=core.execute(J,x,temperature=1000.);p=core.dyad_execute(J,x,coupling=False);e=core.dyad_execute(E,x)
 temps.append(np.max(np.abs(np.array(r['weights'])-r2['weights'])));feedback_change.append(np.sum(np.abs(np.array(r['weights'])-p['weights'])));b2_cycle_change.append(np.sum(np.abs(np.array(r['dyad']['cycles'][0]['b2'])-r['dyad']['cycles'][1]['b2'])))
 pred.append(np.argmax(r['plus']));passive.append(np.argmax(p['plus']));erased.append(np.argmax(e['plus']));assert np.allclose(p['weights'],e['weights'])
ck('temperature invariant graded execution',max(temps)==0)
ck('B2 causally changes B1 activation',max(feedback_change)>1e-6)
ck('changed B1 actuality acts back on B2',max(b2_cycle_change)>1e-6)
ck('B2 erasure equals passive B1 for fixed acquired B1')
ck('frozen queries preserve both acquired states',digest(base.lab.o)==before)
vocab=J.provenance['vocabulary'][-1];targets=[vocab.index(row[-1]) for row in testrows]
res['raw_wine']={'coupled_accuracy':float(np.mean(np.array(pred)==targets)),'passive_accuracy':float(np.mean(np.array(passive)==targets)),'erased_accuracy':float(np.mean(np.array(erased)==targets)),'mean_b1_feedback_l1':float(np.mean(feedback_change)),'max_b1_feedback_l1':float(max(feedback_change)),'mean_b2_reentry_l1':float(np.mean(b2_cycle_change)),'B1':len(J.symbols),'B2':len(J.dyad_state['mass2'])}
# Acquisition with passive B2 as a separate ablation.
os.environ['SYNPRE_DYAD_FEEDBACK']='0';P=train('wine_passive',trainrows);K=P.lab.o.instructions['wine_passive'];os.environ['SYNPRE_DYAD_FEEDBACK']='1'
res['raw_wine']['passive_acquisition_and_inference_accuracy']=float(np.mean([np.argmax(core.dyad_execute(K,x,coupling=False)['plus'])==y for x,y in zip(qs,targets)]));res['raw_wine']['acquired_psi1_max_difference']=float(np.max(np.abs(J.dyad_state['lp1']-K.dyad_state['lp1'])))
ck('B2 changes acquisition, not only inference',res['raw_wine']['acquired_psi1_max_difference']>1e-9)
# Scale invariance through independent re-education in new units.
factors=10.**np.resize(np.array([-2,0,1,2,3],float),len(qs[0]));U=train('wine_units',[[*(np.asarray(row[:-1])*factors),row[-1]] for row in trainrows]);UI=U.lab.o.instructions['wine_units'];errs=[]
for x in qs:errs.append(np.max(np.abs(np.asarray(core.dyad_execute(J,x)['weights'])-core.dyad_execute(UI,np.asarray(x)*factors)['weights'])))
res['unit_change_max_activation_difference']=float(max(errs));ck('unit change invariance',max(errs)<1e-9)
# Checkpoint and reversed dyad: the structural reverse transports both maps.
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/'state.json';base.lab.o.save(p);new=BipolarOS.load(p);Q=new.instructions[J.name];r=core.dyad_execute(J,qs[0]);r2=new.core.dyad_execute(Q,qs[0]);ck('checkpoint restores identical graded activation and B2 state',r==r2 and Q.dump()==J.dump())
 R=core.reverse(J,'reverse');rr=core.dyad_execute(R,None,qs[0]);ck('reverse transports both learned maps',np.allclose(rr['weights'],r['weights'],atol=1e-12) and np.allclose(rr['minus'],r['plus']))
# Explicit no-input alternation, not part of a frozen examination.
r=core.dyad_step(J,steps=8);p=core.dyad_step(J,steps=8,coupling=False);res['unclamped']={'coupled_trace_l1':[t['change'] for t in r['trace']],'difference_from_passive':float(np.sum(np.abs(np.array(r['b1'])-p['b1'])))}
ck('unclamped internal alternation depends on B2',res['unclamped']['difference_from_passive']>1e-6);ck('uncommitted internal probe preserves state',digest(base.lab.o)==before)
T=Instruction.load(copy.deepcopy(J.dump()));t=core.dyad_step(T,steps=3,commit=True);ck('committed actuality persists',np.allclose(T.dyad_state['last1'],t['b1']))
# Explicit compatibility warning for structural operations that do not yet transport dyad state.
Q=core.quotient(J,'q');ck('adaptive quotient explicitly marked legacy',Q.dyad_state is None and 'not transported' in Q.provenance['dyad_status'])
Path('dyad_verification.json').write_text(json.dumps(res,indent=2,allow_nan=False));print(json.dumps(res,indent=2))
