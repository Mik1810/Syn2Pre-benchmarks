"""Independent multilingual checks. No external model call, no live state mutation."""
import json, random, tempfile, time, os, io
from pathlib import Path
from unittest.mock import patch
from synpre.os import BipolarOS
from multilingual import Multi,dispatch,calculate,ROOT
from multilingual_corpus import connect,DEFAULT,norm,query
from linguistic import Linguist
from recursive_linguistic import Recursive

def run():
    start=time.monotonic();o=BipolarOS();o.curriculum(json.loads((ROOT/'curricula/student_01_all.json').read_text()));Linguist(o).load(ROOT/'curricula/ling/02_grounding.json');r=Recursive(o);r.teach(json.loads((ROOT/'curricula/ling/00_recursive_all.json').read_text())['lessons']);old={k:json.loads(json.dumps(v.dump())) for k,v in o.instructions.items()};m=Multi(o);status=m.load();
    assertions=[('en','{a} lives in Rome.'),('it','{a} vive a Roma.'),('es','{a} vive en Roma.')];questions=[('en','Where does {a} live?'),('it','Dove vive {a}?'),('es','¿Dónde vive {a}?')];counts={};examples=[];rng=random.Random(63271)
    for i,(l,t) in enumerate(assertions):
        for j,(ql,q) in enumerate(questions):
            good=0
            for k in range(10):
                name='Neral'+str(i)+str(j)+str(k);a=t.format(a=name);b=q.format(a=name);res=m.say(l,a);assert res['status']=='recorded testimony';out=m.say(ql,b);assert out['evidence'][0]['triple']==[name.lower(),'lives_in','rome'];good+=1
                if k==0:examples.append({'input':a,'question':b,'answer':out['reply'],'evidence':out['evidence']})
            counts[l+'→'+ql]=good
    # Verify independently spelled cross-lingual facts and deductions.
    derivations=[('en','Is it true that a dolphin is an animal?',['dolphin','is_a','animal']),('it','È vero che il delfino è un animale?',['dolphin','is_a','animal']),('es','¿Es cierto que el delfín es un animal?',['dolphin','is_a','animal']),('en','What is a square?',['square','is_a','shape']),('it','Dove si trova Madrid?',['madrid','located_in','europe']),('es','¿Dónde está Roma?',['rome','located_in','europe'])]
    for lang,text,t in derivations:
        out=m.say(lang,text);pr=next(x['proof'] for x in out['evidence'] if x['triple']==t);assert len(pr)>1
        assert pr[0]['triple'][0]==t[0] and pr[-1]['triple'][2]==t[2] and all(x['triple'][1]==t[1] for x in pr) and all(x['triple'][2]==y['triple'][0] for x,y in zip(pr,pr[1:]));assert all(x in m.rows('facts') for x in pr)
    assert m.say('en','Where does Neverheard live?')['status']=='unknown'
    assert m.say('en','Nora does not like coffee.')['status']=='unparsed'
    assert m.say('en','Where does Alice live?')['status']=='unknown'
    assert m.say('it','Vivo a Milano.')['status']=='recorded testimony';assert m.say('es','¿Dónde vivo?')['evidence'][0]['triple']==['user','lives_in','milan']
    assert m.say('it','Cosa ama Nora?')['status']=='unknown';m.say('es','Nora ama el café.');assert m.say('en','Who likes coffee?')['evidence'][0]['triple']==['nora','likes','coffee'];m.retract(['nora','likes','coffee']);assert m.say('it','Cosa ama Nora?')['status']=='unknown'
    assert str(calculate('(2+3)**4 / 7'))=='625/7'
    try:calculate('__import__("os").system("false")');raise AssertionError('unsafe expression accepted')
    except ValueError:pass
    m.alias('es','computer','computadora');assert m.translate('es','it','computadora')[0]['translation']=='computer'
    m.pair('it','es','una frase mai vista','una frase nunca vista');assert m.translate('es','it','una frase nunca vista')[0]['translation']=='una frase mai vista'
    m.learn('it','Come va il laboratorio?','Il laboratorio è pronto.');assert m.say('it','Come va il laboratorio?')['status']=='learned reply'
    # Model transport contract mocked; no claim about model quality.
    def fake(d):
        return io.BytesIO(json.dumps({'message':{'content':json.dumps(d)}}).encode())
    before=len(m.rows('facts'))
    with patch.dict(os.environ,{'SYNPRE_OLLAMA_MODEL':'mock-for-contract-test'}),patch('urllib.request.urlopen',return_value=fake({'reply':'Ho capito.','action':'assert','query':[None,None,None],'facts':[['iris','studies','logic']]})):
        a=m.assist('it','Iris si dedica allo studio della logica.');assert len(m.rows('facts'))==before and len(a['proposed_facts'])==1
    m.accept(1);assert m.say('es','¿Qué estudia Iris?')['evidence'][0]['triple']==['iris','studies','logic']
    with patch.dict(os.environ,{'SYNPRE_OLLAMA_MODEL':'mock-for-contract-test'}),patch('urllib.request.urlopen',return_value=fake({'reply':'Wrong speculative external reply','action':'query','query':['iris','studies',None],'facts':[]})):
        a=m.assist('en','What academic subject has Iris taken up?');assert a['status']=='tool-interpreted query, native evidence' and a['native_answer']['evidence'][0]['triple']==['iris','studies','logic']
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'state.json';o.save(p);new=BipolarOS.load(p);mm=Multi(new);assert mm.say('es','¿Qué estudia Iris?')['status']=='supported';assert mm.say('it','Come va il laboratorio?')['status']=='learned reply';assert all(json.loads(json.dumps(new.instructions[k].dump()))==v for k,v in old.items())
    assert all(json.loads(json.dumps(o.instructions[k].dump()))==v for k,v in old.items());
    # Real corpus, isolated split. English normalized strings are group-held-out; reverse is not independently split.
    with connect() as db:
        assert db.execute('SELECT COUNT(*) FROM test t WHERE EXISTS(SELECT 1 FROM pairs p WHERE p.lang=t.lang AND p.en_norm=t.en_norm)').fetchone()[0]==0
        stats=json.loads(db.execute("SELECT v FROM meta WHERE k='stats'").fetchone()[0]);linkcount=db.execute('SELECT count(*) FROM word_links').fetchone()[0]
        # Dictionary is independently supplied reference; never used to generate association table.
        refs=[];hits=[0,0,0];eligible=0
        for line in (ROOT/'curricula/multi/lexicon.tsv').read_text().splitlines():
            if not line or line.startswith('#'):continue
            c,en,it,es=line.split('\t');en,it=norm(en),norm(it)
            if ' ' in en or ' ' in it:continue
            candidates=[x[0] for x in db.execute("SELECT candidate FROM word_links WHERE src='en' AND dst='it' AND word=? ORDER BY score DESC LIMIT 12",(en,))]
            eligible+=bool(candidates);hits[0]+=int(it in candidates[:1]);hits[1]+=int(it in candidates[:5]);hits[2]+=int(it in candidates[:12]);refs.append({'en':en,'expected_it':it,'top5':candidates[:5]})
        # Natural exact queries: 100 training examples, expected translations must be among index rows (not generalization).
        rows=db.execute("SELECT en,other FROM pairs WHERE lang='it' AND id%3907=0 LIMIT 100").fetchall();exact=sum(bool(query(db,'en','it',en,5,False)) for en,_ in rows)
        # Genuinely unseen source utterances: evaluate coverage of near-example retrieval, not translation quality.
        test=db.execute("SELECT en,other FROM test WHERE lang='it'").fetchall();rng.shuffle(test);near=[]
        for en,it in test[:40]:
            assert not query(db,'en','it',en,5,False);r=query(db,'en','it',en,1,True)
            near.append({'source':en,'reference':it,'retrieved':r[0] if r else None})
    return {'starter':status,'cross_lingual':counts,'examples':examples,'cross_lingual_correct':sum(counts.values()),'cross_lingual_total':90,'derivations_verified':len(derivations),'prior_objects_preserved':len(old),'mock_tool_contract':'passed; actual model not run','corpus':stats,'word_links':linkcount,'dictionary_reference':{'total':len(refs),'has_candidates':eligible,'top1':hits[0],'top5':hits[1],'top12':hits[2],'samples':refs},'training_exact_lookup':{'found':exact,'n':len(rows)},'heldout_retrieval':{'n':len(near),'similar_found':sum(bool(x['retrieved']) for x in near),'exact':0,'examples':near},'seconds':round(time.monotonic()-start,3)}
if __name__=='__main__':
    out=run();(ROOT/'multilingual_results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in out.items() if k not in ('examples','dictionary_reference','heldout_retrieval')},ensure_ascii=False,indent=2));print({k:v for k,v in out['dictionary_reference'].items() if k!='samples'});print({k:v for k,v in out['heldout_retrieval'].items() if k!='examples'})
