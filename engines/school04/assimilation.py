"""Approved teacher annotations -> productive language frames in native SynPre tables.
Host tokenization, span abstraction and matching are explicit, not induced kernel ops.
No external model required to use an acquired frame. No automatic truth certification.
"""
from collections import defaultdict
import re
from multilingual import Multi, factcheck, canonical, langcheck
from multilingual_corpus import norm

ROLES=('s','o')
KINDS={'assert':('s','o'),'forward':('s',),'reverse':('o',),'polar':('s','o')}

class Assimilator:
    def __init__(self,m,specificity=True): self.m=m; self.specificity=specificity
    def observe(self,lang,text,kind,predicate,spans):
        """Explicitly approved annotation. spans maps each role to its exact surface text.
        Semantic field names are teacher supplied; frame and role order are extracted.
        Two distinct examples are required before productive use.
        """
        langcheck(lang)
        if kind not in KINDS or set(spans)!=set(KINDS[kind]):raise ValueError('Incorrect annotated roles')
        factcheck(['placeholder',predicate,'placeholder'])
        tokens=norm(text).split(); positions=[]
        for role,surface in spans.items():
            v=norm(surface).split()
            if not v:raise ValueError('Empty role')
            hits=[i for i in range(len(tokens)-len(v)+1) if tokens[i:i+len(v)]==v]
            if len(hits)!=1:raise ValueError('Ambiguous span: '+surface)
            positions.append((hits[0],hits[0]+len(v),role))
        positions.sort(); frame=[]; pos=0
        for i,j,r in positions:
            if i<pos:raise ValueError('Overlapping spans')
            frame.extend(tokens[pos:i]);frame.append('@'+r);pos=j
        frame.extend(tokens[pos:]);
        if not any(not x.startswith('@') for x in frame):raise ValueError('Require linguistic context')
        if any(a.startswith('@') and b.startswith('@') for a,b in zip(frame,frame[1:])):raise ValueError('Adjacent slots unsupported')
        signature=' '.join(frame);rows=self.m.rows('frame_examples'); row={'lang':lang,'frame':signature,'kind':kind,'predicate':predicate,'text':text,'spans':{r:norm(v) for r,v in spans.items()}}
        if row not in rows:rows.append(row)
        self.m.table('frame_examples',rows,lambda r:[r['lang'],r['frame']],lambda r:[r['kind'],r['predicate']]);self.consolidate();return row
    def consolidate(self):
        groups=defaultdict(list)
        for r in self.m.rows('frame_examples'):groups[(r['lang'],r['frame'],r['kind'],r['predicate'])].append(r)
        rules=[]
        for (l,f,k,p),examples in sorted(groups.items()):
            if all(len({r['spans'][role] for r in examples})>=2 for role in KINDS[k]):rules.append(dict(lang=l,frame=f,kind=k,predicate=p,support=len(examples)))
        self.m.table('frames',rules,lambda r:[r['lang'],r['frame']],lambda r:[r['kind'],r['predicate']]);return rules
    def interpret(self,lang,text):
        langcheck(lang); t=norm(text); matches=[]
        if re.search(r'[.;!?]\s+\S',text.strip()) or len(t.split())>60:return {'status':'unparsed','interpretations':[]}
        # Host pattern matching proposes signatures; native completion retrieves their semantics.
        for f in sorted({r['frame'] for r in self.m.rows('frames') if r['lang']==lang}):
            pattern=' '.join('(?P<'+w[1:]+'>.+?)' if w.startswith('@') else re.escape(w) for w in f.split())
            m=re.fullmatch(pattern,t)
            if not m:continue
            # Bound and conservatively reject internal clause punctuation/negation, not universal NL validation.
            if any(len(v.split())>8 or re.search(r'\b(not|never|non|nunca|no)\b',v) for v in m.groupdict().values()):continue
            for r in self.m.lookup('frames',[lang,f],None):
                is_question=text.strip().endswith('?') or text.strip().startswith('¿')
                if is_question==(r['kind']=='assert'):continue
                triple=[self.m.concept(lang,m['s']) if 's' in m.groupdict() else None,r['predicate'],self.m.concept(lang,m['o']) if 'o' in m.groupdict() else None]
                matches.append((r['kind'],tuple(triple),f))
        if self.specificity:
            # A more specific question may replace an entire captured role with
            # fixed words (e.g. 'chi'). It must keep the same predicate and other
            # role values. Equal-specificity/semantic conflicts remain visible.
            def dominates(x,y):
                k,t,f=x; kk,tt,ff=y
                if k not in ('forward','reverse') or kk!='polar' or t[1]!=tt[1]:return False
                omitted=0 if k=='reverse' else 2; retained=2 if k=='reverse' else 0
                if t[retained]!=tt[retained] or t[omitted] is not None:return False
                # Require literal specialization of precisely the omitted slot.
                role='s' if omitted==0 else 'o'; broad=ff.split(); narrow=f.split(); i=broad.index('@'+role)
                pre=broad[:i];post=broad[i+1:]
                if narrow[:len(pre)]!=pre or (post and narrow[-len(post):]!=post):return False
                fill=narrow[len(pre):len(narrow)-len(post) if post else len(narrow)]
                return bool(fill) and all(not w.startswith('@') for w in fill)
            matches=[x for x in matches if not any(dominates(y,x) for y in matches)]
        unique={(k,t) for k,t,f in matches}
        if len(unique)!=1:return {'status':'ambiguous' if unique else 'unparsed','interpretations':matches}
        k,t=next(iter(unique));return {'status':'interpreted','kind':k,'triple':list(t),'frames':[f for _,_,f in matches]}
    def say(self,lang,text):
        r=self.interpret(lang,text)
        if r['status']!='interpreted':return r
        a,p,b=r['triple']
        if r['kind']=='assert':return dict(r,status='recorded testimony',evidence=self.m.teach([a,p,b],source='acquired construction: '+text))
        return dict(r,**self.m.answer(lang,a,p,b))
    def correct(self,old,new,source):
        """Explicit correction; no universal functional relation assumption."""
        old,new=factcheck(old),factcheck(new)
        if old[:2]!=new[:2] or old==new:raise ValueError('Correction requires same subject/predicate and changed value')
        if not self.m.lookup('facts',old[:2],old[2:]):raise ValueError('Old testimony absent')
        self.m.retract(old);self.m.teach(new,source='approved correction: '+source)
        rows=self.m.rows('corrections');rows.append({'old':old,'new':new,'source':source});self.m.table('corrections',rows,lambda r:r['old'],lambda r:r['new'])

