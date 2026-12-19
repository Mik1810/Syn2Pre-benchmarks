"""Syn²Pre 01 verification: native equivalence, causality, persistence and real HTTP.
Run from the release directory. Uses temporary state and files, never user checkpoints.
"""
import argparse, copy, hashlib, json, os, random, shutil, socket, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
import numpy as np
from syn2lab import Syn2Lab
from dyad import names, tables, Probe
from unified_lab import Controller
from synpre.core import Core
from synpre.os import BipolarOS
ROOT=Path(__file__).resolve().parent
PASS=[]
def check(label):
    PASS.append(label);print('PASS:',label,flush=True)
def throws(f):
    try:f()
    except (ValueError, KeyError, OSError):return
    raise AssertionError('Expected rejection')
def fingerprint(o):return json.dumps([i.dump() for i in o.instructions.values()],sort_keys=True)
def episode(a,b,n=12):
    v=[a,b]
    for _ in range(n-2):v.append((v[-2]+v[-1])%5)
    return v

def teach(lab,name,frames,mode='temporal',policy='learn',schema=None):
    lab.start(dict(name=name,mode=mode,policy=policy,schema=schema or (['numeric/rows'] if mode=='temporal' else ['numeric/rows','numeric/rows'])))
    for k,x in enumerate(frames):
        d=dict(position=k,a=x if mode=='temporal' else x[0]);
        if mode=='paired':d['b']=x[1]
        lab.step(d,publish=False)

def native_and_causal(tmp):
    lab=Syn2Lab(tmp/'direct.json')
    for a in range(5):
        for b in range(5):teach(lab,'recurrence',[[x] for x in episode(a,b)])
    I,J=tables(lab.o,'recurrence');assert len(I.symbols)==len(J.symbols)==25
    assert I.symbols==list(range(25));assert J.symbols==list(range(25))
    # Native B2 observation of each address agrees with sparse incidence projection.
    for k in I.symbols:
        l=lab.o.core.execute(J,minus=[k],hard=True,tolerance=0)['support'];r=lab.o.core.execute(J,plus=[k],hard=True,tolerance=0)['support']
        assert set(l)=={i for i,x in enumerate(J.minus[:,0]) if x==k};assert set(r)=={i for i,x in enumerate(J.plus[:,0]) if x==k}
    check('25 B1 witnesses, 25 B2 witnesses; 50 exact native B2 incidence checks')
    # Independent exhaustive enumeration of all allowed recurrence paths.
    allseq=[episode(a,b) for a in range(5) for b in range(5)];rng=random.Random(23)
    old=fingerprint(lab.o)
    for _ in range(100):
        seq=rng.choice(allseq);clamped=[x if k in (0,1,7) else None for k,x in enumerate(seq)]
        known=[[x] if x is not None else None for x in clamped];p=Probe.observe(lab.o.core,I,J,list(zip(known,known[1:]))).run()
        compatible=[s for s in allseq if all(c is None or c==v for c,v in zip(clamped,s))]
        assert p.converged and p.temporal_values()==[{(float(s[k]),) for s in compatible} for k in range(12)]
        assert all(t['B1']>=u['B1'] and t['B2']>=u['B2'] for t,u in zip(p.trace,p.trace[1:]))
    assert fingerprint(lab.o)==old;check('100 independent masked-chain checks equal exhaustive reference; monotone supports; no frozen acquisition')
    # Causal prediction must not depend on the target actually presented at the next step.
    teach(lab,'recurrence',[[1],[2],[3],[0],[3]],policy='frozen');ep=copy.deepcopy(lab.episode)
    lab.step(dict(position=5,a=[3]),publish=False);p=copy.deepcopy(lab.activity['prediction']);v=lab.activity['target_in_support'];assert v is True
    lab.episode=copy.deepcopy(ep);lab.step(dict(position=5,a=[4]),publish=False);assert lab.activity['prediction']==p and lab.activity['target_in_support'] is False
    assert fingerprint(lab.o)==old;check('causal readout invariant to disclosed target; frozen native objects unchanged')
    # A contradiction is explicit and cannot produce a target through a later cycle.
    bad=Probe.observe(lab.o.core,I,J,[([1],[2]),([2],[4])]).run();assert bad.contradiction and not bad.values(-1,'plus')
    check('incompatible symbolic transition produces explicit empty support')
    # Boundaries between training episodes may not create B2 links.
    teach(lab,'episodic',[[1],[2]]);teach(lab,'episodic',[[2],[3]]);assert tables(lab.o,'episodic')[1] is None
    teach(lab,'episodic',[[1],[2],[3]]);assert len(tables(lab.o,'episodic')[1].symbols)==1;check('B2 never learns artificial transitions across presentations')
    # Quantized vector stream and paired stream learn in same native OS.
    lab.settings['quantum']=.1;teach(lab,'vectors',[[.04,1.02],[.21,2.01],[.04,1.02],[.21,2.01]])
    A,B=tables(lab.o,'vectors');assert A.minus.shape==(2,2) and len(B.symbols)==2
    lab.settings['quantum']=0.;teach(lab,'pairs',[([0,1],[9]),([1,0],[8]),([0,1],[9]),([1,0],[8])],mode='paired')
    P,Q=tables(lab.o,'pairs');assert P.minus.shape==(2,2) and P.plus.shape==(2,1) and len(Q.symbols)==2
    check('quantized vector and aligned paired sensory acquisitions')
    # Persist/restore the two fields and their settings, verify stable addresses.
    lab.save();before=fingerprint(lab.o);other=Syn2Lab(lab.path);assert fingerprint(other.o)==before and other.settings==lab.settings and other.architecture=='syn2pre'
    check('atomic checkpoint round trip preserves all tables, addresses and settings')
    # Existing educational state imported into the same OS, then a legacy native curriculum.
    c=Controller(other);r=c.control(':merge education_library/educated_132.json')['result'];assert r['imported']==132
    before=fingerprint(other.o);assert c.control(':merge education_library/educated_132.json')['result']['imported']==0;assert fingerprint(other.o)==before
    c.control(':machine synpre');c.control(':educate test.identity 0->0 1->1');assert c.control(':complete test.identity minus=1')['result']['plus']==[1.]
    c.control(':machine syn2pre');assert tables(other.o,'recurrence')[1] is not None
    check('132 recovered native educational objects imported; idempotent merge; original native operations and mode switching')
    # A failing script stops without silently executing its trailing command.
    r=c.control(':educate script.first 0->0\n:does-not-exist\n:educate script.last 0->0')['result'];assert r['status']=='failed' and r['completed']==1 and r['error']['line']==2 and 'script.last' not in other.o.instructions
    check('multiline control stops on first error and reports exact line')
    p=tmp/'safe.syn';p.write_text('# trusted example\n:educate script.file 0->0\n:inspect script.file\n')
    assert c.control(':script '+str(p))['result']['completed']==2;check('trusted control script loaded from a file')

