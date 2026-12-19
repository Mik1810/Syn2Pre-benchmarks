"""LF3 acquisition and resumable scoring for Syn2Pre_Benchmarks_LF3_Ridotto.ipynb."""
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from time import perf_counter
from contextlib import contextmanager
import hashlib, json, threading, psutil
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from tqdm.auto import tqdm
import synpre, observations
from synpre import BipolarOS, field
import sys
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
NEW = ROOT.parent/'engines'/'core3_lf3'
assert Path(synpre.__file__).resolve().parent == NEW/'synpre'
assert Path(observations.__file__).resolve().parent == NEW
OUT = ROOT/'results'/'lf3'
CACHE = OUT/'cache'
PREVIOUS = CACHE  # The older separate cache was removed.
CACHE.mkdir(exist_ok=True,parents=True)
CHECKPOINT_SECONDS = 600
RESUME = True
timings = {}
fingerprint = hashlib.sha256(b'full-v2')
for p in sorted((NEW/'synpre').glob('*.py'))+[NEW/'observations.py']:
    fingerprint.update(p.read_bytes())

def atomic(frame,name):
    tmp = OUT/(name+'.tmp')
    frame.to_csv(tmp,index=False)
    tmp.replace(OUT/(name+'.csv'))

class LF3Audit:
    def __init__(self, root, functions):
        self.methods, self.history, self.tool = {}, {}, None
        for fn in functions:
            code = fn.__code__
            if not Path(code.co_filename).resolve().is_relative_to(root.resolve()):
                raise ImportError(f'Outside LF3: {code.co_filename}')
            module = fn.__module__.split('.')[-1]
            prefix = module+'.' if module in ('plasticity','coupled','unified','observations') else ''
            self.methods[code] = prefix+fn.__qualname__

    def start(self, number):
        self.stop()
        self.number, self.counts = number, Counter()
        monitor = sys.monitoring
        for slot in (3,4,2,1,0,5):
            if monitor.get_tool(slot) is None:
                monitor.use_tool_id(slot, 'LF3 benchmark')
                self.tool = slot
                break
        else:
            raise RuntimeError('No monitoring slot available')
        monitor.register_callback(slot,monitor.events.PY_START,self._record)
        for code in self.methods:
            monitor.set_local_events(slot,code,monitor.events.PY_START)

    def _record(self, code, offset):
        self.counts[self.methods[code]] += 1

    def stop(self):
        if self.tool is not None:
            monitor = sys.monitoring
            for code in self.methods:
                monitor.set_local_events(self.tool,code,0)
            monitor.register_callback(self.tool,monitor.events.PY_START,None)
            monitor.free_tool_id(self.tool)
            self.tool = None

    def finish(self,required):
        self.stop()
        self.history[self.number]=dict(self.counts)
        if self.counts['Core._execute_compat']:
            raise RuntimeError(f'Compatibility path detected in {self.number}')
        required = dict(required)
        required['coupled.execute'] = max(required.get('coupled.execute',0), self.counts['Core.execute'])
        required['coupled.acquire'] = self.counts['Core.acquire_observation']
        for method,minimum in required.items():
            if self.counts[method]<minimum:
                raise RuntimeError(f'Experiment {self.number}: expected at least {minimum} calls to {method}')
        print(f'LF3 · {self.number}',dict(self.counts))

DATA = ROOT/'data/02_digits/mnist'
STEPS = dict(original=(0,0),left1=(0,-1),right1=(0,1),left3=(0,-3),right3=(0,3),
             left5=(0,-5),right5=(0,5),up3=(-3,0),down3=(3,0))

def dataset():
    with np.load(DATA/'mnist.npz') as data:
        return tuple(data[k] for k in ('x_train','y_train','x_test','y_test'))

def move(image,step):
    a,b = STEPS[step]
    return np.pad(image,5)[5-a:33-a,5-b:33-b]

def save_state(path,I,elapsed):
    state = I.dyad_state
    arrays: dict[str, Any] = {k:v for k,v in state.items() if isinstance(v,np.ndarray)}
    meta = dict(state={k:v for k,v in state.items() if k not in arrays},
                provenance=I.provenance,elapsed=elapsed)
    temp = path.with_suffix('.part')
    with temp.open('wb') as f:
        np.savez(f,minus=I.minus,plus=I.plus,mass=I.mass,cost=I.cost,
                 meta=json.dumps(meta,ensure_ascii=True),**arrays)
    temp.replace(path)
    return path.stat().st_size/2**20

def load_state(path):
    with np.load(path,allow_pickle=False) as f:
        meta = json.loads(f['meta'].item())
        state = meta['state']
        for k in ('mean','m2','contrast1','last1','real'): state[k]=f[k]
        mass = f['mass']
        I = synpre.Instruction('task',f['minus'],f['plus'],[f'w{i}' for i in range(len(mass))],
                               mass,f['cost'],meta['provenance'],state)
    return I,meta['elapsed']

@contextmanager
def memory_watch():
    proc = psutil.Process()
    mem = [proc.memory_info().rss/2**20]
    done = threading.Event()
    def sample():
        while not done.wait(.1): mem[0]=max(mem[0],proc.memory_info().rss/2**20)
    worker = threading.Thread(target=sample,daemon=True)
    worker.start()
    try: yield mem
    finally:
        done.set()
        worker.join()
        mem[0]=max(mem[0],proc.memory_info().rss/2**20)

