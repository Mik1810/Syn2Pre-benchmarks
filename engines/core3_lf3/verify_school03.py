"""School 03 release regression: native source identity, data adapters, scripts,
checkpoint, actual HTTP routes and batch failure isolation. Run from release root.
"""
import hashlib,json,os,socket,subprocess,sys,tempfile,time
from pathlib import Path
from urllib.request import urlopen
from syn2lab import Syn2Lab
from unified_lab import Controller
from school.bench import digest
from school.tree import read_tree
from school.batch import run
from school.custom import classifier_benchmark,regression_benchmark,sequence_benchmark,navigation_benchmark
from synpre import BipolarOS
ROOT=Path(__file__).resolve().parent
D=ROOT/'school'/'experiments'/'data'

def check(s):print('PASS: '+s,flush=True)

def main():
    m=json.loads((ROOT/'core_audit/patch_manifest.json').read_text())
    for path,sha in m['installed'].items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==sha
    for p in ('core.py','primitives.py'):assert (ROOT/'synpre'/p).read_bytes()==(ROOT/'core_audit'/p).read_bytes()
    check('Installed CoreISA and unchanged OS/dyad hashes match audit')
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);state=td/'state.json';lab=Syn2Lab(state);ctl=Controller(lab);cmd=lambda line:ctl.control(line)['result'];tree=read_tree()
        assert len(tree)>=4 and len({x['id'] for x in tree})==len(tree)
        scripts=['csv_iris','scalar_regression','integer_sequence','custom_graph'];bundled=[(ROOT/'school'/'experiments'/'scripts'/(name+'.syn')).read_text() for name in scripts]
        assert set(scripts)<={x['id'] for x in tree}
        for name,script in zip(scripts,bundled):
            r=cmd(script);assert r['status']=='completed',r.get('error');check('Tree script '+name+' executed')
        before=digest(lab.o);p=cmd(':school-predict student.iris 5.1,?,1.4,0.2');assert p['label']=='setosa' and p['observed']==3 and abs(sum(p['class_weights'].values())-1)<1e-10
        assert cmd(':school-predict student.iris *')['observed']==0
        q=cmd(':school-next student.recurrence 1 2');assert q['B2']['top1']==3 and q['B2']['status']=='unique' and q['B1']['status']=='ambiguous'
        q=cmd(':school-next student.recurrence 111 222');assert q['B2']['status']=='empty' and q['B2']['top1'] is None
        q=cmd(':school-regress student.sine 0.35');assert abs(q['prediction']-.3429)<.1
        q=cmd(':school-search student.graph 0 3 4');assert q['steps']==3
        assert cmd(':school-search student.graph 0 3 2')['path'] is None
        assert digest(lab.o)==before;check('Masked prediction, unknown context, regression, bounded graph, frozen acquired objects')
        for script in bundled:assert cmd(script)['status']=='completed'
        assert digest(lab.o)==before;check('Repeated custom education is idempotent')
        ctl.checkpoint();assert digest(Syn2Lab(state).o)==before;check('Custom education survives checkpoint restore')
        try:classifier_benchmark(D/'iris_train.csv',D/'iris_train.csv',D/'iris_test.csv')
        except ValueError:pass
        else:raise AssertionError('Identical train/validation path accepted')
        check('Identical split files rejected')
        a=classifier_benchmark(D/'iris_train.csv',D/'iris_validation.csv',D/'iris_test.csv');assert a['test']==30 and abs(a['accuracy']-29/30)<1e-10
        r=regression_benchmark(D/'sine_train.csv',D/'sine_validation.csv',D/'sine_test.csv');assert r['metrics']['prediction']['rmse']<r['metrics']['training_mean']['rmse']
        s=sequence_benchmark(D/'recurrence_train.jsonl',D/'recurrence_test.jsonl');assert s['metrics']['B2']['unique_correct']==250 and s['metrics']['B2']==s['metrics']['flat_second_order']
        n=navigation_benchmark(D/'graph_edges.json',D/'graph_queries.json');assert [x['status'] for x in n['examples']]==['found','beyond_horizon','unreachable_in_supplied_graph','found'];check('All four independent data benchmarks and controls')
        plan=td/'plan.json';plan.write_text(json.dumps([{'id':'bad','kind':'no-such-kind'},{'id':'good','kind':'sequence','train':str(D/'recurrence_train.jsonl'),'test':str(D/'recurrence_test.jsonl')}]))
        r=run(plan,td/'run');assert [x['status'] for x in r['jobs']]==['failed','passed'] and (td/'run/summary.csv').exists() and (td/'run/good.json').exists();check('Batch records failed job, continues and writes result/manifest')
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        p=subprocess.Popen([sys.executable,'syn2lab.py','--port',str(port),'--state',str(td/'http.json')],env=dict(os.environ,OPENBLAS_NUM_THREADS='1'),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            base=f'http://127.0.0.1:{port}'
            for i in range(100):
                try:
                    with urlopen(base+'/status',timeout=1):break
                except OSError:time.sleep(.05)
            with urlopen(base+'/school/tree') as f:assert json.load(f)==tree
            with urlopen(base+'/school/manual') as f:assert b'School 04' in f.read()
            with urlopen(base+'/version') as f:assert 'CoreISA' in json.load(f)['core']
            check('Real HTTP tree, manual and release version routes')
        finally:p.terminate();p.communicate(timeout=10)
    print('All School 03 checks passed.')
if __name__=='__main__':main()
