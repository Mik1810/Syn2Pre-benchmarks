"""Independent examination; no grammar oracle is imported by the runtime."""
import json, tempfile, hashlib, sys
from pathlib import Path
from lab import Lab
from raw_stream import learn, check, query, next_block, read_raw
ROOT=Path(__file__).parent
p=ROOT/'raw_education'; e=json.loads((p/'examination.json').read_text()); curriculum=json.loads((p/'develop.json').read_text())
def run(text, probes):
 with tempfile.TemporaryDirectory() as t:
  l=Lab(Path(t)/'state.json');o=l.o
  education=learn(l,'raw.delay4',4,text)
  assert not education['capacity_misses']; o.curriculum(curriculum)
  details={}
  for name in ('raw.observed','raw.syntax'):
   snapshot=o.instructions[name].dump(); results={}
   for group,examples in probes.items():
    rows=[check(o,name,s) for s in examples]; results[group]={'accepted':sum(r['all_supported'] for r in rows),'total':len(rows),'windows':sum(r['windows'] for r in rows),'supported':sum(r['supported'] for r in rows),'flags':[r['all_supported'] for r in rows]}
   assert snapshot==o.instructions[name].dump();details[name]=results
  return dict(education=education,relations={n:len(i.symbols) for n,i in o.instructions.items()},results=details,audit=o.core.audit),o

def main():
 training=read_raw(p/'history.txt');groups={k:e[k] for k in ('training','withheld','violations')};assert training==''.join(groups['training'])
 assert not set(groups['training'])&set(groups['withheld'])
 primary,o=run(training,groups)
 # Bijective relabeling, including space, full stop and newline. No linguistic characters remain.
 alphabet=sorted(set(training+''.join(groups['violations']))); trans={ord(c):chr(0x410+i) for i,c in enumerate(reversed(alphabet))}
 relabeled,_=run(training.translate(trans),{k:[s.translate(trans) for s in v] for k,v in groups.items()})
 for n in primary['results']:
  for g in groups: assert primary['results'][n][g]['flags']==relabeled['results'][n][g]['flags']
 opposite,_=run(read_raw(p/'opposite.txt'),groups)
 primary['completion_example']=next_block(o,'raw.syntax','cat ')
 # Inspect native acceptance of a literal ? in a separate raw memory.
 with tempfile.TemporaryDirectory() as t:
  l=Lab(Path(t)/'literal.json');learn(l,'literal',2,'a?b!a?b!\n');r=query(l.o,'literal','a?b!',[]); assert r['support']
 r=primary['results'];assert r['raw.observed']['withheld']['accepted']==0 and r['raw.syntax']['withheld']['accepted']==24 and r['raw.syntax']['violations']['accepted']==0
 result=dict(primary=primary,relabeled=relabeled,opposite=opposite,literal_question_mark=True,alphabet_size=len(alphabet),kernel_sha256={f:hashlib.sha256((ROOT/'synpre'/f).read_bytes()).hexdigest() for f in ('core.py','os.py','__init__.py')})
 (p/'results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
