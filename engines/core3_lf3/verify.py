"""Reproducible tests of operational semantics and limited developmental competence."""
import json, tempfile, time
from pathlib import Path
import numpy as np
from synpre import Core, Instruction, BipolarOS

def tests():
 c=Core(); I=Instruction('a',[[0],[0],[1]],[[0],[1],[1]],['a','b','c']);J=Instruction('b',[[0],[1],[1]],[[2],[2],[3]],['d','e','f']); K=c.compose(I,J,'ab');Q=c.quotient(K,'q');A=c.assimilate(Q,'learned');
 assert len(K.symbols)==5 and len(Q.symbols)==4
 for x in [None,[0],[1]]:
  for y in [None,[2],[3]]:
   for hard in [True,False]:
    p=c.execute(K,x,y,hard=hard);q=c.execute(Q,x,y,hard=hard);a=c.execute(A,x,y,hard=hard)
    assert p['status']==q['status']==a['status'];assert np.allclose(p['minus'],q['minus']) and np.allclose(p['plus'],q['plus']);assert np.allclose(p['plus'],a['plus'],atol=1e-8)
 assert len(c.execute(I,None,None,hard=True)['support'])==3
 assert c.execute(I,[1],[0],hard=True)['status']=='contradiction'
 assert c.execute(I,[0],None,hard=True)['plus']==[.5]
 assert c.execute(c.reverse(I,'inv'),[1],None,hard=True)['plus']==[.5]
 rng=np.random.default_rng(42);X=rng.normal(size=(100,6));grid=c.learn_grid('grid',X,3,4,True)
 for x in X:
  left=[float(x[0]),None,float(x[2])];right=[None,float(x[4]),None];r=c.execute(grid,left,right,mode='local',sweeps=4);q=c.execute(grid,left,right);assert all(a>=b-1e-10 for a,b in zip(r['trace'],r['trace'][1:]));assert q['energy']<=r['energy']+1e-9
  y=grid.Y;obs=np.array([x[0],x[2],x[4]]);e=((y[:,[0,2,4]]-obs)**2).sum(1);assert abs(e.min()-q['energy'])<1e-9
 assert c.choose(['a','b'],[1.,.4],[0,1],.2)=='b'
 assert c.choose(['a','b'],[1.,.4],[0,1],1.)=='a'
 o=BipolarOS();o.install(grid);o.regulated('grid',[1.,None,2.],None);p=o.pending.copy()
 with tempfile.TemporaryDirectory() as d:
  f=Path(d)/'state.json';o.save(f);o2=BipolarOS.load(f);assert o2.pending==p;assert o.feedback([1.,2.,2.],[1.,2.,3.])==o2.feedback([1.,2.,2.],[1.,2.,3.]);assert o.stats==o2.stats
 return dict(quotient_and_assimilation_cases=18,local_exact_cases=100,void=True,contradiction=True,bidirectional=True,regulatory_choice=True,checkpoint_pending_feedback=True,raw_paths=len(K.symbols),quotient_witnesses=len(Q.symbols),assimilation_max_error=A.provenance['max_error'])

def composition_trials():
 rows=[]
 for seed in range(12):
  rng=np.random.default_rng(seed+800);n=12;eye=np.eye(n).tolist();A=rng.permutation(n);B=rng.permutation(n);T=B[A[B]];ids=rng.permutation(n);ex=lambda p,ids:[[eye[i],eye[p[i]]] for i in ids];o=BipolarOS();o.educate('A',ex(A,range(n)));o.educate('B',ex(B,range(n)))
  t=time.perf_counter();report=o.study('new',['A','B'],ex(T,ids[:5]),ex(T,ids[5:8]),depth=4,patience=3);dt=time.perf_counter()-t;I=o.instructions['new'];J=o.assimilate('new','learned');correct=0;rev=0
  for i in ids[8:]:
   p=o.execute('new',eye[i],None,hard=True);q=o.execute('learned',eye[i],None,hard=True);assert np.allclose(p['plus'],q['plus'],atol=1e-8);correct+=int(np.argmax(p['plus'])==T[i]);q=o.execute('new',None,eye[T[i]],hard=True);rev+=int(np.argmax(q['minus'])==i)
  seq=report['program'];same=0
  for i in range(n):
   x=eye[i]
   for name in seq:x=o.execute(name,x,None,hard=True)['plus']
   y=o.execute('new',eye[i],None,hard=True)['plus'];same+=int(np.allclose(x,y))
  rows.append(dict(seed=seed,program=seq,correct=correct,reverse_correct=rev,test=4,examined=report['examined'],seconds=dt,sequential_fused_equal=same,domain=n,assimilation_error=J.provenance['max_error']))
 return rows

def developmental_trial():
 o=BipolarOS();o.curriculum(json.loads(Path('curricula/development.json').read_text())); r=o.history[-1]; h=json.loads(Path('curricula/development_heldout.json').read_text()); correct=sum(np.allclose(o.execute('second_generation',x,hard=True)['plus'],y) for x,y in h); assert correct==len(h) and 'invented' in r['program'];return dict(program=r['program'],correct=int(correct),test=len(h),examined=r['examined'])

def regulation_trials():
 rows=[]
 for seed in range(8):
  rng=np.random.default_rng(1200+seed);B=rng.choice([-1.,1.],size=(1700,4));F=np.c_[B,B[:,0]*B[:,1],B[:,2]*B[:,3]];C=rng.normal(size=(6,10));X=F@C/np.sqrt(6)+rng.normal(0,.15,(len(B),10));o=BipolarOS();I=o.install(o.core.learn_grid('world',X[:900],5,4,True,seed,epochs=2));scores={k:[] for k in ['direct','one','four','exact','regulated']};works={k:[] for k in scores};selected={k:0 for k in ['direct','one','four','exact']}
  for t,x in enumerate(X[900:]):
   m=rng.random(10)<(.7 if t<600 else .35);m[0]=True;m[-1]=False;obs=[float(v) if b else None for v,b in zip(x,m)];reg=o.regulated('world',obs[:5],obs[5:],weight=.35,explore=t<400);loss=o.feedback(x[:5].tolist(),x[5:].tolist())
   if t<400:continue
   scores['regulated'].append(loss);works['regulated'].append(reg['work']);selected[reg['mode']]+=1
   for k in ['direct','one','four','exact']:
    r=o.execute('world',obs[:5],obs[5:],mode=k if k in ['direct','exact'] else 'local',sweeps=1 if k=='one' else 4);p=np.r_[r['minus'],r['plus']];scores[k].append(float(np.mean((x[~m]-p[~m])**2)));works[k].append(r['work'])
  rows.append(dict(seed=seed,loss={k:float(np.mean(v)) for k,v in scores.items()},work={k:float(np.mean(v)) for k,v in works.items()},selected=selected,test=400))
 return rows
if __name__=='__main__':
 result={'semantics':tests(),'composition':composition_trials(),'development':developmental_trial(),'regulation':regulation_trials()};Path('results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result['semantics'],indent=2));print('composition',sum(x['correct'] for x in result['composition']),sum(x['test'] for x in result['composition']));print('regulation mean', {k:[round(float(np.mean([x[a][k] for x in result['regulation']])),4) for a in ('loss','work')] for k in result['regulation'][0]['loss']})