def http_tests(tmp,with_audio=True):
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}';state=tmp/'http.json'
    def request(path,d=None,raw=None):
        data=raw if raw is not None else json.dumps(d).encode() if d is not None else None
        try:
            with urlopen(Request(url+path,data=data,headers={'Content-Type':'application/json'}),timeout=30) as r:
                return r.read().decode() if path in ('/','/lab','/advanced') else json.load(r)
        except HTTPError as e:raise ValueError(json.load(e)['error']) from e
    def launch():
        p=subprocess.Popen([sys.executable,'syn2lab.py','--state',str(state),'--port',str(port)],cwd=ROOT,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'},stdout=subprocess.DEVNULL)
        for _ in range(100):
            try:request('/status');return p
            except OSError:time.sleep(.05)
        p.terminate();raise RuntimeError('server did not start')
    def finish(p):p.terminate();p.wait(timeout=30);assert p.returncode==0
    def cmd(line):return request('/control',{'line':line})['result']
    def wait_done():
        for _ in range(600):
            b=request('/status')['background']
            if b['phase'] not in ('running','stopping'):return b
            time.sleep(.05)
        raise AssertionError('background timed out')
    def present(path,name,fmt='text',**kw):
        request('/background/start',dict(input=str(path),name=name,format=fmt,policy='learn',view_seconds=0,checkpoint_seconds=0,max_witnesses=1000,**kw))
        b=wait_done();assert b['phase'] in ('finished','limit'),b;return b
    p=launch()
    try:
        assert 'Input Stream' in request('/advanced') and 'Human Control' in request('/') and 'rawPanel' in request('/lab')
        assert 'School 04' in request('/version')['interface'];check('real HTTP routes serve compact and full multichannel interfaces')
        # Browser control API with a literal colon stream, real uploaded file, no command parsing.
        source=':new?\n:new?\n:new?\n';u=request('/upload?name=literal.txt',raw=source.encode());assert present(u['path'],'literal')['position']==len(source)
        s=cmd(':dyad-status');assert s['architecture']=='syn2pre' and any(x['name']=='literal' for x in s['memories'])
        v=request('/dyad/probe',dict(name='literal',text=':new',next=True,converge=True))['result'];assert v['target']['count']==1 and v['text_alternatives']==['?']
        assert cmd(':inspect dyad.literal.B2')['symbols'];check('literal :new, ?, newline and HTTP upload learned as sensory data; next-character probe works')
        # Run exact recurrence educational script through actual HTTP console; query manually.
        # Do not let verification write the shipped checkpoints.
        demo=(ROOT/'examples/dyad/recurrence.syn').read_text();demo='\n'.join(x for x in demo.splitlines() if not x.startswith(':save '))
        assert cmd(demo)['status']=='completed';r=cmd(':dyad-text recurrence "12........." 2,3,4,5,6,7,8,9,10');assert not r['converged'];r=cmd(':converge');assert r['converged'] and r['target']['values']==[[52.0]]
        check('browser command batch, manual internal cycle and convergence on learned recurrence')
        # Real background media transducers, with short caps and equal frame alignment.
        n=present(ROOT/'examples/dyad/numeric.csv','numbers','numeric');assert n['position']==100
        b=present(ROOT/'examples/dyad/numeric.csv','aligned','numeric',paired=str(ROOT/'examples/dyad/numeric.csv'),paired_format='numeric');assert b['position']==100
        b=present(ROOT/'examples/dyad/garden.png','image','rgb',limit=30)
        # Limit terminates before EOF; allow explicit limit state in separate call below if needed.
        assert b['position']==30
        check('numeric rows, paired streams, RGB image background transducers')
        if with_audio and shutil.which('ffmpeg'):
            for fmt in ('waveform','fft','logmel','cochlear'):
                b=present(ROOT/'examples/dyad/tone.wav','audio_'+fmt,fmt);assert b['position']>1
            check('actual WAV transduction through all four audio filters')
        else:print('SKIP: FFmpeg audio verification (not installed)',flush=True)
        # Old raw curriculum is still executable in original mode on the same live server.
        cmd(':machine synpre');r=request('/raw-stream',dict(mode='learn',name='legacy.delay4',width=4,text='abacabadabacabad'))['result'];assert r['witnesses_after']>0
        cmd(':machine syn2pre');assert cmd(':inspect dyad.literal.B1')['symbols']
        check('legacy raw sensor and native memory retained while changing architecture')
        finish(p);p=launch();assert cmd(':dyad-status')['architecture']=='syn2pre';assert cmd(':inspect dyad.literal.B2')['symbols'];assert cmd(':inspect legacy.delay4')['symbols'];check('real HTTP server restart restores both architecture families in one state')
    finally:
        if p.poll() is None:finish(p)

# Extra restart verification; keeps tests bounded and uses the same server Controller.
def background_and_resume(tmp):
    src=tmp/'resume.txt';src.write_text('abacabad'*1000)
    path=tmp/'resume.json';l=Syn2Lab(path);l.settings['horizon']=3;c=Controller(l)
    d=dict(input=str(src),format='text',name='resume',policy='learn',view_seconds=0,checkpoint_seconds=0,max_witnesses=1000)
    c.configure(d);time.sleep(.1);c.stop();assert c.phase=='stopped' and 0<c.position()<8000;pos=c.position();check('background stream stopped at a sample boundary and checkpointed')
    old=Syn2Lab(path);r=Controller(old);assert r.position()==pos;r.start();r.worker.join(60);assert r.phase=='finished' and r.position()==8000
    ref=Syn2Lab(tmp/'uninterrupted.json');ref.settings['horizon']=3;cr=Controller(ref);cr.configure(d);cr.worker.join(60);assert cr.phase=='finished';assert fingerprint(old.o)==fingerprint(ref.o) and r.totals==cr.totals and old.o.core.ticks==ref.o.core.ticks
    check('restored background stream equals uninterrupted run: objects, native ticks and metrics')

def main():
    p=argparse.ArgumentParser();p.add_argument('--skip-http',action='store_true');p.add_argument('--skip-resume',action='store_true');p.add_argument('--out',default=None);a=p.parse_args()
    hashes={n:hashlib.sha256((ROOT/'synpre'/n).read_bytes()).hexdigest() for n in ('core.py','os.py','primitives.py')}
    assert hashes=={'core.py':'cf8fe8e0a75b701633c192ea75f70fe7bd7cf3c6bc583cb7089bd96263e6c108','os.py':'5a4b1404e6e49a790c7cedce6e35b502f748eff7ad66653c7c1dcea2a6bbfdf8','primitives.py':'fb23b4074830c522d1971f9cc69545e903ee146e1456346d312c808588d8fcb5'};check('CoreISA kernel and unchanged OS SHA-256 verified')
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);native_and_causal(tmp)
        if not a.skip_http:http_tests(tmp)
        if not a.skip_resume:background_and_resume(tmp)
    result=dict(status='passed',checks=PASS,kernel_sha256=hashes,python=sys.version,numpy=np.__version__,skipped_http=a.skip_http,skipped_resume=a.skip_resume)
    if a.out:Path(a.out).write_text(json.dumps(result,indent=2))
    print(f'{len(PASS)} verification groups passed.')
if __name__=='__main__':main()
