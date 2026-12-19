"""Actual controller and local HTTP integration tests for School edition."""
import tempfile, hashlib, json, subprocess, sys, os, time, socket
from pathlib import Path
from urllib.request import urlopen,Request
from syn2lab import Syn2Lab
from unified_lab import Controller
from school.bench import digest
ROOT=Path(__file__).resolve().parent
PASS=[]
def check(s):PASS.append(s);print('PASS:',s,flush=True)
def main():
    orig={'core.py':'cf8fe8e0a75b701633c192ea75f70fe7bd7cf3c6bc583cb7089bd96263e6c108','os.py':'5a4b1404e6e49a790c7cedce6e35b502f748eff7ad66653c7c1dcea2a6bbfdf8','primitives.py':'fb23b4074830c522d1971f9cc69545e903ee146e1456346d312c808588d8fcb5'}
    hashes={n:hashlib.sha256((ROOT/'synpre'/n).read_bytes()).hexdigest() for n in orig};assert hashes==orig;check('CoreISA kernel and unchanged OS verified')
    with tempfile.TemporaryDirectory() as td:
        state=Path(td)/'state.json';lab=Syn2Lab(state);ctl=Controller(lab)
        cmd=lambda s:ctl.control(s)['result']
        assert 'Student experimentation tree' in cmd(':help');check('School commands included in native help')
        r=cmd(':script school/scripts/01_xor_from_examples.syn');assert r['status']=='completed' and r['results'][-1]['result']['target']['values']==[[1.]];check('Explicit paired education script resolves XOR')
        r=cmd(':school-demo classifier');assert r['target']['count']==2;assert cmd(':converge')['target']['values']==[[1.]];d=digest(lab.o);cmd(':school-demo classifier');assert digest(lab.o)==d;check('XOR demo initial ambiguity, exact completion, idempotent education')
        r=cmd(':school-iris\n:school-classify 5.1,3.5,1.4,0.2');assert r['status']=='completed' and r['results'][-1]['result']['soft_class']==0;check('Real Iris education and soft / Boolean classification')
        r=cmd(':school-digits\n:school-digit 0 checkerboard');assert r['status']=='completed';v=r['results'][-1]['result'];assert sum(p is None for row in v['observed'] for p in row)==32 and len(v['class_weights'])==10;check('Digit education and genuine partial observations')
        cmd(':school-demo sequence');r=cmd(':converge');assert r['target']['count']==1 and r['target']['values']==[[3.]];check('Sequence extrapolation through internal convergence')
        r=cmd(':script school/scripts/04_graph_from_examples.syn');assert r['status']=='completed' and len(r['results'][-1]['result']['path'])==5;check('Explicit graph education, path readout from supported witnesses')
        cmd(':school-demo graph');cmd(':converge');assert len(cmd(':school-path')['path'])==5;assert cmd(':school-search school.graph 0 6 8')['steps']==4;check('Graph demo and iterative horizon schedule')
        cmd(':school-demo planner');cmd(':converge');v=cmd(':school-path')['path'];assert len(v)==13 and [0.,4.,1.] in [list(x) for x in v];assert cmd(':school-search school.planner 0,0,0 4,0,0 24')['path'] is None;check('Key-door planner, 12-step legal solution and impossible goal')
        before=digest(lab.o);r=cmd(':school-bench classifier 1');assert r['runs'][0]['xor']['dyad_unique']==4;assert before==digest(lab.o);check('Benchmarks do not alter live acquired instructions')
        ctl.checkpoint();restored=Syn2Lab(state);assert digest(restored.o)==digest(lab.o);assert restored.probe is None;check('Persistent school objects restored; manual probe transient')
        # True browser API transport, no graphical engine required.
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1');p=subprocess.Popen([sys.executable,'syn2lab.py','--port',str(port),'--state',str(Path(td)/'http.json')],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            base=f'http://127.0.0.1:{port}'
            for i in range(100):
                try:
                    with urlopen(base+'/status',timeout=1) as f:json.load(f)
                    break
                except OSError:time.sleep(.05)
            else:raise RuntimeError('HTTP startup failed')
            assert 'Experimentation tree' in urlopen(base+'/').read().decode();assert 'Five computational tasks' in urlopen(base+'/school').read().decode()
            def post(s):
                q=Request(base+'/control',json.dumps({'line':s}).encode(),{'Content-Type':'application/json'});return json.load(urlopen(q))['result']
            assert post(':school-demo graph')['target']['count']==1;post(':converge');assert len(post(':school-path')['path'])==5;assert post(':school-bench sequence 1')['runs'][0]['structured']['unique']==100;check('Local HTTP console, guide, live graph commands and real benchmark transport')
        finally:p.terminate();p.communicate(timeout=10)
    print(json.dumps(dict(status='passed',checks=PASS,kernel_sha256=hashes),indent=2))
if __name__=='__main__':main()
