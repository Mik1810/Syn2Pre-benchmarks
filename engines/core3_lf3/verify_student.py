"""Independent checks of the student curriculum and integration; no live state writes."""
from tempfile import TemporaryDirectory
from pathlib import Path
from itertools import product
import json
from lab import Lab
from verify_fol_console import check
from student_search import priority, prove, clause, replay

def main():
    report=check()
    def canonical(m):return {k:json.dumps(v.dump(),sort_keys=True) for k,v in m.o.instructions.items()}
    with TemporaryDirectory() as td:
        m=Lab(Path(td)/'fresh.json')
        m.control(':load curricula/fol/00_all.json'); before=canonical(m)
        m.control(':load curricula/search/01_frontier.json');m.control(':load curricula/search/02_effort.json');after=canonical(m)
        assert all(after[k]==v for k,v in before.items())
        for p,q,a in product((0,1),repeat=3):assert priority(m.o,p,q,a)==(0 if a else 1 if p and q else 2)
        r=m.control(':regulate search.effort_xor minus=0,1 plus=?')['result'];m.control(':feedback minus=0,1 plus=1');assert not m.o.pending and m.o.stats
        prem=[clause([1]),clause([-1,2]),clause([-2,3])];goal=clause([3]);r=prove(m.o,prem,goal);assert r['status']=='Theorem' and replay(prem,goal,r)
        m.control(':save '+str(Path(td)/'saved.json')); m.control(':new');m.control(':restore '+str(Path(td)/'saved.json')); assert canonical(m)==after and m.o.stats
        m.control(':new');m.control(':load curricula/search/01_frontier.json');m.control(':load curricula/search/02_effort.json');m.control(':load curricula/fol/00_all.json');assert canonical(m)==after
        m.control(':new');m.control(':load curricula/student_01_all.json');assert canonical(m)==after
        report.update(native_priority_cases=8,object_count=len(after),prior_objects_preserved=len(before),load_order='passed',combined_load='passed',native_effort_feedback='passed',proof_replay='passed',integrated_checkpoint='passed')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
