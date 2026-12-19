"""Frozen comprehension/generation tests and progressive dialogue learning."""
from pathlib import Path
import tempfile,json
from synpre import BipolarOS
from linguistic import dispatch,Linguist
from lab import Lab
from unified_lab import Controller
ROOT=Path(__file__).resolve().parent

def run():
    with tempfile.TemporaryDirectory() as d:
        lab=Lab(Path(d)/'state.json');ctl=Controller(lab)
        ctl.control(':load '+str(ROOT/'curricula/student_01_all.json'))
        base={k:v.dump() for k,v in lab.o.instructions.items()};assert len(base)==26
        def cmd(s):return ctl.control(s)['result']
        assert cmd(':ling-say "Hello!"')['status']=='unknown language'
        cmd(':ling-load '+str(ROOT/'curricula/ling/01_contact.json'))
        assert cmd(':ling-say "Hello!"')['reply']=='Hello!'
        samples=[('nora','cocoa'),('iris','juice'),('milo','water'),('lena','milk'),('dara','soup'),('oscar','bread'),('uma','rice'),('pablo','fruit'),('hugo','cake'),('juno','pasta'),('zoe','salad'),('tariq','cheese')]
        tests=[(f'{s} likes {o}.',['assert','likes',s,o]) for s,o in samples]+[(f'What does {s} like?',['ask_object','likes',s,'?']) for s,o in samples]+[(f'Who likes {o}?',['ask_subject','likes','?',o]) for s,o in samples]
        def measure():return sum(cmd(':ling-understand '+json.dumps(t))['frames']==[f] for t,f in tests)
        before=measure();assert before==0
        cmd(':ling-load '+str(ROOT/'curricula/ling/02_grounding.json'));assert cmd(':ling-status')['facts']==0
        after=measure();assert after==len(tests)
        assert cmd(':ling-say "What does Nora like?"')['status']=='unknown fact'
        for s,o in samples:
            assert cmd(':ling-say '+json.dumps(f'{s} likes {o}.'))['learned_fact']
        answers=0
        for s,o in samples:
            for q in (f'What does {s} like?',f'Who likes {o}?'):
                r=cmd(':ling-say '+json.dumps(q));assert r['status']=='answered from testimony' and r['reply'].casefold()==f'{s} likes {o}.';answers+=1
        assert cmd(':ling-understand "Dara reads essays."')['frames']==[]
        cmd(':ling-load '+str(ROOT/'curricula/ling/03_transfer.json'))
        assert cmd(':ling-say "Dara reads essays."')['learned_fact']
        assert cmd(':ling-say "What does Dara read?"')['reply']=='Dara reads essays.'
        assert cmd(':ling-understand "Do not enter."')['frames']==[] # ungrounded predicate
        assert cmd(':ling-understand "? likes !."')['frames']==[] # nonlexical roles
        # Teacher can add a new paraphrase and observe generalization from two examples.
        assert cmd(':ling-understand "Tell me what Hugo likes."')['frames']==[]
        cmd(':ling-ground "Tell me what Alice likes." ask_object likes alice ?')
        cmd(':ling-ground "Tell me what Bob likes." ask_object likes bob ?')
        assert cmd(':ling-say "Tell me what Hugo likes."')['reply']=='Hugo likes cake.'
        # Conflicting teachers are surfaced, never silently picked; correction supersedes evidence.
        cmd(':ling-ground "What does Alice like?" ask_object reads alice ?')
        assert cmd(':ling-say "What does Alice like?"')['status']=='ambiguous'
        cmd(':ling-correct "What does Alice like?" ask_object likes alice ?')
        assert cmd(':ling-understand "What does Alice like?"')['frames']==[['ask_object','likes','alice','?']]
        assert 'ling.revisions' in lab.o.instructions
        # All original calculus/search tables preserved, including mass and provenance.
        assert {k:lab.o.instructions[k].dump() for k in base}==base
        stats=cmd(':ling-status');assert stats['facts']==13
        reloaded=Controller(Lab(Path(d)/'state.json'))
        assert reloaded.control(':ling-status')['result']==stats
        assert reloaded.control(':ling-say "Who likes cocoa?"')['result']['reply']=='Nora likes cocoa.'
        assert {k:reloaded.lab.o.instructions[k].dump() for k in base}==base
        return dict(frozen_comprehension_before=before,frozen_comprehension_after=after,frozen_cases=len(tests),novel_statements=12,question_answers=answers,additional_relation_transfer=True,new_paraphrase_generalization=True,ambiguity_and_correction=True,unknown_predicate_rejected=True,nonlexical_role_rejected=True,educational_objects_preserved=len(base),restoration=True,final=stats)
if __name__=='__main__':print(json.dumps(run(),indent=2))
