"""Multilingual education: native persistent relations, indexed corpus and explicit external assistance.
Teacher-provided lexical mapping and construction templates. The optional model is a tool, not SynPre.
"""
import json, os, re, shlex, urllib.request, ast, operator, fractions
from pathlib import Path
from collections import deque
from synpre.core import Instruction
from multilingual_corpus import norm, connect, query, vocabulary, LANGS, DEFAULT
ROOT=Path(__file__).resolve().parent
ADAPTER='multilingual-v1'
HELP='''Multilingual lab (stop sensory execution before computation):
:ml-load                    load teacher trilingual lexicon and starter world
:ml-status                  acquired memory and corpus status
:ml-say LANG "utterance"    en / it / es; assertions, questions, translation, arithmetic
:ml-chat LANG "utterance"   same, with optional model fallback for unsupported grammar
:ml-teach SUBJECT PREDICATE OBJECT  explicit canonical testimony
:ml-alias LANG CONCEPT "form"   approve a new lexical realization
:ml-pair FROM TO "source" "target"  approve a translation pair
:ml-retract SUBJECT PREDICATE OBJECT  retract exactly one triple
:ml-query LANG SUBJECT PREDICATE OBJECT  ? denotes an unknown field
:ml-lex LANG WORD           native concept lookup and corpus examples
:ml-translate FROM TO "text" corpus evidence (exact / similar, never disguised)
:ml-omw LANG WORD           optional NLTK Open Multilingual WordNet senses
:ml-assist LANG "text"      optional local Ollama; inspect proposed facts
:ml-accept INDEX            approve one fact proposed in the last assistance
:ml-learn LANG "input" "reply" explicitly retain a dialogue example
:ml-help                    this reference
'''
# Normalized templates and question patterns, shared canonical predicate roles.
# Generic entities remain opaque; the teacher can add aliases via explicit vocabulary education.
P={
 'en':{'lives_in':['lives in','live in'],'likes':['likes','like','is fond of'],'speaks':['speaks','speak'],'works_at':['works at','work at'],'studies':['studies','study'],'owns':['owns','own'],'has_color':['is colored','is coloured'],'located_in':['is located in','is in'],'is_a':['is a','is an'],'part_of':['is part of'],'knows':['knows','know']},
 'it':{'lives_in':['vive a','vive in','vivo a','vivo in'],'likes':['ama','amo','adora'],'speaks':['parla','parlo'],'works_at':['lavora presso','lavoro presso'],'studies':['studia','studio'],'owns':['possiede','possiedo'],'has_color':['è di colore'],'located_in':['si trova in','si trova a'],'is_a':['è un','è una','è uno'],'part_of':['fa parte di'],'knows':['conosce','conosco']},
 'es':{'lives_in':['vive en','vivo en'],'likes':['ama','amo','adora'],'speaks':['habla','hablo'],'works_at':['trabaja en','trabajo en'],'studies':['estudia','estudio'],'owns':['posee','poseo'],'has_color':['es de color'],'located_in':['está en','se encuentra en'],'is_a':['es un','es una'],'part_of':['forma parte de'],'knows':['conoce','conozco']}}
