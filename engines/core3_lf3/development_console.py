"""Interactive persistent developmental observer console. Run from Release 04 root."""
import argparse,json,shlex,sys,os
from pathlib import Path
import numpy as np
from developmental import Developmental
import previous_benchmark as previous

def main():
 p=argparse.ArgumentParser();p.add_argument('--state',default='development_state.json');p.add_argument('--adult',action='store_true');p.add_argument('--new',action='store_true');a=p.parse_args();path=Path(a.state)
 if path.exists() and not a.new:m=Developmental.load(path)
 else:m=Developmental(previous.adult(Path.cwd()) if a.adult else None);m.begin('stream');m.save(path)
 def status():return dict(scope=m.scope,observations=len(m.s),targets=len(m.targets),active=m.active,bank=m.bank,objects=len(m.o.instructions),candidate_evaluations=m.cost,native_ticks=m.o.core.ticks,last_cycle=m.trace[-1] if m.trace else None)
 def show(x):print(json.dumps(x,indent=2,ensure_ascii=False))
 def feed(s):
  for x in s:
   m.observe(x,m.scope!='framed' or len(m.s)%4==3);n=len(m.targets)
   if (m.scope!='framed' or len(m.s)%4==0) and n>=16 and ((n&(n-1))==0 or n%128==0) and len(m.s)>m.horizon:
    show(m.cycle())
  m.save(path)
 def parse(s):
  chars=''.join(s.split())
  if any(c not in '01234567' for c in chars):raise ValueError('symbols must be digits 0–7, with optional whitespace')
  return list(map(int,chars))
 print('SynPre Developmental 01 — :help for commands');show(status())
 for line in sys.stdin:
  try:
   line=line.strip()
   if not line:continue
   if not line.startswith(':'):feed(parse(line));continue
   cmd,*args=shlex.split(line[1:]);
   if cmd in ('quit','exit'):m.save(path);break
   elif cmd=='help':print(':status  :begin stream|framed  :run FILE  :cycle  :predict  :end  :objects  :inspect NAME  :execute NAME minus=0,1  :save FILE  :restore FILE  :new  :adult  :quit\nStream: digits 0–7; framed: four symbols per example, three observations and one outcome. Automatic cycles at 16,32,64,128,... targets, and every 128 thereafter. :cycle explicitly triggers an additional cycle. :end commits the active observer if its validation exceeded marginal baseline. :predict completes the next symbol without acquisition.')
   elif cmd=='status':show(status())
   elif cmd=='begin':
    if args[0] not in ('stream','framed'):raise ValueError('expected stream or framed')
    m.horizon=3 if args[0]=='framed' else 8;m.begin(args[0]);m.save(path)
   elif cmd=='run':feed(parse(Path(args[0]).read_text()))
   elif cmd=='cycle':show(m.cycle());m.save(path)
   elif cmd=='end':
    if m.active is None or m.records[m.active]['examples']!=len([i for i in m.targets if i>=m.horizon]):show(m.cycle())
    show(dict(committed=m.end(),bank=m.bank));m.save(path)
   elif cmd=='predict':
    if m.active is None:raise ValueError('no active observer; run a cycle first')
    if m.scope=='framed' and len(m.s)%4!=3:raise ValueError('in framed mode supply three input symbols before prediction')
    pred=m.predict(np.asarray(m.s+[0]),np.array([len(m.s)]))[0];show(dict(probabilities=pred.tolist(),modes=np.flatnonzero(np.isclose(pred,pred.max())).tolist()))
   elif cmd=='objects':show(m.o.status()['instructions'])
   elif cmd=='inspect':show(m.o.instructions[args[0]].dump())
   elif cmd=='execute':
    kw={}
    for arg in args[1:]:
     k,v=arg.split('=',1);kw[k]=[None if x=='?' else float(x) for x in v.split(',')]
    show(m.o.execute(args[0],hard=True,**kw))
   elif cmd=='save':m.save(args[0])
   elif cmd=='restore':m=Developmental.load(args[0]);m.save(path)
   elif cmd in ('new','adult'):
    m=Developmental(previous.adult(Path.cwd()) if cmd=='adult' else None);m.begin('stream');m.save(path)
   else:raise ValueError('unknown command; :help')
  except Exception as e:print('ERROR:',e,file=sys.stderr)
if __name__=='__main__':main()