def fit_lf3(X,Y,order,desc,path):
    lab = SimpleNamespace(o=BipolarOS(),max_witnesses=0)
    cfg = dict(left=['r']*X.shape[1],right=['r']*Y.shape[1],order=order)
    I,elapsed,start = None,0.,0
    if RESUME and path.exists():
        I,elapsed = load_state(path)
        lab.o.install(I)
        start = I.dyad_state['events']
        assert I.provenance['schema']==cfg and start<=len(X)
    clock = perf_counter()
    for i in tqdm(range(start,len(X)),initial=start,total=len(X),desc=desc,leave=False,disable=len(X)<500):
        observations.acquire(lab,'task',cfg,I,X[i].tolist()+Y[i].tolist())
        I = lab.o.instructions['task']
        if perf_counter()-clock >= CHECKPOINT_SECONDS:
            elapsed += perf_counter()-clock
            save_state(path,I,elapsed)
            clock = perf_counter()
    elapsed += perf_counter()-clock
    if I is None:
        raise ValueError("LF3 requires at least one training observation")
    s = I.dyad_state
    assert s['version']==5 and s['events']==len(X) and I.mass.sum()==len(X)
    size = save_state(path,I,elapsed) if desc.startswith(('02-mnist','04-','05-','13-')) else np.nan
    return lab.o.core,I,elapsed,size

def lf3(tag,X,Y,Q,stream=None,steps=None,hard=False,vote=False):
    X,Y,Q = (np.asarray(a,float) for a in (X,Y,Q))
    assert X.ndim==Y.ndim==Q.ndim==2 and len(X)==len(Y) and X.shape[1]==Q.shape[1]
    h = fingerprint.copy()
    h.update(str((tag,hard,vote)).encode())
    for a in (X,Y,Q,stream,steps):
        if a is not None:
            b = np.ascontiguousarray(a)
            h.update(str((b.shape,b.dtype)).encode())
            h.update(memoryview(b).cast('B'))
    path = CACHE/(tag+'-'+h.hexdigest()[:20]+'.npz')
    completed = path if path.exists() else PREVIOUS/path.name
    if RESUME and completed.exists():
        with np.load(completed,allow_pickle=False) as f:
            timings[tag] = dict(json.loads(f['meta'].item()),cached=True,origin=str(completed))
            atomic(pd.DataFrame(timings.values()),'timings')
            return f['scores']
    k = X.shape[1]
    with threadpool_limits(limits=1,user_api='blas'), memory_watch() as rss:
        core,I,fit_time,size = fit_lf3(X,Y,k if stream is not None else None,tag,path.with_suffix('.state'))
        scores, used, elapsed = [],0,0.
        partial = path.with_suffix('.queries')
        if vote and RESUME and partial.exists():
            with np.load(partial,allow_pickle=False) as f:
                scores = list(f['scores'])
                elapsed = float(f['elapsed'])
        cursor = len(X)+k
        trained = perf_counter()
        start = len(scores)
        for j in tqdm(range(start,len(Q)),initial=start,total=len(Q),desc=tag+' test',leave=False,disable=len(Q)<500):
            q = Q[j]
            if stream is None:
                r = core.execute(I,minus=q,hard=hard)
            else:
                if steps is None:
                    raise ValueError("Live prediction requires query positions")
                t = int(steps[j])
                assert cursor<=t and np.array_equal(q,stream[t-k:t])
                while cursor<t:
                    target = np.eye(Y.shape[1])[int(stream[cursor])]
                    event = core.observe(I,stream[cursor-k:cursor],target,kind='sequence')
                    core.maintain_actuality(event,commit=True)
                    cursor += 1
                probe = core.observe(I,q,kind='sequence',hard=hard)
                r = core.maintain_actuality(probe,commit=False)
            if r is None:
                raise RuntimeError("LF3 returned no prediction")
            if r['status']=='contradiction':
                assert hard
                scores.append(np.zeros(Y.shape[1]))
                continue
            assert r['temperature_source']=='acquired_psi'
            used += int(r['actuality']['temporal_used'])
            if vote:
                scores.append(field.realize(r['dyad']['b1'],addresses=I.plus[:,0].astype(int),size=10))
                if len(scores)%90==0:
                    elapsed += perf_counter()-trained
                    temp = partial.with_suffix('.writing')
                    with temp.open('wb') as f: np.savez(f,scores=scores,elapsed=elapsed)
                    temp.replace(partial)
                    trained = perf_counter()
            else:
                scores.append(r['plus'])
        elapsed += perf_counter()-trained
    a = np.asarray(scores)
    assert np.isfinite(a).all()
    meta = dict(job=tag,train=len(X),queries=len(Q),resumed_queries=start,B1=len(I.symbols),B2=len(I.dyad_state['population']),
                fit_s=fit_time,peak_RSS_MiB=rss[0],state_MiB=size,ms_per_query=1000*elapsed/len(Q),temporal_hits=used,cached=False)
    tmp = path.with_suffix('.tmp')
    with tmp.open('wb') as f: np.savez_compressed(f,scores=a,meta=json.dumps(meta))
    tmp.replace(path)
    timings[tag] = meta
    atomic(pd.DataFrame(timings.values()),'timings')
    return a
