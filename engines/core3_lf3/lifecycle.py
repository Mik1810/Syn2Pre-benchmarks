"""Continuous lifetime test with frozen recall of earlier acquired observers."""
import argparse,sys,os,copy,tempfile,json
from pathlib import Path
import numpy as np
import previous_benchmark as old
from benchmark import train,data,fingerprint

def main():
 p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('--reps',type=int,default=3);p.add_argument('--out',default=str(Path(__file__).with_name('lifecycle_results.json')));a=p.parse_args();root=Path(a.root).resolve();sys.path.insert(0,str(root));os.chdir(root)
 from developmental import Developmental,metrics
 base=old.adult(root);names=list(base.instructions);hash0=fingerprint(base,names);out=[]
 for j in range(a.reps):
  for age in ('newborn','adult'):
   m=Developmental(copy.deepcopy(base) if age=='adult' else None,horizon=3);saved=[];steps=[]
   for i,task in enumerate(['xor','and','or','parity3','andxor','mux','sum','random','xor']):
    p=np.random.default_rng(991000+j*100+i).permutation(8);s=data(task,777000+j*100+i,256,p);test=data(task,888000+j*100+i,256,p);idx=np.arange(3,len(test),4);trace=train(m,s,steps=(64,128,256),test=test);n=m.active;pred=m.predict(test,idx);saved.append((n,test,idx,pred));assert all(np.array_equal(z,m.predict(x,q,observer=k)) for k,x,q,z in saved);steps.append(dict(task=task,final=trace[-1],stored=len(m.records),active_bank=len(m.bank),recall_checks=len(saved)))
   with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'state.json';m.save(path);q=Developmental.load(path);assert all(np.array_equal(z,q.predict(x,ix,observer=k)) for k,x,ix,z in saved)
    if age=='adult':assert fingerprint(q.o,names)==hash0
    out.append(dict(seed=j,age=age,steps=steps,recall_checks=sum(r['recall_checks'] for r in steps)+len(saved),save_bytes=path.stat().st_size,exact_recall=True,adult_education_retained=age=='adult'))
  print('seed',j,'done',flush=True)
 Path(a.out).write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
