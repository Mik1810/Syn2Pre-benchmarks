"""Exercise recursive language through the full dashboard HTTP control endpoint."""
import json,os,socket,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
    state=Path(td)/'state.json'
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    p=subprocess.Popen([sys.executable,'lab.py','--state',str(state),'--port',str(port)],cwd=ROOT,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'},stdout=subprocess.DEVNULL)
    def get(path):
        with urllib.request.urlopen(url+path,timeout=10) as r:return r.read()
    def cmd(line):
        req=urllib.request.Request(url+'/control',data=json.dumps({'line':line}).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)['result']
    try:
        for _ in range(100):
            try:get('/status');break
            except OSError:time.sleep(.05)
        else:raise RuntimeError('server did not start')
        assert 'UI 1.3' in json.loads(get('/version'))['interface']
        html=get('/');assert all(x in html for x in (b'id="lingMode"',b'id="lingCreate"',b'id="cmd"',b'id="bgStart"'))
        cmd(':load curricula/student_01_all.json');base={x['name']:x for x in json.loads(state.read_text())['instructions']}
        cmd(':ling-load curricula/ling/02_grounding.json')
        for n in ('04_recursive_lexicon','05_recursive_np','06_recursive_logic','07_recursive_vocabulary','08_recursive_paraphrase'):cmd(':rec-load curricula/ling/'+n+'.json')
        assert cmd(':rec-status')['rules']==23
        assert cmd(':rec-parse "the owner of the red book" np')['status']=='unique'
        assert cmd(':rec-generate \'["np","the",["np","red",["np","lamp"]]]\'')['utterances']==['The red lamp']
        assert cmd(':rec-say ":new"')['status']=='unknown'
        assert cmd(':rec-create "the friend of nora likes the red lamp"')['verified']==2
        assert len(cmd(':rec-equivalents "the friend of nora likes the red lamp"')['utterances'])==2
        for w in ('the friend of nora likes the red lamp','if the friend of nora likes the red lamp then the owner of the key sees the friend of nora','if the owner of the key sees the friend of nora then the owner of the key likes the red lamp'):
            assert cmd(':rec-say "'+w+'"')['status']=='recorded'
        r=cmd(':rec-say "Is it true that the owner of the key likes the red lamp?"');assert r['status']=='Theorem' and r['input'].startswith('Is it true')
        assert 'Recursive language' in cmd(':help')
        after={x['name']:x for x in json.loads(state.read_text())['instructions']};assert all(after[k]==v for k,v in base.items())
        cmd(':restore '+str(state));assert cmd(':rec-status')['facts']==3;assert len(cmd(':rec-equivalents "the friend of nora likes the red lamp"')['utterances'])==2
        print('PASS: full dashboard HTTP, recursive education, generation, creation, native equivalence query, proof, checkpoint restore, and educational retention')
    finally:p.terminate();p.wait(timeout=20)
