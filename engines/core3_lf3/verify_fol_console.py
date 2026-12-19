"""Run from the existing SynPre 2.0 root after extracting this add-on. No prover imports."""
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product
import json, sys
sys.path.insert(0,str(Path.cwd()))
from lab import Lab

def check():
    counts={}; B=(0,1); C=(1,2,3,4); T=C+(11,12)
    with TemporaryDirectory() as td:
        m=Lab(Path(td)/'fresh.json')
        def load(stage):
            previous={k:json.dumps(v.dump(),sort_keys=True) for k,v in m.o.instructions.items()}
            m.control(':load curricula/fol/'+stage)
            assert all(json.dumps(m.o.instructions[k].dump(),sort_keys=True)==v for k,v in previous.items()),'prior object modified'
            counts[stage]=len(m.o.instructions)
        def comp(name,v,expected):
            r=m.control(':complete fol.'+name+' minus='+','.join(map(str,v)))['result']
            if expected is None: assert r['status']=='contradiction',(name,v,r)
            else: assert r['status']=='compatible' and r['map_plus']==list(expected) and r['plus']==list(expected),(name,v,r,expected)
        load('01_logic.json')
        for a,b in product(B,repeat=2):comp('and',(a,b),(a&b,));comp('or',(a,b),(a|b,));comp('implies',(a,b),(int(not a or b),))
        load('02_binding.json'); n=bad=0
        for t,u,c,d in product(T,T,C,C):
            env={};ok=True
            for k,v in ((t,c),(u,d)):
                if k in C:ok &= k==v
                elif k in env:ok &= env[k]==v
                else:env[k]=v
            exp=(env.get(11,0),env.get(12,0)) if ok else None
            comp('match2',(t,u,c,d),exp); n+=1;bad+=not ok
        counts['pattern_ground_tests']=n;counts['rejected_matches']=bad
        comp('substitute2',(11,12,3,4),(3,4));comp('substitute2',(11,12,3,0),None)
        load('03_resolution.json'); n=0
        for l,r,p in product(B,repeat=3):comp('resolve_bit',(l,r,p),((l|r)&(1-p),))
        # independent semantic oracle: existentially eliminate pivot from conjunction
        clauses=[tuple(int(s==k) for s in signs for k in (1,-1)) for signs in product((-1,0,1),repeat=3)]
        def truth(cl,v):return any(bit and bool(v[i//2])==(i%2==0) for i,bit in enumerate(cl))
        for L,R in product(clauses,repeat=2):
            for i in range(6):
                j=i^1
                if not (L[i] and R[j]):continue
                p=tuple(int(k in (i,j)) for k in range(6)); rr=m.o.execute('fol.resolve3',L+R+p,hard=True);assert rr['status']=='compatible';out=rr['map_plus'];assert rr['plus']==out
                for vals in product(B,repeat=3):
                    vv=list(vals); target=False
                    for b in B:vv[i//2]=b;target |= truth(L,vv) and truth(R,vv)
                    assert truth(out,vals)==target,(L,R,p,out,vals)
                n+=1
        counts['resolution_semantic_cases']=n
        comp('and',(1,0),(0,));comp('match2',(11,11,2,3),None);comp('match2',(11,12,2,3),(2,3))
        # No writes to the live installation; round-trip the temporary machine.
        snap=Path(td)/'educated.json';m.control(':save '+str(snap));m.control(':new');m.control(':restore '+str(snap));comp('resolve_bit',(1,0,0),(1,));counts['checkpoint_roundtrip']='passed'
        counts['audit']=m.o.core.audit;return counts
if __name__=='__main__':print(json.dumps(check(),indent=2))
