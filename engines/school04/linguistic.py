"""SynPre linguistic education 0.1: teacher-aligned constructions, no language model.
Native coupling tables hold all persistent linguistic examples, lexicon, templates and facts.
Host tokenization, pairwise anti-unification, role binding and dialogue scheduling are explicit.
"""
import itertools, json, re, shlex
from pathlib import Path
from synpre.core import Instruction

PREFIX = 'ling.'
ACTS = {'assert', 'ask_object', 'ask_subject', 'answer', 'ack'}
HELP = '''Linguistic education (stop any sensory presentation first):
:ling-help
:ling-status
:ling-load PATH
:ling-ground "utterance" ACT RELATION SUBJECT OBJECT
:ling-express "utterance" ACT RELATION SUBJECT OBJECT
:ling-correct "utterance" ACT RELATION SUBJECT OBJECT (supersede prior grounding)
:ling-pair "utterance" "reply"
:ling-say "utterance"
:ling-understand "utterance"    (frozen comprehension)
:ling-generate ACT RELATION SUBJECT OBJECT
ACT: assert, ask_object, ask_subject, answer, ack. Use ? for the queried role.
Ground/express teach input/output examples; pair teaches an exact dialogue exchange.
'''

def tokenize(s):
    if not isinstance(s,str) or not s.strip() or len(s)>4000: raise ValueError('Expected nonempty text (at most 4000 characters)')
    t=re.findall(r"[^\W_]+(?:['’][^\W_]+)*|[^\w\s]",s.casefold(),re.UNICODE)
    if not t or len(t)>80: raise ValueError('Expected 1–80 tokens per utterance')
    return t

def realize(t):
    s=' '.join(t)
    s=re.sub(r'\s+([,.!?;:])',r'\1',s)
    return s[:1].upper()+s[1:]

def lexical(x):
    return bool(re.fullmatch(r"[^\W_]+(?:['’][^\W_]+)*",x,re.UNICODE))

def frame(xs):
    if len(xs)!=4: raise ValueError('Expected ACT RELATION SUBJECT OBJECT')
    a,r,s,o=[x.casefold() for x in xs]
    if a not in ACTS or r=='?' or (s=='?')!=(a=='ask_subject') or (o=='?')!=(a=='ask_object'):raise ValueError('Invalid act or missing role')
    for x in (r,s,o):
        if x!='?' and not lexical(x):raise ValueError('Roles must be single tokens; ? denotes the queried role')
    return [a,r,s,o]

def slot(i):return {'role':i}
def is_slot(x):return isinstance(x,dict)

def anti(a,b):
    """Two aligned examples -> a candidate construction, never a proof of grammar."""
    t,u=a['tokens'],b['tokens']; f,g=a['frame'],b['frame']
    if len(t)!=len(u) or f[0]!=g[0]:return None
    varied={i for i in range(1,4) if f[i]!=g[i] and '?' not in (f[i],g[i])}
    if not varied:return None
    out=[]; seen=set()
    for x,y in zip(t,u):
        if x==y:out.append(x);continue
        hits=[i for i in varied if x==f[i] and y==g[i]]
        if len(hits)!=1:return None
        i=hits[0];out.append(slot(i));seen.add(i)
    if seen!=varied or all(is_slot(x) for x in out):return None
    return {'tokens':out,'frame':[slot(i) if i in varied else x for i,x in enumerate(f)]}

def bind(p,t):
    if len(t)!=len(p['tokens']):return None
    values={}
    for x,y in zip(p['tokens'],t):
        if is_slot(x):
            if not lexical(y):return None
            i=x['role']
            if i in values and values[i]!=y:return None
            values[i]=y
        elif x!=y:return None
    return [values[x['role']] if is_slot(x) else x for x in p['frame']]

def emit(p,f):
    if any((not is_slot(x)) and x!=y for x,y in zip(p['frame'],f)):return None
    return [f[x['role']] if is_slot(x) else x for x in p['tokens']]

