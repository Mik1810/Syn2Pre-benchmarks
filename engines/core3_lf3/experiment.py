"""Teacher-authored, synthetic multilingual interaction benchmark. No live LLM calls.
Run from Release 04 root after copying both files there.
"""
import argparse,json,random,time,os
from pathlib import Path
from collections import Counter,defaultdict
from synpre.os import BipolarOS
from multilingual import Multi
from assimilation import Assimilator
LANGS=['en','it','es']
# independently authored teacher utterance families, in each language.
# S/O markers are used by the benchmark to annotate training examples only.
FRAMES={
 'en':{
 'lives_in':('S has made O their home.','In which place has S settled?','Which person has made O their home?','Has S made O their home?'),
 'studies':('S is currently pursuing studies in O.','Which subject is S currently pursuing?','Which person is pursuing studies in O?','Is S currently pursuing studies in O?'),
 'owns':('O belongs to S.','What possession belongs to S?','To whom does O belong?','Does O belong to S?'),
 'is_a':('S falls under the category of O.','Under which category does S fall?','Which things fall under the category of O?','Does S fall under the category of O?')},
 'it':{
 'lives_in':('S ha stabilito la propria residenza a O.','In quale luogo ha stabilito la residenza S?','Chi ha stabilito la propria residenza a O?','S ha stabilito la propria residenza a O?'),
 'studies':('S si dedica allo studio di O.','Di quale materia si occupa nello studio S?','Chi si dedica allo studio di O?','S si dedica allo studio di O?'),
 'owns':('O è di proprietà di S.','Quale bene è di proprietà di S?','A chi appartiene O?','O è di proprietà di S?'),
 'is_a':('S rientra nella categoria di O.','In quale categoria rientra S?','Quali elementi rientrano nella categoria di O?','S rientra nella categoria di O?')},
 'es':{
 'lives_in':('S ha fijado su residencia en O.','¿En qué lugar ha fijado su residencia S?','¿Quién ha fijado su residencia en O?','¿S ha fijado su residencia en O?'),
 'studies':('S se dedica al estudio de O.','¿A qué materia dedica sus estudios S?','¿Quién se dedica al estudio de O?','¿S se dedica al estudio de O?'),
 'owns':('O es propiedad de S.','¿Qué bien es propiedad de S?','¿A quién pertenece O?','¿O es propiedad de S?'),
 'is_a':('S pertenece a la categoría de O.','¿A qué categoría pertenece S?','¿Qué elementos pertenec a la categoría de O?','¿S pertenece a la categoría de O?')}}
FRAMES['es']['is_a']=('S pertenece a la categoría de O.','¿A qué categoría pertenece S?','¿Qué elementos pertenecen a la categoría de O?','¿S pertenece a la categoría de O?')
KINDS=['assert','forward','reverse','polar']
import re
def phrase(l,p,k,s,b):return re.sub(r'\b[SO]\b',lambda m:s if m[0]=='S' else b,FRAMES[l][p][KINDS.index(k)])
def new():
 o=BipolarOS();o.curriculum(json.loads(Path('curricula/student_01_all.json').read_text()));from linguistic import Linguist;from recursive_linguistic import Recursive;Linguist(o).load(Path('curricula/ling/02_grounding.json'));Recursive(o).teach(json.loads(Path('curricula/ling/00_recursive_all.json').read_text())['lessons']);m=Multi(o);m.load();return o,m

def expected(rows,a,p,b):
 direct={(x,r,y) for x,r,y in rows if r==p}; closure=set(direct)
 if p=='is_a':
  while True:
   nxt=closure|{(x,p,z) for x,_,y in closure for yy,_,z in direct if y==yy and x!=z}
   if nxt==closure:break
   closure=nxt
 return {t for t in closure if (a is None or t[0]==a) and (b is None or t[2]==b)}
def observed(r):
 e=r.get('evidence',[])
 return {tuple(x['triple']) for x in e} if isinstance(e,list) else set()
