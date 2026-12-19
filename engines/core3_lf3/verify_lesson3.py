"""Exercise the actual Human Control controller, not an independent interpreter.
All tests use temporary checkpoints; the live machine is untouched.
"""
from tempfile import TemporaryDirectory
from pathlib import Path
from itertools import product
import hashlib, json
from lab import Lab
from unified_lab import Controller
from verify_fol_console import check

ROOT=Path(__file__).parent
PROOF=[
(':complete fol.resolve3 minus=1,0,0,0,0,0,0,1,1,0,0,0,1,1,0,0,0,0',[0,0,1,0,0,0]),
(':complete fol.resolve3 minus=0,0,1,0,0,0,0,0,0,1,1,0,0,0,1,1,0,0',[0,0,0,0,1,0]),
(':complete fol.resolve3 minus=0,0,0,0,1,0,0,0,0,0,0,1,0,0,0,0,1,1',[0,0,0,0,0,0])]
STUDY=':study lesson3.discovered primitives=lesson3.rotate,lesson3.reflect train=0->5;2->3 validation=1->4 depth=3 budget=30'
ROTATE=':educate lesson3.rotate 0->1 1->2 2->3 3->4 4->5 5->0'
REFLECT=':educate lesson3.reflect 0->0 1->5 2->4 3->3 4->2 5->1'

def exercise(call):
    report={}; call(':new')
    assert call(':serial-learn education/history_A.txt')['witnesses_after']==16
    original=call(':inspect lesson.serial')
    call(':load curricula/fol/01_logic.json')
    amb=call(':complete fol.and minus=1,?');assert len(amb['support'])==2 and amb['plus']==[.5]
    call(':compose fol.and fol.not lesson3.nand')
    for a,b in product((0,1),repeat=2):assert call(f':complete lesson3.nand minus={a},{b}')['map_plus']==[1-a*b]
    report['nand_truth_table']=4
    call(ROTATE);call(REFLECT);r=call(STUDY);assert r['status']=='satisfied' and r['program']==['lesson3.rotate','lesson3.reflect'];report['study']=r
    for a in (3,4,5):assert call(f':complete lesson3.discovered minus={a}')['map_plus']==[5-a]
    report['unseen_target_pairs']=3
    call(':load curricula/fol/02_binding.json')
    assert call(':complete fol.match2 minus=11,12,2,3')['map_plus']==[2,3]
    assert call(':complete fol.match2 minus=11,11,2,3')['status']=='contradiction'
    assert call(':complete fol.substitute2 minus=11,12,3,4')['map_plus']==[3,4]
    call(':load curricula/fol/03_resolution.json');report['proof_trace']=[]
    for command,expected in PROOF:
        r=call(command);assert r['status']=='compatible' and len(r['support'])==1 and r['map_plus']==expected
        report['proof_trace'].append({'command':command,'clause':r['map_plus'],'support':r['support']})
    call(':load curricula/search/01_frontier.json')
    for a,b,c in product((0,1),repeat=3):assert call(f':complete search.priority minus={a},{b},{c}')['map_plus']==[0 if c else 1 if a and b else 2]
    report['priority_cases']=8
    call(':load curricula/search/02_effort.json');modes=[];loss=[]
    for _ in range(8):
        r=call(':regulate search.effort_xor minus=0,1 plus=?');modes.append(r['mode']);loss.append(call(':feedback minus=0,1 plus=1'))
    report['regulation']={'modes':modes,'loss':loss}
    assert call(':inspect lesson.serial')==original and call(':serial-run 0NON')['stream']=='0N1O1N0'
    report['lesson1_preserved']=True; report['objects']=len(call(':objects'))
    return report

def main():
    with TemporaryDirectory() as td:
        c=Controller(Lab(Path(td)/'fresh.json'));call=lambda s:c.control(s)['result'];r=exercise(call)
        snapshot=str(Path(td)/'saved.json');objects=call(':objects');call(':save '+snapshot);call(':new');call(':restore '+snapshot);assert call(':objects')==objects and call(':serial-run 0NON')['output']=='0';r['restore']='passed'
    r['finite_calculus_verification']=check()
    r['native_hashes']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'synpre').glob('*.py')}
    print(json.dumps(r,indent=2))
if __name__=='__main__':main()
