import json,tempfile,hashlib
from pathlib import Path
from itertools import product
import numpy as np
from lab import Lab
from unified_lab import Controller
from serial_interpreter import NAME
ROOT=Path(__file__).parent

def main():
 with tempfile.TemporaryDirectory() as t:
  ctl=Controller(Lab(Path(t)/'test.json'))
  def call(s):return ctl.control(s)['result']
  call(':new'); results={}
  results['education']=call(':serial-learn education/history_A.txt')
  original=ctl.lab.o.instructions[NAME].dump()
  for mask in ['0N??','1N??','?N1?','?N??','0N0?','????']:
   results[mask]=call(':serial-query '+mask)
  assert all(s[2]=='1' for s in results['0N??']['alternatives'])
  assert all(s[0]=='0' for s in results['?N1?']['alternatives'])
  assert results['0N0?']['status']=='unsupported'
  results['run']=call(':serial-run 0NON');assert results['run']['output']=='0'
  # Independent oracle; excluded from runtime path.
  n=0
  for k in range(6):
   for word in product('INZO',repeat=k):
    for v in (0,1):
     x=v
     for ch in word:x={'I':x,'N':1-x,'Z':0,'O':1}[ch]
     # Controller persists after every command, so this also exercises checkpointing.
     assert call(':serial-run '+str(v)+''.join(word))['output']==str(x);n+=1
  assert ctl.lab.o.instructions[NAME].dump()==original
  results['frozen_examinations']=n
  results['reverse']=call(':reverse lesson.serial lesson.reverse')
  results['compose']=call(':compose lesson.serial lesson.serial lesson.two')
  results['quotient']=call(':quotient lesson.two lesson.two.q')
  # Persistence in same browser/terminal machine checkpoint.
  call(':save '+str(Path(t)/'snapshot.json'))
  call(':serial-learn education/history_B.txt');results['conflict']=call(':serial-run 0NON');assert results['conflict']['status']=='ambiguous'
  call(':restore '+str(Path(t)/'snapshot.json'));assert call(':serial-run 0NON')['output']=='0'
  results['restored']=True
  results['native_hashes']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'synpre').glob('*.py')}
  print(json.dumps(results,indent=2));(ROOT/'lesson2_results.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':main()
