"""Frozen, reproducible recursive-education experiment. Does not touch live state."""
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import defaultdict
import random,json,time
from lab import Lab
from recursive_linguistic import Recursive,tree,depth,key,tk,as_rule
from linguistic import realize
ROOT=Path(__file__).resolve().parent
N=lambda h,*c:('np',h,*c)
S=lambda h,*c:('s',h,*c)
Q=lambda t:('q','ask',t)
# Independent teacher grammar. Used exclusively by fixture generator and exam oracle.
# Runtime receives aligned examples, not this map.
TEACHER={('np','red'):('red',0),('np','small'):('small',0),('np','the'):('the',0),('np','friend'):('friend','of',0),('np','owner'):('owner','of',0),('np','pair'):('pair','of',0,'and',1),('s','likes'):(0,'likes',1),('s','sees'):(0,'sees',1),('s','not'):('it','is','false','that',0),('s','and'):('both',0,'and',1),('s','implies'):('if',0,'then',1),('q','ask'):('is','it','true','that',0,'?')}
def oracle(t):
    if len(t)==2:return (t[1],)
    return tuple(z for p in TEACHER[t[:2]] for z in ((p,) if isinstance(p,str) else oracle(t[p+2])))
def lesson(t):return [realize(oracle(t)),t]
A,B,C,D=map(N,['alice','bob','book','cup'])
P=S('likes',A,C);R=S('sees',B,D);T=S('likes',B,D)
LEX=[N(x) for x in ('alice','bob','book','cup','lamp','nora','milo','garden','bird','key')]
# Nonrecursive supervision of individual constructions. Logical constructors must
# use already grounded atomic statements (semantic depth 1); no repeated
# constructor nesting is demonstrated. Three examples identify ordered binary child roles.
BASE=[lesson(t) for t in LEX[:4]]
NP=[]
for h in ('red','small','the','friend','owner'):
    NP.extend(lesson(N(h,x)) for x in (C,D))
NP.extend(lesson(N('pair',x,y)) for x,y in [(A,A),(B,B),(A,B)])
ST=[]
for h in ('likes','sees'):
    ST.extend(lesson(S(h,x,y)) for x,y in [(A,C),(B,D),(A,D)])
ST+= [lesson(S('not',p)) for p in (P,R)]
for h in ('and','implies'):
    ST.extend(lesson(S(h,x,y)) for x,y in [(P,P),(R,R),(P,R)])
ST+= [lesson(Q(p)) for p in (P,R)]
NEW=[lesson(t) for t in LEX[4:]]
PARA=[['Alice is fond of book',P],['Bob is fond of cup',T]]

def make_curricula():
    p=ROOT/'curricula'/'ling';p.mkdir(exist_ok=True,parents=True)
    for name,rows in [('04_recursive_lexicon',BASE),('05_recursive_np',NP),('06_recursive_logic',ST),('07_recursive_vocabulary',NEW),('08_recursive_paraphrase',PARA)]:
        (p/(name+'.json')).write_text(json.dumps({'lessons':rows},indent=2)+'\n')

