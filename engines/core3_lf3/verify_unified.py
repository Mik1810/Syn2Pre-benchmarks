"""HTTP regression: one machine, two presentation modes, pause/restart and education."""
import json, os, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td); source=tmp/'text.txt';source.write_text('abacabadabacaba\n'*2500)
    state=tmp/'state.json'
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    def request(path,d=None,raw=None):
        data=raw if raw is not None else json.dumps(d).encode() if d is not None else None
        req=urllib.request.Request(url+path,data=data,headers={'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)
        except urllib.error.HTTPError as e:raise ValueError(json.load(e)['error']) from e
    def control(line):return request('/control',{'line':line})
    def launch():
        p=subprocess.Popen([sys.executable,'lab.py','--state',str(state),'--port',str(port)],cwd=ROOT,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'},stdout=subprocess.DEVNULL)
        for _ in range(100):
            try:request('/status');return p
            except OSError:time.sleep(.05)
        p.terminate();raise RuntimeError('server not ready')
    def finish(p):p.terminate();p.wait(timeout=30);assert p.returncode==0
    def wait_done():
        end=time.monotonic()+60
        while time.monotonic()<end:
            b=request('/status')['background']
            if b['phase'] not in ('running','stopping'):return b
            time.sleep(.1)
        raise AssertionError('timeout')
    p=launch()
    try:
        control(':load curricula/student_01_all.json'); before={x['name']:x for x in json.loads(state.read_text())['instructions']};assert len(before)==26
        u=request('/upload?name=uploaded.txt',raw=source.read_bytes());assert Path(u['path']).read_bytes()==source.read_bytes()
        d=dict(input=u['path'],name='test_stream',policy='learn',format='text',view_seconds=0,checkpoint_seconds=0,max_witnesses=10000)
        request('/background/start',d)
        time.sleep(.05); initial=request('/status')['background']; live=control(':status')['background'];assert live['position']>=initial['position'];assert live['phase']=='running'
        try:control(':educate bad 0->0')
        except ValueError:pass
        else:raise AssertionError('mutation while running')
        assert control(':inspect fol.and')['result']['name']=='fol.and'
        stop=control(':stop')['background'];assert 0<stop['position']<40000 and stop['position']==stop['checkpoint_position'];assert stop['phase']=='stopped'
        first=json.loads(state.read_text());assert first['unified_stream']['episode']['position']==stop['position'];assert len(first['unified_stream']['episode']['history'])==2
        finish(p);p=launch();assert request('/status')['background']['position']==stop['position'];control(':start');done=wait_done();assert done['phase']=='finished' and done['position']==40000,done
        final=json.loads(state.read_text()); assert all(x=={z['name']:z for z in final['instructions']}[n] for n,x in before.items())
        print('PASS: 40,000 samples; HTTP upload; live inspection; mutation rejected; stop/restart server/resume; 26 educational objects retained',flush=True)
        from lab import Lab
        from unified_lab import Controller
        l=Lab(tmp/'reference.json');l.control(':load curricula/student_01_all.json');c=Controller(l);c.configure(d);c.worker.join(60);assert c.phase=='finished'
        reference=json.loads(l.path.read_text());assert final['instructions']==reference['instructions'];assert final['ticks']==reference['ticks'];assert final['unified_stream']['episode']==reference['unified_stream']['episode'];assert final['unified_stream']['totals']==reference['unified_stream']['totals']
        print('PASS: resumed equals uninterrupted instructions, ticks, temporal history and metrics',flush=True)
        control(':educate fresh 0->0');assert control(':complete fresh minus=0')['result']['plus']==[0.]
        request('/start',dict(mode='paired',policy='learn',name='interactive',schema=['a','b']));request('/step',dict(position=0,a=[0],b=[1]));assert control(':inspect interactive')['result']['plus']==[[1.]]
        print('PASS: stopped console returns to full competence; original interactive endpoint works',flush=True)
    finally:
        if p.poll() is None:finish(p)
