"""Actual full dashboard HTTP/control test; not a visual browser test."""
import json,os,socket,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
    state=Path(td)/'state.json'
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    url=f'http://127.0.0.1:{port}';p=subprocess.Popen([sys.executable,'lab.py','--state',str(state),'--port',str(port)],cwd=ROOT,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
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
        html=get('/');assert all(x in html for x in (b'id="multiPanel"',b'id="mlAssist"',b'id="cmd"',b'id="bgStart"',b'id="lingMode"'))
        cmd(':load curricula/student_01_all.json');base={x['name']:x for x in json.loads(state.read_text())['instructions']}
        assert cmd(':ml-load')['concepts']==147
        assert cmd(':ml-say it "Ada vive a Roma."')['status']=='recorded testimony'
        assert cmd(':ml-say es "¿Dónde vive Ada?"')['evidence'][0]['triple']==['ada','lives_in','rome']
        assert cmd(':ml-say en "Who lives in Rome?"')['status']=='supported'
        assert cmd(':ml-lex en dog')['bilingual_candidates'][0]['word']=='cane'
        assert cmd(':ml-translate en it "I love you."')[0]['match']=='exact'
        assert cmd(':ml-say en "Calculate (5+2)**3"')['reply']=='343'
        assert 'Multilingual lab' in cmd(':help')
        after={x['name']:x for x in json.loads(state.read_text())['instructions']};assert all(after[k]==v for k,v in base.items())
        cmd(':restore '+str(state));assert cmd(':ml-say es "¿Dónde vive Ada?"')['status']=='supported'
        print('PASS: full dashboard HTTP, multilingual load, speech, evidence, corpus, calculation, help, persistence, original objects')
    finally:p.terminate();p.wait(timeout=20)
