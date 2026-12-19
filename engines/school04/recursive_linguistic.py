"""SynPre L3: supervised typed construction discovery and recursive readout.
No external language model. Persistent evidence/rules/facts are native instructions.
Host supplies tokenization, structural alignment, finite chart and truth-table CNF.
"""
from collections import defaultdict
from functools import lru_cache
from itertools import product
import json, shlex
from pathlib import Path
from synpre.core import Instruction
from linguistic import tokenize, realize
from student_search import Frontier, prove, models, clause

HELP='''Recursive language (stop any sensory presentation first):
:rec-load PATH
:rec-teach "utterance" 'JSON semantic tree'
:rec-status
:rec-parse "utterance" [sort]
:rec-generate 'JSON semantic tree'
:rec-say "utterance"
:rec-create "utterance" [sort]  (generate, verify and reify paraphrases)
:rec-equivalents "utterance"     (query compiled relation)
:rec-help
Tree: [sort,head,child1,...]; sorts np, s, q in supplied lessons.
:rec-say records unambiguous s testimony; q/ask invokes bounded propositional proof.
'''
ADAPTER='recursive-linguistic-v1'

def key(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),sort_keys=True)
def tree(t):
    if not isinstance(t,(list,tuple)) or len(t)<2 or not all(isinstance(x,str) and x and len(x)<=100 for x in t[:2]):raise ValueError('Tree needs [sort,head,children...]')
    if len(t)>5:raise ValueError('At most three child roles in this pilot')
    return (t[0],t[1],*(tree(x) for x in t[2:]))
def depth(t):return 0 if len(t)==2 else 1+max(map(depth,t[2:]))
def tk(text):return tuple(tokenize(text))
def rule(e,pat):
    t=e[1];return (t[0],t[1],tuple(c[0] for c in t[2:]),tuple(pat))
def align(e,known):
    """All nonoverlapping exact placements of previously grounded children.
    Integer pattern elements are child indices, strings are literal tokens.
    """
    words,t=e; ch=t[2:]
    if not ch:return {rule(e,words)}
    options=[]
    for c in ch:
        opts=set()
        for surface in known.get(c,[]):
            for i in range(len(words)-len(surface)+1):
                if words[i:i+len(surface)]==surface:opts.add((i,i+len(surface)))
        if not opts:return set()
        options.append(sorted(opts))
    out=set()
    for count,placements in enumerate(product(*options)):
        if count>=10000:raise ValueError('Alignment budget exhausted')
        ordered=sorted((a,b,j) for j,(a,b) in enumerate(placements));cursor=0;p=[]
        for a,b,j in ordered:
            if a<cursor:break
            p.extend(words[cursor:a]);p.append(j);cursor=b
        else:
            p.extend(words[cursor:]);
            if any(isinstance(x,str) for x in p):out.add(rule(e,p))
    return out

def as_rule(r):return (r[0],r[1],tuple(r[2]),tuple(r[3]))

