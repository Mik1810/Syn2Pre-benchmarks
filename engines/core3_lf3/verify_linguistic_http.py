"""Exercise the dashboard's actual control endpoint and persistence in a fresh state."""
import json, os, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
    state=Path(td)/'state.json'
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    p=subprocess.Popen([sys.executable,'lab.py','--state',str(state),'--port',str(port)],cwd=ROOT,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'},stdout=subprocess.DEVNULL)
    def get(path):
        with urllib.request.urlopen(url+path,timeout=10) as r:return r.read()
    def control(line):
        d=json.dumps({'line':line}).encode();r=urllib.request.Request(url+'/control',data=d,headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(r,timeout=20) as res:return json.load(res)['result']
    try:
        for _ in range(100):
            try:get('/status');break
            except OSError:time.sleep(.05)
        else:raise RuntimeError('server did not start')
        assert 'Linguistic Lab' in json.loads(get('/version'))['interface']
        assert b'id="lingSay"' in get('/') and b'id="cmd"' in get('/') and b'id="bgStart"' in get('/')
        control(':load curricula/student_01_all.json');before={x['name']:x for x in json.loads(state.read_text())['instructions']}
        control(':ling-load curricula/ling/02_grounding.json')
        assert control(':ling-say "Cara likes cocoa."')['learned_fact']
        assert control(':ling-say "Who likes cocoa?"')['reply']=='Cara likes cocoa.'
        # A plain utterance containing a colon command is only data.
        assert control(':ling-say ":new"')['status']=='unknown language'
        control(":ling-pair 'What'\"'\"'s up?' 'Hello.'")
        assert control(":ling-say 'What'\"'\"'s up?'")['reply']=='Hello.'
        assert 'Linguistic education' in control(':help')
        after={x['name']:x for x in json.loads(state.read_text())['instructions']}
        assert all(after[k]==v for k,v in before.items())
        assert len(after['ling.episodes']['symbols'])==4
        print('PASS: HTTP dashboard, natural utterances and quoted apostrophe, same control endpoint, native persistence and educational retention')
    finally:
        p.terminate();p.wait(timeout=20)
