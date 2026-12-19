"""Chronological transfer benchmark, native frozen readout, independent exams."""
import argparse,copy,json,os,sys,time,tempfile,hashlib
from pathlib import Path
import numpy as np
import previous_benchmark as old

def data(task,seed,n,perm=None,shuffle=False):
 rng=np.random.default_rng(seed);a,b,c=rng.integers(0,8,(3,n));p=np.arange(8) if perm is None else perm
 if task=='xor':y=b^c
 elif task=='and':y=b&c
 elif task=='or':y=b|c
 elif task=='parity3':y=a^b^c
 elif task=='andxor':y=(a&b)^c
 elif task=='mux':y=(a&b)|((7^a)&c)
 elif task=='sum':y=(b+c)%8
 elif task=='random':y=rng.integers(0,8,n)
 else:raise ValueError(task)
 y=p[y];y=rng.permutation(y) if shuffle else y
 return np.stack([a,b,c,y],axis=1).ravel()

def fingerprint(o,names):return hashlib.sha256(json.dumps({n:o.instructions[n].dump() for n in names},sort_keys=True).encode()).hexdigest()

def train(m,s,scope='framed',steps=(16,32,64,128),test=None):
 from developmental import metrics
 m.begin(scope);out=[];prev=0;start=m.cost;t0=m.o.core.ticks
 for h in steps:
  stride=4 if scope=='framed' else 1
  for i in range(prev*stride,h*stride):m.observe(s[i],scope!='framed' or i%4==3)
  prev=h;r=m.cycle();row=dict(checkpoint=h,**r,cumulative_candidates=m.cost-start,native_learning_ticks=m.o.core.ticks-t0)
  if test is not None:
   idx=np.arange(3,len(test),4) if scope=='framed' else np.arange(m.horizon,len(test))
   before=m.o.core.ticks;pred=m.predict(test,idx);row.update(metrics(pred,test[idx]),exam_native_ticks=m.o.core.ticks-before);t0+=m.o.core.ticks-before
  out.append(row)
 m.end();return out

def main():
 p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('--reps',type=int,default=8);p.add_argument('--start',type=int,default=0);p.add_argument('--out',default=str(Path(__file__).with_name('results.json')));p.add_argument('--streams',action='store_true');a=p.parse_args();root=Path(a.root).resolve();sys.path.insert(0,str(root));os.chdir(root)
 from developmental import Developmental
 base=old.adult(root);names=list(base.instructions);hash0=fingerprint(base,names);source=['xor','and','or'];tasks=['xor','and','or','parity3','andxor','mux','sum','random'];out=[];sources=[];stream_rows=[];checks=[];t=time.perf_counter()
 adult_template=Developmental(copy.deepcopy(base),horizon=3);newborn_template=Developmental(horizon=3);print('adult objects',len(names),'generated logic',len(adult_template.tables),flush=True)
 for j in range(a.start,a.start+a.reps):
  seeded={}
  for label,template,shuf in [('newborn',newborn_template,False),('adult',adult_template,False),('shuffled',newborn_template,True)]:
   m=copy.deepcopy(template)
   for k,task in enumerate(source):
    s=data(task,100000+j*100+k,256,shuffle=shuf);rr=train(m,s,steps=(64,128,256));sources.append(dict(seed=j,age=label,task=task,trace=rr,bank=list(m.bank)))
   seeded[label]=m
  with tempfile.TemporaryDirectory() as td:
   m=seeded['adult'];test=data('xor',999000+j,128);idx=np.arange(3,len(test),4);pp=m.predict(test,idx);path=Path(td)/'m.json';m.save(path);restored=Developmental.load(path);assert np.array_equal(pp,restored.predict(test,idx));assert fingerprint(restored.o,names)==hash0;seeded['adult']=restored
  for k,task in enumerate(tasks):
   perm=np.random.default_rng(600000+j*100+k).permutation(8);s=data(task,200000+j*100+k,128,perm);exam=data(task,300000+j*100+k,256,perm)
   for label,template in [('fixed',newborn_template),('newborn_fresh',newborn_template),('newborn_reuse',seeded['newborn']),('adult_fresh',adult_template),('adult_reuse',seeded['adult']),('shuffled_reuse',seeded['shuffled'])]:
    m=copy.deepcopy(template)
    if label=='fixed':m.mode='fixed';m.feedback=False;m.persist=False
    rows=train(m,s,test=exam);retained=fingerprint(m.o,names)==hash0 if label.startswith('adult') else None
    if retained is not None:assert retained
    out.append(dict(seed=j,task=task,mode=label,steps=rows,prior_education_retained=retained,source_bank_size=len(template.bank)))
   print('seed',j,'task',task,'elapsed',round(time.perf_counter()-t,1),flush=True)
  if a.streams:
   text=old.text_source(root)
   for k,task in enumerate(old.F):
    seq=np.asarray(old.seq(task,j,text));s=seq[:256];exam=seq[248:];
    for label,ad,feedback in [('fixed',False,False),('raw_newborn',False,False),('alternating_newborn',False,True),('raw_adult',True,False),('alternating_adult',True,True)]:
     m=Developmental(copy.deepcopy(base) if ad else None,horizon=8,feedback=feedback,mode='fixed' if label=='fixed' else 'adaptive');rr=train(m,s,scope='stream',steps=(64,128,256),test=exam);stream_rows.append(dict(seed=j,task=task,mode=label,steps=rr))
  checks.append(dict(seed=j,restore_exact=True,adult_education_retained=True));Path(a.out).write_text(json.dumps(dict(config=dict(reps=a.reps,start=a.start,source_tasks=source,target_tasks=tasks,source_examples=256,test_examples=256,checkpoints=[16,32,64,128],adult_objects=len(names),adult_witnesses=sum(len(base.instructions[n].symbols) for n in names),logic_functions=len(adult_template.tables)),raw=out,sources=sources,streams=stream_rows,checks=checks),indent=2));print('completed seed',j,flush=True)
if __name__=='__main__':main()