def main(out,cohort="dev",specificity=True):
 t0=time.perf_counter();out=Path(out);out.mkdir(parents=True,exist_ok=True)
 o,m=new();base={n:json.loads(json.dumps(i.dump())) for n,i in o.instructions.items() if not n.startswith('multi.')}; a=Assimilator(m,specificity=specificity)
 ob,mb=new(); oc,mc=new(); seed={tuple(r['triple']) for r in m.rows('facts')}; truth=set(seed); transcript=[]; exams=[]; stats=defaultdict(Counter)
 # 96 approved annotations: 48 frame families x 2 distinct examples, no test fillers.
 for l in LANGS:
  for p in FRAMES[l]:
   for k in KINDS:
    for i,(s,b) in enumerate([('Avelin','Torvessa'),('Merodan','Lunefar')]):
     text=phrase(l,p,k,s,b);spans={r:v for r,v in [('s',s),('o',b)] if r in {'assert':['s','o'],'forward':['s'],'reverse':['o'],'polar':['s','o']}[k]}
     a.observe(l,text,k,p,spans);transcript.append(dict(phase='teacher',language=l,text=text,kind=k,predicate=p,spans=spans))
 assert len(m.rows('frames'))==48
 # Native-only receives same free text; canonical-memory control receives same facts, but not acquired frames.
 facts=[]
 for li,l in enumerate(LANGS):
  for pi,p in enumerate(FRAMES[l]):
   for i in range(10):
    s=f'{cohort} person {li}{pi}{i}'; b=f'{cohort} object {li}{pi}{i}'; text=phrase(l,p,'assert',s,b); triple=(s,p,b);facts.append((l,triple));truth.add(triple)
    rr=a.say(l,text);assert rr['status']=='recorded testimony' and tuple(rr['triple'])==triple
    br=mb.say(l,text);mc.teach(triple,source='matched-memory control');transcript.append(dict(phase='interaction',language=l,text=text,expected=triple,native_baseline=br,assimilated=rr))
 # 30 explicit corrections of prior testimony, cross language. No automatic exclusivity assumption.
 for l,old in facts[::4]:
  newt=(old[0],old[1],old[2]+'new');truth.remove(old);truth.add(newt);a.correct(old,newt,'teacher correction');mc.retract(old);mc.teach(newt);transcript.append(dict(phase='correction',old=old,new=newt));
 # Additional 12 disjoint 3-hop taxonomy chains, each edge in a different language.
 for i in range(12):
  for j,l in enumerate(LANGS):
   s=f'{cohort}kind{i}level{j}';b=f'{cohort}kind{i}level{j+1}';tr=(s,'is_a',b);truth.add(tr);text=phrase(l,'is_a','assert',s,b);assert a.say(l,text)['status']=='recorded testimony';mb.say(l,text);mc.teach(tr);transcript.append(dict(phase='interaction',language=l,text=text,expected=tr))
 # Explicit checkpoint then restore; disconnect external model variable, no calls in exam.
 path=out/'educated.json';o.save(path);o=BipolarOS.load(path);m=Multi(o);a=Assimilator(m,specificity=specificity);os.environ.pop('SYNPRE_OLLAMA_MODEL',None)
 def exam(group,l,text,pattern):
  gold=expected(truth,*pattern); assert gold or group=='retracted'
  rr=a.say(l,text);br=mb.say(l,text);cr=mc.say(l,text)
  # ideal semantic interpreter with no persistent new knowledge, not an actual LLM.
  stateless=expected(seed,*pattern)
  for label,r in [('release04_text_only',br),('release04_matched_memory',cr),('assimilated_disconnected',rr)]:
   # For negative queries require understood question + explicit unknown; no unparsed counted correct.
   correct=(observed(r)==gold and r.get('status')==('supported' if gold else 'unknown'))
   stats[group][label]+=int(correct)
  stats[group]['canonical_matched_memory']+=int(observed(mc.answer(l,*pattern))==gold);stats[group]['stateless_oracle']+=int(stateless==gold);stats[group]['total']+=1
  exams.append(dict(group=group,language=l,text=text,pattern=pattern,expected=sorted(gold),assimilated=rr,baseline=br,matched_memory=cr))
 for n,(l,t) in enumerate(facts):
  s,p,b=t;b= b+'new' if n%4==0 else b
  ql=LANGS[(LANGS.index(l)+1)%3];rl=LANGS[(LANGS.index(l)+2)%3]
  exam('cross_language_forward',ql,phrase(ql,p,'forward',s,b),(s,p,None));exam('cross_language_reverse',rl,phrase(rl,p,'reverse',s,b),(None,p,b))
  if n%4==0:exam('retracted',ql,phrase(ql,p,'polar',s,t[2]),(s,p,t[2]));exam('corrected',rl,phrase(rl,p,'polar',s,b),(s,p,b))
 for i in range(12):
  for l in LANGS:exam('three_hop',l,phrase(l,'is_a','polar',f'{cohort}kind{i}level0',f'{cohort}kind{i}level3'),(f'{cohort}kind{i}level0','is_a',f'{cohort}kind{i}level3'))
 # genuinely novel syntactic families: deliberately distinct from training frames, not a heldout recombination.
 novelty=[('en','Could you remind me where novel000 resides?'),('it','Mi ricordi la città di residenza di novel000?'),('es','¿Me recuerdas el domicilio de novel000?'),('en','Which town is home to novel000 nowadays?'),('it','In che città abita novel000?'),('es','¿En qué ciudad reside novel000 actualmente?')]
 novelty_results=[dict(lang=l,text=t,result=a.interpret(l,t)) for l,t in novelty]
 # Verify actual proof chains independently from the reference closure.
 for e in exams:
  if e['group']=='three_hop' and e['assimilated']['status']=='supported':
   for proof in e['assimilated']['evidence']:
    path=[tuple(r['triple']) for r in proof['proof']]; x,p,y=proof['triple'];assert len(path)==3 and path[0][0]==x and path[-1][2]==y and all(t in truth and t[1]==p for t in path) and all(x[2]==y[0] for x,y in zip(path,path[1:]))
 # Equal-pattern, different-predicate ambiguity must survive the specificity policy.
 for s,b in [('Avenel','Sorin'),('Brinel','Tarin')]:a.observe('en',f'{s} has a connection with {b}.','assert','knows',{'s':s,'o':b});a.observe('en',f'{s} has a connection with {b}.','assert','likes',{'s':s,'o':b})
 conflict=a.interpret('en','Doren has a connection with Melin.');assert conflict['status']=='ambiguous' and len(conflict['interpretations'])==2
 # Restore unaltered examination checkpoint after adversarial test.
 exam_ticks=o.core.ticks
 o=BipolarOS.load(out/'educated.json');m=Multi(o);a=Assimilator(m,specificity=specificity)
 assert all(r['result']['status']=='unparsed' for r in novelty_results)
 # Native earlier education invariants and approved frame persistence.
 assert all(json.loads(json.dumps(o.instructions[n].dump()))==v for n,v in base.items()); assert len(m.rows('frames'))==48
 summary=dict(cohort=cohort,specificity=specificity,conflict_preserved=True,protocol='synthetic multilingual teacher-annotated replay; no live LLM',teacher_examples=96,acquired_frames=48,new_assertions=156,corrections=30,exams=len(exams),groups={k:dict(v) for k,v in stats.items()},new_syntax_abstentions=len(novelty_results),preserved_educational_objects=len(base),final_facts=len(m.rows('facts')),native_ticks_including_exam_and_conflict_test=exam_ticks,seconds=round(time.perf_counter()-t0,3))
 (out/'results.json').write_text(json.dumps(dict(summary=summary,transcript=transcript,exams=exams,novelty=novelty_results),ensure_ascii=False,indent=2)); print(json.dumps(summary,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',default='assimilation_run');p.add_argument('--cohort',default='dev');p.add_argument('--no-specificity',action='store_true');args=p.parse_args();main(args.out,args.cohort,not args.no_specificity)