# Avoid broad claims about natural-language coverage; these are finite controlled templates.
Q={
'en':[(r'where does (.+) live','lives_in'),(r'what does (.+) like','likes'),(r'what languages? does (.+) speak','speaks'),(r'where does (.+) work','works_at'),(r'what does (.+) study','studies'),(r'what does (.+) own','owns'),(r'where is (.+) located','located_in'),(r'what is (.+)','is_a'),(r'where do i live','lives_in','user'),(r'what do i like','likes','user'),(r'what do i study','studies','user')],
'it':[(r'dove vive (.+)','lives_in'),(r'cosa ama (.+)','likes'),(r'che lingu[ae] parla (.+)','speaks'),(r'dove lavora (.+)','works_at'),(r'cosa studia (.+)','studies'),(r'cosa possiede (.+)','owns'),(r'dove si trova (.+)','located_in'),(r"che cos[’\']?è (.+)",'is_a'),(r'dove vivo','lives_in','user'),(r'cosa amo','likes','user'),(r'cosa studio','studies','user')],
'es':[(r'dónde vive (.+)','lives_in'),(r'qué ama (.+)','likes'),(r'qué idioma habla (.+)','speaks'),(r'dónde trabaja (.+)','works_at'),(r'qué estudia (.+)','studies'),(r'qué posee (.+)','owns'),(r'dónde está (.+)','located_in'),(r'qué es (.+)','is_a'),(r'dónde vivo','lives_in','user'),(r'qué amo','likes','user'),(r'qué estudio','studies','user')]}
REV={'en':r'who (.+)','it':r'chi (.+)','es':r'quién (.+)'}
ART={'en':('the ','a ','an '),'it':('il ','lo ','la ','i ','gli ','le ','un ','una ','uno ',"l'"),'es':('el ','la ','los ','las ','un ','una ')}
PRON={'en':{'i':'user','me':'user','you':'synpre'},'it':{'io':'user','me':'user','tu':'synpre'},'es':{'yo':'user','mí':'user','tú':'synpre'}}
MESSAGES={'en':{'none':'I have no recorded answer.','added':'Recorded as testimony: ','greet':'Hello! What would you like to explore?','unknown':'I cannot interpret this with my current offline grammar. Use Teach, Translate, or the optional language assistant.','yes':'Supported by my recorded knowledge: ','no':'Not established by my recorded knowledge; this does not mean false.'},'it':{'none':'Non ho una risposta registrata.','added':'Registrato come testimonianza: ','greet':'Ciao! Che cosa vuoi esplorare?','unknown':'Non riesco a interpretare la frase con la grammatica locale. Usa Educazione, Traduzione o l’assistente opzionale.','yes':'Confermato dalle conoscenze registrate: ','no':'Non dimostrato dalle mie conoscenze; non significa falso.'},'es':{'none':'No tengo una respuesta registrada.','added':'Registrado como testimonio: ','greet':'¡Hola! ¿Qué quieres explorar?','unknown':'No puedo interpretar la frase con la gramática local. Usa Enseñanza, Traducción o el asistente opcional.','yes':'Respaldado por mi conocimiento registrado: ','no':'No demostrado por mi conocimiento; no significa falso.'}}
GREET={'en':{'hello','hi','good morning'},'it':{'ciao','buongiorno','salve'},'es':{'hola','buenos días','buenas tardes'}}
CLASS_NOUNS=set('dog cat horse whale dolphin elephant wolf fox lion mammal bird reptile eagle penguin snake tree rose flower plant apple pear orange banana lemon fruit bread cheese triangle square rectangle polygon shape integer number teacher student researcher engineer doctor'.split())|{'prime number'}
FEMININE={'it':set('rose flower plant apple pear orange banana fruit shape whale fox eagle snake person city country'.split())-{'flower','fruit','snake','country'},'es':set('rose flower plant apple pear orange banana fruit shape whale fox eagle snake person city'.split())-{'plant','banana','eagle'}}
TRANSITIVE={'is_a','part_of','located_in'} # only these teacher-selected coarse relation interpretations

def canonical(x):
    if not isinstance(x,str):raise ValueError('Expected text')
    x=norm(x)
    if not x or len(x)>200:raise ValueError('Empty or oversized symbolic field')
    return x

def langcheck(l):
    if l not in LANGS:raise ValueError('Language must be en, it, es')
    return l

def factcheck(t):
    if not isinstance(t,(list,tuple)) or len(t)!=3:raise ValueError('A fact needs [subject,predicate,object]')
    a,p,b=t
    if not isinstance(p,str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,60}',p):raise ValueError('Predicate must be a canonical identifier')
    return [canonical(a),p,canonical(b)]