class Linguist:
    def __init__(self,o):
        self.o=o
        for k,v in o.instructions.items():
            if k.startswith(PREFIX) and v.provenance.get('adapter')!='linguistic-v1':raise ValueError('Existing nonlinguistic object in reserved ling. namespace: '+k)
        lex=o.instructions.get('ling.lexicon')
        self.words=[] if lex is None else list(lex.symbols)
        self.ids={s:i+1 for i,s in enumerate(self.words)}
    def code(self,s,add=False):
        if s in self.ids:return self.ids[s]
        if not add:return -1 # safe: only known constant positions are queried
        self.words.append(s);self.ids[s]=len(self.words);return len(self.words)
    def codes(self,x,add=False):return [self.code(s,add) for s in x]
    def install(self,n,m,p,s,**prov):
        self.o.install(Instruction(n,m,p,s,provenance=dict(adapter='linguistic-v1',**prov)))
    def lex(self):
        if self.words:
            vals=[[i+1] for i in range(len(self.words))]
            self.install('ling.lexicon',vals,vals,self.words,kind='token addresses')
    def append(self,name,m,p,s,kind):
        old=self.o.instructions.get(name)
        if old is not None and s in old.symbols:return False
        self.install(name,([] if old is None else old.minus.tolist())+[m],([] if old is None else old.plus.tolist())+[p],([] if old is None else old.symbols)+[s],kind=kind)
        return True
    def examples(self,kind):
        return [s for n,I in self.o.instructions.items() if n.startswith('ling.example.'+kind+'.') for s in I.symbols]
    def teach(self,kind,text,f):
        if kind not in ('parse','emit'):raise ValueError('Unknown teaching direction')
        t=tokenize(text); f=frame(f); e={'tokens':t,'frame':f}
        m=self.codes(t,True);p=self.codes(f,True)
        fresh=self.append('ling.example.%s.%d'%(kind,len(t)),m,p,e,kind='teacher-aligned '+kind)
        self.lex()
        if fresh:self.rebuild(kind)
        return {'learned':fresh,'examples':len(self.examples(kind)),'constructions':self.status()['constructions'][kind]}
    def rebuild(self,kind):
        examples=self.examples(kind); groups={}; bylen={}
        for e in examples:bylen.setdefault(len(e['tokens']),[]).append(e)
        for n,es in bylen.items():
            candidates={}
            for a,b in itertools.combinations(es,2):
                p=anti(a,b)
                if p is not None:candidates[json.dumps(p,sort_keys=True)]=p
            for p in candidates.values():
                # Any contrary annotated comprehension example blocks this generalization.
                if kind=='parse' and any((v:=bind(p,e['tokens'])) is not None and v!=e['frame'] for e in es):continue
                sm=tuple(i for i,x in enumerate(p['tokens']) if not is_slot(x));fm=tuple(i for i,x in enumerate(p['frame']) if not is_slot(x))
                groups.setdefault((n,sm,fm),[]).append(p)
        prefix='ling.pattern.'+kind+'.'
        for key in list(self.o.instructions):
            if key.startswith(prefix):del self.o.instructions[key]
        for j,((n,sm,fm),patterns) in enumerate(sorted(groups.items())):
            self.install(prefix+str(j),[self.codes([p['tokens'][i] for i in sm],True) for p in patterns],[self.codes([p['frame'][i] for i in fm],True) for p in patterns],patterns,kind='induced construction',length=n,surface_mask=list(sm),frame_mask=list(fm))
        self.lex()
    def supports(self,I,**kw):
        return self.o.core.execute(I,hard=True,**kw)['support']
    @staticmethod
    def unique(xs):return list({json.dumps(x,ensure_ascii=False,sort_keys=True):x for x in xs}.values())
    def understand(self,text):
        t=tokenize(text); exact=self.o.instructions.get('ling.example.parse.'+str(len(t))); found=[]
        if exact is not None:found=[e['frame'] for e in self.supports(exact,minus=self.codes(t))]
        if found:return {'source':'example','frames':self.unique(found)}
        predicates={e['frame'][1] for e in self.examples('parse')}
        for n,I in self.o.instructions.items():
            if not n.startswith('ling.pattern.parse.') or I.provenance['length']!=len(t):continue
            for p in self.supports(I,minus=self.codes([t[i] for i in I.provenance['surface_mask']])):
                f=bind(p,t)
                if f is not None and f[1] in predicates:found.append(f)
        return {'source':'construction' if found else 'unknown','frames':self.unique(found)}
    def generate(self,f):
        f=frame(f);found=[]
        for n,I in self.o.instructions.items():
            if n.startswith('ling.example.emit.'):
                found.extend(e['tokens'] for e in self.supports(I,plus=self.codes(f)))
        if found:return {'source':'example','utterances':[realize(x) for x in self.unique(found)]}
        for n,I in self.o.instructions.items():
            if n.startswith('ling.pattern.emit.'):
                for p in self.supports(I,plus=self.codes([f[i] for i in I.provenance['frame_mask']])):
                    t=emit(p,f)
                    if t is not None:found.append(t)
        return {'source':'construction' if found else 'unknown','utterances':[realize(x) for x in self.unique(found)]}
    def correct(self,text,f):
        t=tokenize(text); f=frame(f); key='ling.example.parse.'+str(len(t)); I=self.o.instructions.get(key)
        if I is not None:
            old=[e for e in I.symbols if e['tokens']==t and e['frame']!=f]
            if old:
                # Store superseded evidence separately; rebuild the derived constructions.
                for e in old:
                    self.append('ling.revisions',[self.code('utterance:'+realize(t),True)],[self.code('frame:'+json.dumps(e['frame']),True)],{'superseded':e,'replacement':f},'teacher corrections')
                keep=[i for i,e in enumerate(I.symbols) if e not in old]
                if keep:self.install(key,I.minus[keep],I.plus[keep],[I.symbols[i] for i in keep],kind='teacher-aligned parse')
                else:del self.o.instructions[key]
        r=self.teach('parse',text,f);self.rebuild('parse');return r
    def pair(self,text,reply):
        t=tokenize(text);tokenize(reply);reply=reply.strip(); e={'tokens':t,'reply':reply}
        new=self.append('ling.exchange.'+str(len(t)),self.codes(t,True),[self.code('reply:'+reply,True)],e,'exact dialogue example');self.lex();return {'learned':new}
    def remember(self,f):
        _,r,s,o=f
        new=self.append('ling.facts',self.codes([r,s],True),self.codes([o],True),{'relation':r,'subject':s,'object':o},'asserted facts (teacher testimony)');self.lex();return new
    def say(self,text):
        t=tokenize(text); before=self.o.core.ticks; u=self.understand(text); fs=u['frames']; result={'input':text,'understanding':u,'learned_fact':False}
        if len(fs)>1:result.update(reply='[Ambiguous: please clarify the intended meaning.]',status='ambiguous')
        elif not fs:
            I=self.o.instructions.get('ling.exchange.'+str(len(t))); replies=[] if I is None else self.unique([e['reply'] for e in self.supports(I,minus=self.codes(t))])
            if len(replies)==1:result.update(reply=replies[0],status='exact exchange')
            elif len(replies)>1:result.update(reply='[Multiple taught replies; please clarify.]',alternatives=replies,status='ambiguous exchange')
            else:result.update(reply='[I do not yet understand. Teach me a meaning or a reply.]',status='unknown language')
        else:
            f=fs[0];a,r,s,o=f
            if a=='assert':
                result['learned_fact']=self.remember(f); outputs=self.generate(['ack',r,s,o]); result.update(reply=outputs['utterances'][0] if outputs['utterances'] else '[Recorded assertion: %s(%s, %s).]'%(r,s,o),status='recorded assertion',generation=outputs)
            elif a in ('ask_subject','ask_object'):
                I=self.o.instructions.get('ling.facts'); hits=[]
                if I is not None:hits=self.supports(I,minus=self.codes([r,s]) if a=='ask_object' else [self.code(r),None],plus=None if a=='ask_object' else self.codes([o]))
                answers=[]; generations=[]
                for h in hits:
                    ff=['answer',h['relation'],h['subject'],h['object']];g=self.generate(ff);generations.append(g);answers.append(g['utterances'][0] if g['utterances'] else '[%s(%s, %s)]'%(ff[1],ff[2],ff[3]))
                result.update(reply=' '.join(answers) if answers else '[I have no recorded answer.]',status='answered from testimony' if answers else 'unknown fact',facts=hits,generation=generations)
            else:result.update(reply='[Understood: '+str(f)+']',status='recognized act')
        result['native_ticks']=self.o.core.ticks-before
        # Observational trace only; generated responses never become trusted teaching examples.
        history=self.o.instructions.get('ling.episodes'); e=dict(index=1 if history is None else len(history.symbols)+1,**result)
        self.append('ling.episodes',[self.code('utterance:'+text,True)],[self.code('reply:'+result['reply'],True)],e,'interaction history; not a teacher')
        self.lex();return result
    def status(self):
        return dict(vocabulary=len(self.words),grounded_examples=len(self.examples('parse')),expression_examples=len(self.examples('emit')),constructions={k:sum(len(I.symbols) for n,I in self.o.instructions.items() if n.startswith('ling.pattern.'+k+'.')) for k in ('parse','emit')},facts=len(self.o.instructions['ling.facts'].symbols) if 'ling.facts' in self.o.instructions else 0,episodes=len(self.o.instructions['ling.episodes'].symbols) if 'ling.episodes' in self.o.instructions else 0,exchanges=sum(len(I.symbols) for n,I in self.o.instructions.items() if n.startswith('ling.exchange.')))
    def load(self,path):
        data=json.loads(Path(path).read_text());results=[]
        for row in data['lessons']:
            op=row[0]
            if op in ('ground','express') and len(row)==6:results.append(self.teach('parse' if op=='ground' else 'emit',row[1],row[2:]))
            elif op=='pair' and len(row)==3:results.append(self.pair(*row[1:]))
            else:raise ValueError('Invalid linguistic lesson')
        return {'loaded':len(results),**self.status()}

def dispatch(o,line):
    cmd,*a=shlex.split(line); L=Linguist(o)
    if cmd==':ling-status' and not a:return L.status()
    if cmd==':ling-help' and not a:return HELP
    if cmd==':ling-understand' and len(a)==1:return L.understand(a[0])
    if cmd==':ling-generate' and len(a)==4:return L.generate(a)
    # All mutations are replacement of objects, not in-place edits; rollback on failure.
    old=dict(o.instructions)
    try:
        if cmd==':ling-say' and len(a)==1:return L.say(a[0])
        if cmd==':ling-ground' and len(a)==5:return L.teach('parse',a[0],a[1:])
        if cmd==':ling-correct' and len(a)==5:return L.correct(a[0],a[1:])
        if cmd==':ling-express' and len(a)==5:return L.teach('emit',a[0],a[1:])
        if cmd==':ling-pair' and len(a)==2:return L.pair(*a)
        if cmd==':ling-load' and len(a)==1:return L.load(a[0])
        raise ValueError('Invalid linguistic command; use :ling-help')
    except Exception:
        o.instructions=old;raise