HELP='''\nAcquired multilingual frames (stop sensory stream first):
:ac-status
:ac-load PATH          load approved annotation records
:ac-observe LANG KIND PREDICATE "utterance" "subject span or -" "object span or -"
:ac-parse LANG "utterance"
:ac-say LANG "utterance"
:ac-correct SUBJECT PREDICATE OLD_OBJECT NEW_OBJECT
:ac-help
'''
def dispatch(o,line):
    import shlex,json
    from pathlib import Path
    cmd,*args=shlex.split(line);m=Multi(o);a=Assimilator(m)
    if cmd==':ac-help' and not args:return HELP
    if cmd==':ac-status' and not args:return {'examples':len(m.rows('frame_examples')),'frames':len(m.rows('frames')),'facts':len(m.rows('facts')),'corrections':len(m.rows('corrections'))}
    if cmd==':ac-load' and len(args)==1:
        rows=json.loads(Path(args[0]).read_text());
        if not isinstance(rows,list):raise ValueError('Expected list of approved annotations')
        # Validate/learn on a temporary copy, then commit only the two education objects.
        from synpre.os import BipolarOS
        from synpre.core import Instruction
        tmp=BipolarOS()
        for name in ('multi.frame_examples','multi.frames'):
            if name in o.instructions:tmp.install(Instruction.load(o.instructions[name].dump()))
        aa=Assimilator(Multi(tmp))
        for r in rows:aa.observe(r['language'],r['text'],r['kind'],r['predicate'],r['spans'])
        for name,i in tmp.instructions.items():o.install(i)
        return {'examples':len(m.rows('frame_examples')),'frames':len(m.rows('frames'))}
    if cmd==':ac-observe' and len(args)==6:
        l,k,p,text,s,b=args;return a.observe(l,text,k,p,{r:v for r,v in [('s',s),('o',b)] if v!='-'})
    if cmd==':ac-parse' and len(args)==2:return a.interpret(*args)
    if cmd==':ac-say' and len(args)==2:
        r=a.say(*args)
        if r['status']=='recorded testimony':r['reply']=m.display(args[0],r['triple'])
        return r
    if cmd==':ac-correct' and len(args)==4:
        s,p,old,new=args;a.correct([s,p,old],[s,p,new],'explicit console correction');return {'status':'corrected','old':[s,p,old],'new':[s,p,new]}
    raise ValueError('Invalid acquisition command; see :ac-help')