class Multi:
    def __init__(self,o,db=DEFAULT):
        self.o=o;self.db=db
        for k,v in o.instructions.items():
            if k.startswith('multi.') and v.provenance.get('adapter')!=ADAPTER:raise ValueError('Reserved namespace collision: '+k)
    def rows(self,name):
        i=self.o.instructions.get('multi.'+name);return [] if i is None else list(i.symbols)
    def table(self,name,rows,L,R):
        n='multi.'+name
        if not rows:self.o.instructions.pop(n,None);return
        left=sorted({tuple(L(r)) for r in rows});right=sorted({tuple(R(r)) for r in rows});li=[sorted({x[j] for x in left}) for j in range(len(left[0]))];ri=[sorted({x[j] for x in right}) for j in range(len(right[0]))]
        lmap=[{x:i+1 for i,x in enumerate(a)} for a in li];rmap=[{x:i+1 for i,x in enumerate(a)} for a in ri]
        self.o.install(Instruction(n,[[lmap[j][x] for j,x in enumerate(L(r))] for r in rows],[[rmap[j][x] for j,x in enumerate(R(r))] for r in rows],rows,provenance={'adapter':ADAPTER,'left':li,'right':ri}))
    def lookup(self,name,left,right):
        I=self.o.instructions.get('multi.'+name)
        if I is None:return []
        q={}
        for side,values,boundary in [('left',left,'minus'),('right',right,'plus')]:
            if values is None:continue
            v=[]
            for i,x in enumerate(values):
                if x is None:v.append(None)
                elif x not in I.provenance[side][i]:return []
                else:v.append(I.provenance[side][i].index(x)+1)
            q[boundary]=v
        return self.o.core.execute(I,hard=True,**q)['support']
    def install_lex(self,rows):self.table('lexicon',rows,lambda r:[r['lang'],r['form']],lambda r:[r['concept']])
    def install_facts(self,rows):self.table('facts',rows,lambda r:r['triple'][:2],lambda r:r['triple'][2:])
    def load(self):
        rows=self.rows('lexicon');seen={(r['lang'],r['form'],r['concept']) for r in rows}
        for line in (ROOT/'curricula/multi/lexicon.tsv').read_text().splitlines():
            if not line or line.startswith('#'):continue
            c,*forms=line.split('\t')
            for lang,s in zip(LANGS,forms):
                r={'concept':c,'lang':lang,'form':norm(s),'surface':s,'source':'teacher starter lexicon'}
                if (lang,r['form'],c) not in seen:rows.append(r);seen.add((lang,r['form'],c))
        self.install_lex(rows)
        # Batch installation; do not overwrite user testimony or explicitly retracted facts on subsequent calls.
        if not self.rows('loaded'):
            seed=json.loads((ROOT/'curricula/multi/world.json').read_text()); fs=self.rows('facts'); keys={tuple(r['triple']) for r in fs}
            fs.extend({'triple':t,'source':seed['source']} for t in seed['facts'] if tuple(t) not in keys);self.install_facts(fs)
            self.table('loaded',[{'version':'starter-1'}],lambda r:['starter'],lambda r:[r['version']])
        return self.status()
    def concept(self,lang,s):
        x=canonical(s)
        if x in PRON[lang]:return PRON[lang][x]
        # exact lexicon before stripping optional articles
        for y in [x]+[x[len(a):] for a in ART[lang] if x.startswith(a)]:
            matches=self.lookup('lexicon',[lang,y],None);c=sorted({r['concept'] for r in matches})
            if len(c)>1:raise ValueError('Ambiguous lexical concept: '+s)
            if c:return c[0]
        for a in ART[lang]:
            if x.startswith(a):return x[len(a):]
        return x
    def surface(self,lang,c):
        if c=='user':return {'en':'you','it':'tu','es':'tú'}[lang]
        if c=='synpre':return 'SynPre'
        r=self.lookup('lexicon',[lang,None],[c]);return r[0]['surface'] if r else c
    def teach(self,t,source='explicit user testimony'):
        t=factcheck(t);rows=self.rows('facts');ex=[r for r in rows if r['triple']==t]
        if not ex:rows.append(dict(triple=t,source=source));self.install_facts(rows)
        return dict(triple=t,added=not ex,source=ex[0]['source'] if ex else source)
    def retract(self,t):
        t=factcheck(t);rows=self.rows('facts');new=[r for r in rows if r['triple']!=t];self.install_facts(new);return {'removed':len(rows)-len(new),'triple':t}
    def evidence(self,a,p,b,cap=300):
        # Native relational retrieval; transitive traversal uses native completions on each hop.
        direct=self.lookup('facts',[a,p],[b]);out=[dict(triple=r['triple'],proof=[r]) for r in direct]
        if p not in TRANSITIVE or (a is None and b is None):return out[:cap]
        reverse=a is None;start=b if reverse else a;q=deque([(start,[])]);seen={start};found={tuple(r['triple']) for r in out}
        while q and len(seen)<=cap:
            cur,path=q.popleft();edges=self.lookup('facts',[None,p],[cur]) if reverse else self.lookup('facts',[cur,p],[None])
            for r in edges:
                x,_,y=r['triple'];nxt=x if reverse else y
                if nxt in seen:continue
                seen.add(nxt);pr=[r]+path if reverse else path+[r];q.append((nxt,pr));t=[nxt,p,b] if reverse else [a,p,nxt]
                if (a is None or t[0]==a) and (b is None or t[2]==b) and tuple(t) not in found:
                    out.append(dict(triple=t,proof=pr));found.add(tuple(t))
        return out[:cap]
    def display(self,lang,t):
        a,p,b=t;s=self.surface(lang,a);v=self.surface(lang,b);verb=P[lang].get(p,[p])[0]
        # render canonical triples transparently, with a special second-person perspective for user.
        if a=='user':
            verb={'en':{'lives_in':'live in','likes':'like','speaks':'speak','works_at':'work at','studies':'study','owns':'own','knows':'know','is_a':'are a','located_in':'are in'},'it':{'lives_in':'vivi a','likes':'ami','speaks':'parli','works_at':'lavori presso','studies':'studi','owns':'possiedi','knows':'conosci','is_a':'sei un','located_in':'ti trovi in'},'es':{'lives_in':'vives en','likes':'amas','speaks':'hablas','works_at':'trabajas en','studies':'estudias','owns':'posees','knows':'conoces','is_a':'eres un','located_in':'estás en'}}[lang].get(p,verb)
        # Class names have articles in full statements; inflection here is intentionally small.
        if p=='is_a':
            if lang=='en':
                if a!='user' and a in CLASS_NOUNS:s='A '+s if not s[:1].lower() in 'aeiou' else 'An '+s
                verb=('are' if a=='user' else 'is')+(' an' if v[:1].lower() in 'aeiou' else ' a')
            else:
                feminine=b in FEMININE[lang]
                verb=('sei' if a=='user' and lang=='it' else 'eres' if a=='user' else 'è' if lang=='it' else 'es')+(' una' if feminine else ' un')
                if a!='user' and a in CLASS_NOUNS:s=('Una ' if a in FEMININE[lang] else 'Un ')+s
        return s[:1].upper()+s[1:]+' '+verb+' '+v+'.' 
    def answer(self,lang,a,p,b):
        rows=self.evidence(a,p,b);m=MESSAGES[lang];binary=a is not None and b is not None
        if not rows:return {'reply':m['no' if binary else 'none'],'status':'unknown','evidence':[]}
        return dict(reply=(m['yes'] if binary else '')+' '.join(self.display(lang,r['triple']) for r in rows[:8]),status='supported',evidence=rows)
    def alias(self,lang,c,form):
        c=canonical(c);w=canonical(form);rows=self.rows('lexicon');r=dict(concept=c,lang=lang,form=w,surface=form,source='explicit user lexical education')
        if not any((x['concept'],x['lang'],x['form'])==(c,lang,w) for x in rows):rows.append(r);self.install_lex(rows)
        return r
    def pair(self,src,dst,text,target):
        if src==dst or not norm(text) or not norm(target) or max(len(text),len(target))>4000:raise ValueError('Invalid translation pair')
        rows=self.rows('translations');new=[dict(src=src,dst=dst,source_text=text,target_text=target,source='explicit user translation education'),dict(src=dst,dst=src,source_text=target,target_text=text,source='explicit user translation education')]
        for r in new:
            if r not in rows:rows.append(r)
        self.table('translations',rows,lambda r:[r['src'],r['dst'],norm(r['source_text'])],lambda r:[norm(r['target_text'])]);return new
    def status(self):
        try:
            with connect(self.db) as db:corpus=json.loads(db.execute("SELECT v FROM meta WHERE k='stats'").fetchone()[0])
        except ValueError:corpus='not indexed'
        return dict(concepts=len({r['concept'] for r in self.rows('lexicon')}),lexical_forms=len(self.rows('lexicon')),facts=len(self.rows('facts')),learned_replies=len(self.rows('dialogue')),learned_translation_pairs=len(self.rows('translations')),corpus=corpus,assistant_configured=bool(os.getenv('SYNPRE_OLLAMA_MODEL')),native_ticks=self.o.core.ticks)
    def learn(self,lang,text,reply):
        if not text.strip() or not reply.strip() or max(len(text),len(reply))>4000:raise ValueError('Empty or oversized exchange')
        rows=self.rows('dialogue');r=dict(lang=lang,input=norm(text),reply=reply,source='explicitly approved dialogue');rows=[x for x in rows if (x['lang'],x['input'])!=(lang,r['input'])];rows.append(r);self.table('dialogue',rows,lambda r:[r['lang'],r['input']],lambda r:[r['reply']]);return r
    def lex(self,lang,word):
        rows=self.lookup('lexicon',[lang,norm(word)],None);concepts={r['concept'] for r in rows};out={'concepts':[{'concept':c,'forms':self.lookup('lexicon',None,[c])} for c in sorted(concepts)]}
        try:
            with connect(self.db) as db:
                out['corpus']=vocabulary(db,lang,word,3)
                if db.execute("SELECT 1 FROM sqlite_master WHERE name='word_links'").fetchone():
                    out['bilingual_candidates']=[dict(language=l,word=w,score=round(s,4),cooccurrence=n) for l,w,s,n in db.execute('SELECT dst,candidate,score,cooccur FROM word_links WHERE src=? AND word=? ORDER BY score DESC LIMIT 20',(lang,norm(word)))]
        except ValueError:out['corpus']='not indexed'
        return out
    def translate(self,src,dst,text):
        if src==dst:raise ValueError('Choose distinct languages')
        # First use the shared semantic vocabulary, then an exact attested pair, then examples.
        learned=self.lookup('translations',[src,dst,norm(text)],None)
        if learned:return [dict(source=text,translation=r['target_text'],match='approved native translation pair',attribution=r['source']) for r in learned]
        matches=self.lookup('lexicon',[src,norm(text)],None);found=[]
        for r in matches:
            for x in self.lookup('lexicon',[dst,None],[r['concept']]):found.append(dict(source=text,translation=x['surface'],match='native concept correspondence',attribution=x['source']))
        if found:return found
        with connect(self.db) as db:return query(db,src,dst,text)
    def say(self,lang,text):
        langcheck(lang);x=norm(text);out={'input':text,'language':lang};m=MESSAGES[lang]
        def ret(**kw):return dict(out,**kw)
        if len(text)>4000:raise ValueError('Utterance too long')
        # Explicit natural command prefixes; arithmetic uses safe rational parser, no eval.
        calc=re.match(r'^(?:calculate|calcola|calcula)\s+(.+)$',text.strip(),re.I)
        if calc:return ret(reply=str(calculate(calc[1])),status='tool',tool='exact rational arithmetic')
        tr=re.match(r'^(?:translate|traduci|traduce)\s+(en|it|es)\s*:\s*(.+)$',text.strip(),re.I)
        if tr:
            rows=self.translate(lang,tr[1].lower(),tr[2]);return ret(reply=' / '.join(r['translation'] for r in rows[:3] if r['match']!='similar example, not translation') or m['none'],status='translation evidence',evidence=rows)
        if x in GREET[lang]:return ret(reply=m['greet'],status='contact')
        learned=self.lookup('dialogue',[lang,x],None)
        if learned:return ret(reply=learned[0]['reply'],status='learned reply',evidence=learned)
        for q in Q[lang]:
            ma=re.fullmatch(q[0],x)
            if ma:return dict(out,**self.answer(lang,q[2] if len(q)==3 else self.concept(lang,ma[1]),q[1],None))
        rev=re.fullmatch(REV[lang],x)
        if rev:
            for p,forms in P[lang].items():
                for f in forms:
                    if rev[1].startswith(f+' '):return dict(out,**self.answer(lang,None,p,self.concept(lang,rev[1][len(f)+1:])))
        # Explicit question wrappers with standard declarative inner order.
        wraps={'en':['is it true that '],'it':['è vero che '],'es':['es cierto que ']}[lang];ask=text.rstrip().endswith('?') or text.lstrip().startswith('¿')
        for w in wraps:
            if x.startswith(w):x=x[len(w):];ask=True;break
        # First-person pro-drop in Italian and Spanish, with unambiguous selected verbs.
        if lang!='en':
            for p,forms in P[lang].items():
                for f in forms[1:]:
                    if f.split()[0] in ('vivo','amo','parlo','lavoro','studio','possiedo','conosco','hablo','trabajo','estudio','poseo','conozco') and x.startswith(f+' '):x=('io ' if lang=='it' else 'yo ')+x;break
        # Conventional polar questions in English, limited to selected verbs.
        if lang=='en' and ask:
            ma=re.fullmatch(r'does (.+?) (live in|like|speak|work at|study|own|know) (.+)',x)
            if ma:
                p=next(p for p,ff in P[lang].items() if ma[2] in ff);return dict(out,**self.answer(lang,self.concept(lang,ma[1]),p,self.concept(lang,ma[3])))
        if not ask and (re.search(r'\b(?:not|never|non|nunca|no)\b',x) or re.search(r'[.;!?]\s+\S',text.strip())):return ret(reply=m['unknown'],status='unparsed')
        for p,f in sorted([(p,f) for p,forms in P[lang].items() for f in forms],key=lambda t:-len(t[1])):
            marker=' '+f+' '
            if marker not in x:continue
            a,b=x.split(marker,1)
            if not a or not b:continue
            a,b=self.concept(lang,a),self.concept(lang,b)
            if ask:return dict(out,**self.answer(lang,a,p,b))
            t=self.teach([a,p,b],source='user utterance ('+lang+'): '+text)
            return ret(reply=m['added']+self.display(lang,t['triple']),status='recorded testimony',evidence=t)
        return ret(reply=m['unknown'],status='unparsed')
    def assist(self,lang,text):
        langcheck(lang);model=os.getenv('SYNPRE_OLLAMA_MODEL')
        if not model:raise ValueError('Set SYNPRE_OLLAMA_MODEL to explicitly enable a local model')
        if len(text)>4000:raise ValueError('Utterance too long')
        # Only send an explicit user request and a bounded list of known evidence. No remote endpoint or tool execution.
        tokens=set(norm(text).split());fs=self.rows('facts');rank=sorted(fs,key=lambda r:-len(tokens.intersection(norm(' '.join(r['triple'])).split())))[:30]
        prompt='You are an EXTERNAL language tool for SynPre. Respond in '+lang+'. Use supplied testimony as evidence, not certified truth. Propose facts only if explicitly asserted by the user, never invent a fact. Use canonical English subject/object and snake_case predicate. For a question give action=query and triple pattern with null unknown roles. For other tasks action=chat. Reply clearly. Do not execute commands.'
        schema={'type':'object','properties':{'reply':{'type':'string'},'action':{'type':'string','enum':['query','assert','chat']},'query':{'type':'array','items':{'type':['string','null']},'minItems':3,'maxItems':3},'facts':{'type':'array','items':{'type':'array','items':{'type':'string'},'minItems':3,'maxItems':3},'maxItems':12}},'required':['reply','action','query','facts']}
        payload={'model':model,'stream':False,'format':schema,'options':{'temperature':0},'messages':[{'role':'system','content':prompt},{'role':'user','content':json.dumps({'utterance':text,'recorded_evidence':rank,'recent_unverified_dialogue':self.rows('assisted_episodes')[-6:],'approved_dialogue':self.rows('dialogue')[-8:]},ensure_ascii=False)}]}
        req=urllib.request.Request('http://127.0.0.1:11434/api/chat',json.dumps(payload).encode(),{'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=120) as res: raw=res.read(1000001)
        if len(raw)>1000000:raise ValueError('Model response exceeds limit')
        d=json.loads(json.loads(raw)['message']['content']);reply=d.get('reply');action=d.get('action')
        if not isinstance(reply,str) or len(reply)>12000 or action not in ('query','assert','chat') or not isinstance(d.get('facts'),list) or len(d['facts'])>12:raise ValueError('Invalid external response')
        facts=[factcheck(t) for t in d['facts']] if action=='assert' else []
        rows=[dict(index=str(i+1),triple=t,source='unverified proposal by '+model,utterance=text) for i,t in enumerate(facts)]
        self.table('pending',rows,lambda r:[r['index']],lambda r:r['triple'])
        result=dict(input=text,reply=reply,status='external assistance, unverified',model=model,proposed_facts=rows,action=action)
        if action=='query':
            q=d.get('query');
            if isinstance(q,list) and len(q)==3 and any(x is not None for x in q):
                a,p,b=q;a=canonical(a) if a is not None else None;b=canonical(b) if b is not None else None
                if p is not None and (not isinstance(p,str) or not re.fullmatch('[a-z][a-z0-9_]{0,60}',p)):raise ValueError('Invalid query predicate')
                evidence=self.answer(lang,a,p,b);result['native_answer']=evidence
                if evidence['status']=='supported':result['reply']=evidence['reply'];result['status']='tool-interpreted query, native evidence'
        episodes=self.rows('assisted_episodes')[-29:];episodes.append({'sequence':str(int(episodes[-1]['sequence'])+1 if episodes else 1),'input':text,'reply':result['reply'],'status':result['status'],'model':model})
        self.table('assisted_episodes',episodes,lambda r:[r['sequence']],lambda r:[r['reply']]);return result
    def accept(self,index):
        rows=self.rows('pending');r=next((x for x in rows if x['index']==str(index)),None)
        if not r:raise ValueError('No such pending fact')
        ans=self.teach(r['triple'],source='user approved '+r['source']+' from: '+r['utterance']);self.table('pending',[x for x in rows if x is not r],lambda r:[r['index']],lambda r:r['triple']);return ans

def calculate(expr):
    if len(expr)>180:raise ValueError('Arithmetic expression too long')
    node=ast.parse(expr,mode='eval');ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow}
    def go(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):
            if abs(n.value)>10**12:raise ValueError('Number too large')
            return fractions.Fraction(str(n.value))
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):return go(n.operand)*(1 if isinstance(n.op,ast.UAdd) else -1)
        if isinstance(n,ast.BinOp) and type(n.op) in ops:
            a,b=go(n.left),go(n.right)
            if isinstance(n.op,ast.Pow) and (b.denominator!=1 or abs(b)>100):raise ValueError('Power limit')
            r=ops[type(n.op)](a,int(b) if isinstance(n.op,ast.Pow) else b)
            if max(r.numerator.bit_length(),r.denominator.bit_length())>4096:raise ValueError('Result too large')
            return r
        raise ValueError('Only rational arithmetic is allowed')
    return go(node.body)