class Limit(Exception):pass
class Recursive:
    def __init__(self,o):
        self.o=o
        for k,v in o.instructions.items():
            if k.startswith('rec.') and v.provenance.get('adapter')!=ADAPTER:raise ValueError('Reserved rec. namespace collision: '+k)
    def rows(self,name):
        i=self.o.instructions.get('rec.'+name);return [] if i is None else i.symbols
    def table(self,name,rows,left,right,kind):
        if not rows:return
        a=sorted({key(left(r)) for r in rows});b=sorted({key(right(r)) for r in rows});ai={x:i+1 for i,x in enumerate(a)};bi={x:i+1 for i,x in enumerate(b)}
        self.o.install(Instruction('rec.'+name,[[ai[key(left(r))]] for r in rows],[[bi[key(right(r))]] for r in rows],rows,provenance=dict(adapter=ADAPTER,kind=kind,left=a,right=b)))
    def lookup(self,name,left=None,right=None):
        I=self.o.instructions.get('rec.'+name)
        if I is None:return []
        kw={}
        for k,v,d in [('left',left,'minus'),('right',right,'plus')]:
            if v is not None:
                x=key(v)
                if x not in I.provenance[k]:return []
                kw[d]=[I.provenance[k].index(x)+1]
        return self.o.core.execute(I,hard=True,**kw)['support']
    def examples(self):return [(tuple(e[0]),tree(e[1])) for e in self.rows('examples')]
    def teach(self,lessons,policy='fifo',budget=10000):
        old=dict(self.o.instructions)
        try:
            es=self.examples()
            for text,t in lessons:
                t=tree(t)
                if depth(t)>12:raise ValueError('Teaching depth limit 12')
                e=(tk(text),t)
                if e not in es:es.append(e)
            self.table('examples',es,lambda e:e[0],lambda e:e[1],'teacher-grounded evidence')
            return self.discover(es,policy,budget)
        except Exception:self.o.instructions=old;raise
    def discover(self,es,policy='fifo',budget=10000):
        known=defaultdict(set)
        for w,t in es:known[t].add(w)
        candidates=defaultdict(set)
        for i,e in enumerate(es):
            for r in align(e,known):candidates[r].add(i)
        # A candidate is admitted only after variation of every child role and
        # a consistency test against all grounded examples, not just its seed.
        f=Frontier(self.o,policy,threshold=5,age=12)
        for r,ids in sorted(candidates.items(),key=lambda x:key(x[0])):
            f.add(r,len(ids)>=2 or not r[2])
        admitted=[]; rejected=[]
        def evidence_match(r,w):
            sorts=r[2];pat=r[3];values={}
            # Enumerate assignments among known child surfaces, not arbitrary strings.
            indexed=defaultdict(list)
            for t,ss in known.items():
                for s in ss:indexed[t[0]].append((s,t))
            def go(i,j):
                if i==len(pat):
                    if j==len(w):yield (r[0],r[1],*(values[k] for k in range(len(sorts))))
                    return
                p=pat[i]
                if isinstance(p,str):
                    if j<len(w) and w[j]==p:yield from go(i+1,j+1)
                else:
                    for s,t in indexed[sorts[p]]:
                        if w[j:j+len(s)]==s:
                            values[p]=t;yield from go(i+1,j+len(s))
            return go(0,0)
        while f.items and f.tick<budget:
            r=f.pop();ids=candidates[r]
            if r[2] and (len(ids)<2 or any(len({es[i][1][j+2] for i in ids})<2 for j in range(len(r[2])))):
                rejected.append((r,'insufficient contrasting child values'));continue
            # Distinct known meanings for one surface are explicit ambiguity evidence.
            conflict=False
            for w,t in es:
                if t[0]!=r[0]:continue
                if any(v!=t for v in evidence_match(r,w)):
                    conflict=True;break
            if conflict:rejected.append((r,'contradictory grounded example'));continue
            admitted.append((r,sorted(ids)))
        if f.items:raise Limit('Construction discovery budget exhausted; no education committed')
        # Stable, independently inspectable rows; provenance is a replayable alignment certificate.
        rows=[dict(rule=r,support=ids) for r,ids in sorted(admitted,key=lambda x:key(x[0]))]
        # Compiled equivalences depend on the grammar and are invalidated on revision.
        if [x['rule'] for x in rows]!=[as_rule(x['rule']) for x in self.rows('rules')]:
            for k in ('rec.creative.surface','rec.creative.equivalence'):
                self.o.instructions.pop(k,None)
        if rows:self.table('rules',rows,lambda e:e['rule'][0],lambda e:[e['rule'][0],e['rule'][1]],'induced typed constructions')
        else:self.o.instructions.pop('rec.rules',None)
        return dict(examples=len(es),rules=len(rows),rejected=len(rejected),search=f.metrics(),rejections=[dict(rule=r,reason=s) for r,s in rejected])
    def status(self):return dict(examples=len(self.rows('examples')),rules=len(self.rows('rules')),facts=len(self.rows('facts')),constructors=sorted({(r['rule'][0],r['rule'][1]) for r in self.rows('rules')}))
    def parse(self,text,sort='s',max_depth=12,cap=64,work_limit=150000):
        words=tk(text);return self.parse_tokens(words,sort,max_depth,cap,work_limit)
    def parse_tokens(self,words,sort,max_depth=12,cap=64,work_limit=150000):
        before=self.o.core.ticks;steps=0
        @lru_cache(None)
        def rules(s):return [as_rule(e['rule']) for e in self.lookup('rules',left=s)]
        def charge():
            nonlocal steps;steps+=1
            if steps>work_limit:raise Limit('Parse work budget exhausted')
        @lru_cache(None)
        def chart(s,a,b,d):
            charge();found=set()
            if a>=b:return ()
            for _,head,sorts,pat in rules(s):
                if not sorts:
                    if tuple(words[a:b])==pat:found.add((s,head))
                    continue
                if d<=0 or len(pat)>b-a:continue
                if isinstance(pat[0],str) and words[a]!=pat[0]:continue
                if isinstance(pat[-1],str) and words[b-1]!=pat[-1]:continue
                values={}
                def match(i,j):
                    charge()
                    if i==len(pat):
                        if j==b:yield (s,head,*(values[k] for k in range(len(sorts))))
                        return
                    p=pat[i]
                    if isinstance(p,str):
                        if j<b and words[j]==p:yield from match(i+1,j+1)
                    else:
                        end=b-(len(pat)-i-1)
                        ends=[b] if i+1==len(pat) else range(j+1,end+1)
                        for k in ends:
                            if i+1<len(pat) and isinstance(pat[i+1],str) and words[k]!=pat[i+1]:continue
                            for v in chart(sorts[p],j,k,d-1):
                                values[p]=v;yield from match(i+1,k)
                for v in match(0,a):
                    found.add(v)
                    if len(found)>cap:raise Limit('Parse ambiguity cap exceeded')
            return tuple(sorted(found,key=key))
        try:out=chart(sort,0,len(words),max_depth);status='unique' if len(out)==1 else 'ambiguous' if out else 'unknown'
        except Limit as e:return dict(status='budget',trees=[],reason=str(e),work=steps,native_ticks=self.o.core.ticks-before)
        return dict(status=status,trees=list(out),work=steps,native_ticks=self.o.core.ticks-before)
    def generate(self,t,limit=32,max_depth=12):
        t=tree(t);before=self.o.core.ticks
        if depth(t)>max_depth:return dict(status='depth limit',utterances=[],native_ticks=0)
        truncated=False
        @lru_cache(None)
        def emit(t):
            nonlocal truncated
            out=set();childs=[emit(c) for c in t[2:]]
            if any(not c for c in childs):return ()
            for row in self.lookup('rules',left=t[0],right=[t[0],t[1]]):
                r=as_rule(row['rule']);sorts,pat=r[2:]
                if sorts!=tuple(c[0] for c in t[2:]):continue
                for vals in product(*childs):
                    w=tuple(z for p in pat for z in ((p,) if isinstance(p,str) else vals[p]));out.add(w)
                    if len(out)>limit:truncated=True;return tuple(sorted(out)[:limit])
            return tuple(sorted(out))
        out=emit(t)
        return dict(status='bounded' if truncated else 'generated' if out else 'unknown',utterances=[realize(x) for x in out],native_ticks=self.o.core.ticks-before)
    def create(self,text,sort='s'):
        """Conjecture surfaces, check unique round-trip, compose a native equivalence.
        A certificate is relative to the learned grammar, not real-world truth.
        Existing verified rows accumulate until a grammar change invalidates them.
        """
        parsed=self.parse(text,sort)
        if parsed['status']!='unique':return dict(status=parsed['status'],created=0,parse=parsed)
        t=parsed['trees'][0];g=self.generate(t,limit=32);accepted=[];rejected=[]
        for w in g['utterances']:
            p=self.parse(w,sort)
            if p['status']=='unique' and p['trees']==[t]:accepted.append(dict(surface=list(tk(w)),meaning=t))
            else:rejected.append(dict(surface=w,status=p['status']))
        if not accepted:return dict(status='no verified realization',created=0,rejected=rejected)
        existing=self.rows('creative.surface');rows=list({key(r):r for r in existing+accepted}.values())
        if len({key(r['surface']) for r in rows})!=len(rows):raise ValueError('A compiled surface has more than one meaning; disambiguate before reification')
        if len(rows)>1000:raise ValueError('Compiled surface table cap (1000); no change committed')
        old=dict(self.o.instructions)
        try:
            self.table('creative.surface',rows,lambda e:e['surface'],lambda e:e['meaning'],'verified round-trip surface/meaning')
            A=self.o.instructions['rec.creative.surface'];B=self.o.core.reverse(A,'@rec.reverse');C=self.o.core.compose(A,B,'rec.creative.equivalence')
            C.provenance.update(adapter=ADAPTER,kind='surface equivalence through common semantic tree',surface_addresses=A.provenance['left'])
            self.o.install(C)
        except Exception:self.o.instructions=old;raise
        return dict(status='compiled',created=len(rows)-len(existing),verified=len(accepted),utterances=[realize(x['surface']) for x in accepted],rejected=rejected,generation_status=g['status'],total_surfaces=len(rows),equivalence_pairs=len(C.symbols),meaning=t)
    def equivalents(self,text):
        I=self.o.instructions.get('rec.creative.equivalence')
        k=key(tk(text))
        if I is None or k not in I.provenance['surface_addresses']:return dict(status='unknown',utterances=[])
        v=I.provenance['surface_addresses'].index(k)+1
        q=self.o.core.execute(I,minus=[v],hard=True)
        # Native relation supplies compatible witnesses (left/right evidence pair).
        return dict(status=q['status'],utterances=sorted({realize(x[1]['surface']) for x in q['support']}),support=len(q['support']))
    def fact(self,t):
        t=tree(t);rows=[tree(x) for x in self.rows('facts')]
        if t in rows:return False
        self.table('facts',rows+[t],lambda x:x,lambda x:x[1],'dialogue testimony (not independently established)');return True
    def reason(self,goal,policy='regulated'):
        """Transfer actual Student Release propositional prover, including native resolution.
        Treat other s trees as atomic; truth-table CNF supplied by host. <=3 atoms.
        """
        goal=tree(goal);prem=[tree(x) for x in self.rows('facts')];ops={'not':1,'and':2,'implies':2}
        atoms=set()
        def collect(x):
            if x[0]!='s':raise ValueError('Logical expression must have sort s')
            if x[1] in ops:
                if len(x)!=2+ops[x[1]]:raise ValueError('Invalid logical arity')
                for z in x[2:]:collect(z)
            else:atoms.add(x)
        for x in prem+[goal]:collect(x)
        if len(atoms)>3:return dict(status='Unknown',reason='Three-atom proof laboratory bound')
        ids={a:i+1 for i,a in enumerate(sorted(atoms,key=key))}
        def val(x,a):
            h=x[1]
            if h=='not':return not val(x[2],a)
            if h=='and':return val(x[2],a) and val(x[3],a)
            if h=='implies':return not val(x[2],a) or val(x[3],a)
            return a[ids[x]-1]
        def cnf(x):
            def local(t):
                if t[1] not in ops:return {ids[t]-1}
                return set().union(*(local(c) for c in t[2:]))
            js=sorted(local(x));out=[]
            for values in product((False,True),repeat=len(js)):
                a=[False]*len(ids)
                for j,b in zip(js,values):a[j]=b
                if not val(x,a):out.append(clause(j+1 if not b else -(j+1) for j,b in zip(js,values)))
            return out
        # Negated goal added as premises; prove empty clause (contradiction).
        premises=[c for x in prem for c in cnf(x)]
        if not models(premises,clause([])):return dict(status='Inconsistent testimony',reason='No truth assignment satisfies premises')
        cs=premises+cnf(('s','not',goal));result=prove(self.o,cs,clause([]),policy,budget=200)
        cm=models(cs,clause([]))
        assert result['status']!='Theorem' or not cm
        return dict(**result,atoms=[dict(id=i,tree=t) for t,i in ids.items()],countermodels=[list(a[:len(ids)]) for a in cm],premises=[sorted(c) for c in cs],goal=goal)
    def say(self,text):
        p=self.parse(text,'s');q=self.parse(text,'q')
        if 'budget' in (p['status'],q['status']):return dict(status='budget',reply='[Interpretation budget exhausted.]')
        ts=p['trees']+q['trees']
        if len(ts)!=1:return dict(status='ambiguous' if ts else 'unknown',reply='[Please clarify or teach this expression.]',trees=ts)
        t=ts[0]
        if t[0]=='s':return dict(status='recorded',learned=self.fact(t),tree=t,reply='[Recorded as testimony.]')
        if t[1]!='ask' or len(t)!=3:return dict(status='unknown question',reply='[No action learned for this question.]')
        if t[2] in [tree(x) for x in self.rows('facts')]:
            # Still examine consistency, rather than automatically endorse a premise.
            pass
        r=self.reason(t[2]);utterances=self.generate(t[2])['utterances'] if r['status']=='Theorem' else []
        return dict(status=r['status'],tree=t,reply=('Entailed: '+utterances[0]) if utterances else '[Not established: '+r['status']+']',inference=r)

def dispatch(o,line):
    cmd,*a=shlex.split(line);r=Recursive(o)
    if cmd==':rec-help' and not a:return HELP
    if cmd==':rec-status' and not a:return r.status()
    if cmd==':rec-load' and len(a)==1:
        d=json.loads(Path(a[0]).read_text());return r.teach(d['lessons'],policy=d.get('policy','fifo'))
    if cmd==':rec-teach' and len(a)==2:return r.teach([(a[0],json.loads(a[1]))])
    if cmd==':rec-parse' and len(a) in (1,2):return r.parse(a[0],a[1] if len(a)==2 else 's')
    if cmd==':rec-generate' and len(a)==1:return r.generate(json.loads(a[0]))
    if cmd==':rec-say' and len(a)==1:return dict(input=a[0],**r.say(a[0]))
    if cmd==':rec-create' and len(a) in (1,2):return r.create(a[0],a[1] if len(a)==2 else 's')
    if cmd==':rec-equivalents' and len(a)==1:return r.equivalents(a[0])
    raise ValueError('Invalid recursive language command; use :rec-help')
