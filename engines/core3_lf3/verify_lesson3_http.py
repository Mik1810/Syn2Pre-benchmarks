import json, tempfile, subprocess, sys, socket, time
from pathlib import Path
from urllib.request import urlopen, Request
from verify_lesson3 import exercise
ROOT=Path(__file__).parent
with tempfile.TemporaryDirectory() as t:
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    base=f'http://127.0.0.1:{port}'
    p=subprocess.Popen([sys.executable,'lab.py','--state',str(Path(t)/'browser.json'),'--port',str(port)],cwd=ROOT,stdout=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:version=json.loads(urlopen(base+'/version',timeout=1).read());break
            except OSError:time.sleep(.1)
        else:raise RuntimeError('Server did not start')
        assert 'human control terminal' in urlopen(base).read().decode().lower()
        def call(cmd):return json.loads(urlopen(Request(base+'/control',json.dumps({'line':cmd}).encode(),{'Content-Type':'application/json'})).read())['result']
        r=exercise(call)
        print(json.dumps({'status':'passed','version':version,'objects':r['objects'],'proof_steps':len(r['proof_trace']),'program':r['study']['program']},indent=2))
    finally:p.terminate();p.wait(timeout=10)