def run():
    make_curricula();rng=random.Random(27062026)
    with TemporaryDirectory() as d:
        m=Lab(Path(d)/'state.json');m.control(':load '+str(ROOT/'curricula/student_01_all.json'))
        from linguistic import Linguist
        l=Linguist(m.o);l.load(ROOT/'curricula/ling/01_contact.json');l.load(ROOT/'curricula/ling/02_grounding.json')
        old={k:v.dump() for k,v in m.o.instructions.items()};r=Recursive(m.o)
        reports={}
        for name,rows in [('lexicon',BASE),('noun phrases',NP),('statements and questions',ST),('new vocabulary only',NEW)]:reports[name]=r.teach(rows)
        assert len(r.rows('rules'))==22, r.status() # 10 leaves + 12 constructors
        # All examples must roundtrip with exact same intended meaning.
        for w,t in r.examples():
            v=r.parse_tokens(w,t[0]);assert v['trees']==[t],(w,t,v)
        known={w for w,_ in r.examples()}
        def np_at(d):
            if not d:return rng.choice(LEX)
            h=rng.choice(['red','small','the','friend','owner','pair'])
            if h=='pair':return N(h,np_at(d-1),np_at(rng.randrange(d)))
            return N(h,np_at(d-1))
        def s_at(d):
            if d<=1:return S(rng.choice(['likes','sees']),rng.choice(LEX),rng.choice(LEX))
            h=rng.choice(['likes','sees','not','and','implies'])
            if h in ('likes','sees'):return S(h,np_at(d-1),np_at(rng.randrange(d)))
            if h=='not':return S(h,s_at(d-1))
            return S(h,s_at(d-1),s_at(rng.randrange(1,d)))
        fixtures=[]
        # Equal fixed-size test per depth, no exact training utterance.
        for d0 in range(1,9):
            seen=set()
            while len(seen)<40:
                t=np_at(d0) if len(seen)%2==0 else s_at(d0);w=oracle(t)
                if depth(t)!=d0 or w in known or w in seen or len(w)>65:continue
                seen.add(w);fixtures.append((w,t))
        totals=[];all_examples=[]
        for d0 in range(1,9):
            out=dict(depth=d0,cases=0,flat=0,shallow_parse=0,recursive_parse=0,shallow_generate=0,recursive_generate=0,budget=0,max_tokens=0,chart_work=0,native_ticks=0)
            for w,t in fixtures:
                if depth(t)!=d0:continue
                text=realize(w);shallow=1 if t[0]=='np' else 2
                # Shallow baseline uses a fixed depth cap.
                # For s, depth-2 can include an atomic sentence within a connective.
                p=r.parse(text,t[0]);g=r.generate(t);p0=r.parse(text,t[0],max_depth=shallow);g0=r.generate(t,max_depth=shallow)
                ok=p['trees']==[t];eg=text in g['utterances'];out['cases']+=1;out['flat']+=int(w in known);out['shallow_parse']+=int(p0['trees']==[t]);out['recursive_parse']+=int(ok);out['shallow_generate']+=int(text in g0['utterances']);out['recursive_generate']+=int(eg);out['budget']+=int(p['status']=='budget');out['max_tokens']=max(out['max_tokens'],len(w));out['chart_work']+=p['work'];out['native_ticks']+=p['native_ticks']+g['native_ticks']
                all_examples.append(dict(text=text,tree=t,parse=p['status'],exact=ok,generated=eg,depth=d0))
            totals.append(out)
        # Reuse actual regulator for grammar-conjecture scheduling. Full search
        # gives same rule repertoire; order can vary and regulation costs ticks.
        base_rules=[x['rule'] for x in r.rows('rules')];reg=r.teach([],policy='regulated');assert base_rules==[x['rule'] for x in r.rows('rules')]
        # New paraphrase taught after exam. Existing meanings, novel wording.
        test=[]
        for x,y in [(N('the',N('red',N('lamp'))),N('friend',N('nora'))),(N('owner',N('key')),N('the',N('small',N('bird')))),(N('friend',N('owner',N('milo'))),N('pair',N('book'),N('cup')))]:
            t=S('likes',x,y);w=oracle(x)+('is','fond','of')+oracle(y);test.append((realize(w),t))
        before=sum(r.parse(w)['trees']==[t] for w,t in test);assert before==0
        para=r.teach(PARA,policy='regulated');after=sum(r.parse(w)['trees']==[t] for w,t in test);assert after==len(test)
        paraphrases=[]
        for w,t in test:
            g=r.generate(t)['utterances'];assert w in g and all(r.parse(x)['trees']==[t] for x in g);paraphrases.append(dict(tree=t,utterances=g))
        # Test deliberate ambiguity: binary symmetric training produces two
        # hypotheses until a discriminating example disqualifies one.
        a=N('beside',A,A);b=N('beside',B,B);u=N('beside',A,B)
        r.teach([['Alice beside alice',a],['Bob beside bob',b]])
        amb=r.parse('Alice beside bob','np');assert amb['status']=='ambiguous',amb
        discrimination=r.teach([['Alice beside bob',u]]);assert r.parse('Alice beside bob','np')['trees']==[u]
        # Creative exploration: four independently composable occurrences of
        # one relation with two learned surface realizations -> sixteen surfaces.
        # Use two distinct meaning trees; native relational join must not mix them.
        creativity=[]
        p1=S('likes',N('the',N('red',N('lamp'))),N('friend',N('nora')))
        p2=S('likes',N('owner',N('key')),N('the',N('small',N('bird'))))
        p3=S('likes',N('friend',N('owner',N('milo'))),N('pair',N('book'),N('cup')))
        p4=S('likes',N('garden'),N('bird'))
        for term in (S('and',S('and',p1,p2),S('and',p3,p4)),S('and',S('and',p2,p1),S('and',p3,p4))):
            w=realize(oracle(term));c=r.create(w);assert c['verified']==16 and c['equivalence_pairs']==256*(len(creativity)+1),c
            v=r.equivalents(w);assert len(v['utterances'])==16 and set(v['utterances'])==set(c['utterances']);creativity.append(c)
        assert not set(creativity[0]['utterances'])&set(creativity[1]['utterances'])
        # Actual mathematical competence: nested NP atoms, logical connective
        # meanings acquired from examples, native finite resolution and regulator.
        x=N('the',N('friend',N('nora')));y=N('the',N('red',N('lamp')));z=N('the',N('owner',N('the',N('key'))))
        p=S('likes',x,y);q=S('sees',z,x);g=S('likes',z,y)
        dialogue=[]
        for t in (p,S('implies',p,q),S('implies',q,g),Q(g)):
            w=realize(oracle(t));v=r.say(w);dialogue.append(dict(utterance=w,result=v))
        result=dialogue[-1]['result'];assert result['status']=='Theorem',result
        # Negative test: converse of a new fact not entailed, same 3 atom cap.
        neg=r.say(realize(oracle(Q(S('not',g)))));assert neg['status']=='Unknown' and neg['inference']['countermodels'],neg
        # No statement was falsely admitted as truth by the search policy.
        assert {k:m.o.instructions[k].dump() for k in old}==old
        m.save();rr=Recursive(Lab(m.path).o);assert rr.status()==r.status();assert rr.parse(test[0][0])['trees']==[test[0][1]]
        assert rr.say(realize(oracle(Q(g))))['status']=='Theorem'
        assert len(rr.equivalents(creativity[0]['utterances'][0])['utterances'])==16
        # A later grammar change removes the stale derived equivalence table.
        rr.teach([['Blue book',N('blue',C)],['Blue cup',N('blue',D)]])
        assert rr.equivalents(creativity[0]['utterances'][0])['status']=='unknown'
        return dict(seed=27062026,teacher_examples_before_exam=len(BASE+NP+ST+NEW),training_max_depth=max(depth(t) for _,t in BASE+NP+ST+NEW),curriculum=reports,depth_results=totals,exam=all_examples,regulated_discovery=reg,paraphrase_before=before,paraphrase_after=after,paraphrase_cases=paraphrases,creativity=creativity,paraphrase_education=para,ambiguity_before=amb,discrimination=discrimination,dialogue=dialogue,negative_question=neg,previous_objects_preserved=len(old),restored=True)
if __name__=='__main__':
    t=time.monotonic();result=run();result['seconds']=time.monotonic()-t
    (ROOT/'recursive_results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k in ('depth_results','teacher_examples_before_exam','training_max_depth','paraphrase_before','paraphrase_after','previous_objects_preserved','restored','seconds')},indent=2));print('Deduction:',result['dialogue'][-1]['result']['reply'])