def omw(lang,word):
    from nltk.corpus import wordnet as wn
    code={'en':'eng','it':'ita','es':'spa'};l=code[lang];out=[]
    try:
        for s in wn.synsets(word.replace(' ','_'),lang=l)[:20]:out.append(dict(synset=s.name(),definition=s.definition(),lemmas={k:s.lemma_names(lang=v) for k,v in code.items()}))
    except LookupError as e:raise ValueError('Optional WordNet resources missing: python -m nltk.downloader wordnet omw-1.4') from e
    return {'source':'Open Multilingual WordNet; individual senses, not universal synonyms','senses':out}

def dispatch(o,line):
    cmd,*a=shlex.split(line);m=Multi(o)
    if cmd==':ml-help' and not a:return HELP
    if cmd==':ml-status' and not a:return m.status()
    if cmd==':ml-load' and not a:return m.load()
    if cmd in (':ml-say',':ml-chat') and len(a)==2:
        l=langcheck(a[0]);r=m.say(l,a[1]);return m.assist(l,a[1]) if cmd==':ml-chat' and r['status']=='unparsed' and os.getenv('SYNPRE_OLLAMA_MODEL') else r
    if cmd==':ml-teach' and len(a)==3:return m.teach(a)
    if cmd==':ml-alias' and len(a)==3:return m.alias(langcheck(a[0]),a[1],a[2])
    if cmd==':ml-pair' and len(a)==4:return m.pair(langcheck(a[0]),langcheck(a[1]),a[2],a[3])
    if cmd==':ml-retract' and len(a)==3:return m.retract(a)
    if cmd==':ml-query' and len(a)==4:
        l=langcheck(a[0]);s,p,b=[None if x=='?' else x for x in a[1:]];return m.answer(l,canonical(s) if s else None,p,canonical(b) if b else None)
    if cmd==':ml-lex' and len(a)==2:return m.lex(langcheck(a[0]),a[1])
    if cmd==':ml-translate' and len(a)==3:return m.translate(langcheck(a[0]),langcheck(a[1]),a[2])
    if cmd==':ml-omw' and len(a)==2:return omw(langcheck(a[0]),a[1])
    if cmd==':ml-assist' and len(a)==2:return m.assist(langcheck(a[0]),a[1])
    if cmd==':ml-accept' and len(a)==1:return m.accept(a[0])
    if cmd==':ml-learn' and len(a)==3:return m.learn(langcheck(a[0]),a[1],a[2])
    raise ValueError('Invalid multilingual command; see :ml-help')
