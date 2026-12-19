"""Replay persisted certificates, verify native invariants and test console integration."""
import hashlib,json,tempfile
from pathlib import Path
from school.clique_dual import instances, get_case,graph,validate, summarize
from school.clique_education.clique import verify,graph as bit_graph
from syn2lab import Syn2Lab
from unified_lab import Controller
from school.bench import digest
R=Path(__file__).resolve().parent
report=json.loads((R/'school/results/clique_dual.json').read_text())
for row in report['rows']:
    if row['graph']=='historical150':n,e=get_case(row['graph'])
    else:n,e=next((n,e) for name,n,e,k in instances(row['seed']) if name==row['graph'])
    a=graph(n,e);rel,_=bit_graph(n,e,'input');mask=lambda g:sum(1<<v for v in g)
    for r in row['regimes']:
        validate(a,r['clique'],r['coloring']);assert r['L']<=row['optimum']<=r['U']
        assert len(r['clique'])==r['L'] and len(r['coloring'])==r['U']
        assert all(x[0]<=y[0] and x[1]>=y[1] for x,y in zip(r['trace'],r['trace'][1:]))
    for r in row['local']:
        assert verify(rel,(1<<n)-1,mask(r['clique']),r['proof'],r['status']=='optimal')
        if r['status']=='optimal':assert r['size']==row['optimum']
print('PASS: all saved global witnesses and complete local proof trees (25 instances)')
assert summarize(report)['local'][1]['certified']==25
for f,h in [('core.py','cf8fe8e0a75b701633c192ea75f70fe7bd7cf3c6bc583cb7089bd96263e6c108'),('os.py','5a4b1404e6e49a790c7cedce6e35b502f748eff7ad66653c7c1dcea2a6bbfdf8'),('primitives.py','fb23b4074830c522d1971f9cc69545e903ee146e1456346d312c808588d8fcb5')]:assert hashlib.sha256((R/'synpre'/f).read_bytes()).hexdigest()==h
print('PASS: CoreISA kernel and unchanged OS hashes')
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'state.json';lab=Syn2Lab(p);ctl=Controller(lab);cmd=lambda line:ctl.control(line)['result']
    d=cmd(':school-clique C5 20');assert d['regimes'][-1]['gap']==1 and d['local'][1]['nodes']==3
    assert len(d['objects'])==2;before=digest(lab.o);cmd(':school-clique C5 20');assert digest(lab.o)==before
    assert cmd(':school-clique-educate color')['rows']==90;before=digest(lab.o);assert cmd(':school-clique-solve C5 color')['size']==2;assert digest(lab.o)==before
    ctl.checkpoint();assert digest(Syn2Lab(p).o)==before
    assert cmd(':school-clique multipartite 5')['regimes'][-1]['certified']
print('PASS: console, repeat education, old curriculum, frozen objects, checkpoint and perfect graph')
print('PASS: MaxClique integration')
