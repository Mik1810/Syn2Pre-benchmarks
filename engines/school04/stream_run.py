#!/usr/bin/env python3
"""Headless sequential sensory presentation with sampled observation and restartable checkpoints."""
import argparse, itertools, json, os, signal, sys, time, fcntl, math
from pathlib import Path
from lab import Lab, vector

FORMATS={'text':'text/codepoint','bytes':'text/utf8','onehot':'text/onehot','numeric':'numeric/rows','jsonl':'numeric/rows','rgb':'image/rgb/64x64/row-major/box/0-255','pythia-token':'text/pythia-70m/step143000/token-id','pythia-embedding':'text/pythia-70m/step143000/static-embedding'}
from stream_audio import KINDS, audio_samples, schema as audio_schema
ALL_FORMATS=tuple(FORMATS)+KINDS
def samples(path,fmt,audio):
    if fmt=='rgb':
        from PIL import Image
        with Image.open(path) as img:
            if img.width*img.height>25000000:raise ValueError('Image exceeds 25 megapixels')
            im=img.convert('RGB').resize((64,64),Image.Resampling.BOX)
            for pix in im.getdata():yield list(pix)
        return
    if fmt in ('pythia-token','pythia-embedding'):
        from linguistic_sensor import frames
        yield from frames(path,fmt);return
    if fmt in KINDS:
        yield from audio_samples(path,fmt,**audio);return
    if fmt in ('bytes','onehot'):
        with open(path,'rb') as f:
            while block:=f.read(65536):
                for b in block:
                    yield [b] if fmt=='bytes' else [int(i==b) for i in range(256)]
    elif fmt=='text':
        with open(path,encoding='utf-8',newline='') as f:
            while block:=f.read(65536):
                for c in block:yield [ord(c)]
    else:
        import re
        with open(path,encoding='utf-8') as f:
            for i,line in enumerate(f,1):
                line=line.strip()
                if not line:continue
                try:
                    if fmt=='numeric' and re.search(r'^[,;]|[,;]$|[,;]\s*[,;]',line):raise ValueError('Missing numeric coordinate')
                    v=json.loads(line) if fmt=='jsonl' else [float(x) for x in re.split(r'[\s,;]+',line)]
                    yield vector(v if isinstance(v,list) else [v])
                except Exception as e:raise ValueError(f'{path}:{i}: {e}') from e

def identity(path):
    p=Path(path).resolve();s=p.stat()
    if not p.is_file():raise ValueError('Input must be a regular file (for restartable runs)')
    return dict(path=str(p),size=s.st_size,mtime_ns=s.st_mtime_ns)

def atomic(p,d):
    tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(d,allow_nan=False),encoding='utf-8');os.replace(tmp,p)

def compact_activity(a):
    if not a:return None
    a={k:v for k,v in a.items() if k not in ('prediction','witnessed')};return a

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input');p.add_argument('--format',choices=ALL_FORMATS,default='text');p.add_argument('--schema',help='Override schema only for exactly equivalent encodings')
    p.add_argument('--rate',type=int,default=16000);p.add_argument('--nfft',type=int,choices=[256,512],default=512);p.add_argument('--hop-ms',type=float,default=10);p.add_argument('--bands',type=int,default=40);p.add_argument('--stride',type=int,default=128);
    p.add_argument('--paired');p.add_argument('--paired-format',choices=ALL_FORMATS);p.add_argument('--paired-schema');p.add_argument('--name',default='stream');p.add_argument('--policy',choices=['capture','learn','frozen'],default='learn')
    p.add_argument('--run-dir',required=True);p.add_argument('--from-state');p.add_argument('--curriculum',action='append',default=[]);p.add_argument('--resume',action='store_true');p.add_argument('--max-witnesses',type=int,default=10000,help='0 removes acquisition cap (memory can grow without bound)')
    p.add_argument('--view-every',type=int,default=0);p.add_argument('--view-seconds',type=float,default=10);p.add_argument('--checkpoint-every',type=int,default=0);p.add_argument('--checkpoint-seconds',type=float,default=300);p.add_argument('--limit',type=int,default=0,help='Optional total sample stop, 0 means EOF');p.add_argument('--quiet',action='store_true')
    a=p.parse_args()
    if any(v<0 or not math.isfinite(v) for v in (a.max_witnesses,a.view_every,a.view_seconds,a.checkpoint_every,a.checkpoint_seconds,a.limit)):p.error('Intervals and limits must be finite and nonnegative')
    if a.resume and (a.from_state or a.curriculum):p.error('Resume cannot load a different starting state or curriculum')
    if not a.paired and (a.paired_schema or a.paired_format):p.error('Paired options require --paired')
    run=Path(a.run_dir).resolve();run.mkdir(parents=True,exist_ok=True);lock=(run/'run.lock').open('a');
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:p.error('Another runner owns this run directory')
    state=run/'state.json';progress=run/'progress.json'
    fmt2=a.paired_format or a.format; ids=[identity(a.input)]+([identity(a.paired)] if a.paired else [])
    audio=dict(rate=a.rate,nfft=a.nfft,hop_ms=a.hop_ms,bands=a.bands,stride=a.stride)
    audio_used=a.format in KINDS or (a.paired and fmt2 in KINDS)
    if audio_used and (not 1000<=a.rate<=192000 or not math.isfinite(a.hop_ms) or a.hop_ms<=0 or not 1<=a.bands<=256 or a.stride<=0):p.error('Invalid audio options')
    def get_schema(fmt):return audio_schema(fmt,**audio) if fmt in KINDS else FORMATS[fmt]
    schemas=[a.schema or get_schema(a.format)]+([a.paired_schema or get_schema(fmt2)] if a.paired else [])
    protocol=dict(mode='paired' if a.paired else 'temporal',policy=a.policy,name=a.name,schema=schemas)
    config=dict(inputs=ids,formats=[a.format]+([fmt2] if a.paired else []),protocol=protocol,max_witnesses=a.max_witnesses)
    if audio_used:config['audio']=audio
    totals=dict(queries=0,hits=0,work=0,new_witnesses=0,repeats=0,capacity_misses=0)
    if a.resume:
        if not state.exists():p.error('No checkpoint to resume')
        saved=json.loads(state.read_text()).get('stream');
        if not saved or saved['config']!=config:p.error('Checkpoint input/protocol differs; use same files, encodings, name, policy and cap')
        machine=Lab(state,max_witnesses=a.max_witnesses);machine.episode=saved['episode'];totals=saved['totals'];
        if machine.episode is None:p.error('Checkpoint has no stream episode')
        offset=machine.episode['position'];elapsed_before=saved['elapsed']
    else:
        if state.exists() or progress.exists():p.error('Run directory already contains a run; use --resume or a new directory')
        if a.from_state and not Path(a.from_state).is_file():p.error('Starting state does not exist')
        machine=Lab(a.from_state or state,max_witnesses=a.max_witnesses);machine.path=state
        for f in a.curriculum:machine.o.curriculum(json.loads(Path(f).read_text()))
        machine.start(protocol);offset=0;elapsed_before=0
    if a.limit and a.limit<offset:p.error('Limit is below saved sample position')
    stop=False
    def stop_handler(*_):
        nonlocal stop;stop=True
    signal.signal(signal.SIGINT,stop_handler);signal.signal(signal.SIGTERM,stop_handler)
    start=time.monotonic();last_view=last_cp=start;vpos=cpos=offset;pos=offset;last_prediction=None;started_at=time.time()
    def elapsed():return elapsed_before+time.monotonic()-start
    def checkpoint():
        nonlocal last_cp,cpos
        if [identity(a.input)]+([identity(a.paired)] if a.paired else [])!=ids:raise ValueError('Source file changed during run; checkpoint refused')
        machine.save(state,stream=dict(config=config,episode=machine.episode,totals=totals,elapsed=elapsed()));last_cp=time.monotonic();cpos=pos
    def snapshot(status,error=None):
        nonlocal last_view,vpos
        activity=compact_activity(machine.activity); pred=machine.activity and machine.activity.get('prediction')
        if activity is not None and pred is not None:
            activity['prediction']={k:pred.get(k) for k in ('status','minus','plus','energy','work','selected')};activity['prediction']['support_size']=len(pred['support']);activity['prediction']['support_preview']=pred['support'][:8]
        obj=machine.o.instructions.get(a.name)
        d=dict(status=status,error=error,position=pos,checkpoint_position=cpos,elapsed_seconds=round(elapsed(),3),session_rate=round((pos-offset)/max(time.monotonic()-start,1e-9),2),updated_at=time.time(),started_at=started_at,config=config,objects=len(machine.o.instructions),witnesses=len(obj.symbols) if obj else 0,ticks=machine.o.core.ticks,audit=machine.o.core.audit,metrics=totals,activity=activity,trace=machine.trace[-12:])
        atomic(progress,d);last_view=time.monotonic();vpos=pos
        if not a.quiet:print(f"{status}: {pos:,} samples; {d['witnesses']:,} witnesses; {d['session_rate']:.1f} samples/s; checkpoint {cpos:,}",flush=True)
    def due(n,sec,prev,tprev):return bool((n and pos-prev>=n) or (sec and time.monotonic()-tprev>=sec))
    sources=[]
    try:
        if not a.resume:checkpoint()
        snapshot('running')
        first=samples(a.input,a.format,audio);sources.append(first);missing=object()
        if a.paired:sources.append(samples(a.paired,fmt2,audio))
        stream=itertools.zip_longest(*sources,fillvalue=missing) if a.paired else ((x,None) for x in first)
        stream=itertools.islice(stream,offset,None)
        # Check limit before reading the next element. Source position is in delivered objects, not bytes.
        while not stop and (not a.limit or pos<a.limit):
            try:x,y=next(stream)
            except StopIteration:break
            if x is missing or y is missing:raise ValueError('Paired streams have unequal sample counts')
            publish=bool((a.view_every and pos+1-vpos>=a.view_every) or (a.view_seconds and time.monotonic()-last_view>=a.view_seconds))
            d=dict(position=pos,a=x)
            if a.paired:d['b']=y
            machine.step(d,publish=publish);pos+=1;activity=machine.activity;pred=activity['prediction']
            if pred is not None:
                totals['queries']+=1;totals['hits']+=int(activity['target_in_support'] is True);totals['work']+=pred['work']
            delta=activity['delta'];key={'new witness':'new_witnesses','mass +1':'repeats','capacity reached; no new witness':'capacity_misses'}.get(delta)
            if key:totals[key]+=1
            if due(a.checkpoint_every,a.checkpoint_seconds,cpos,last_cp):checkpoint()
            if publish or due(a.view_every,a.view_seconds,vpos,last_view):snapshot('running')
        checkpoint();snapshot('stopped' if stop else 'limit' if a.limit and pos>=a.limit else 'finished')
    except Exception as e:
        snapshot('error',str(e));print(f'Run failed: {e}; last saved position {cpos}',file=sys.stderr);return 1
    finally:
        for source in sources:source.close()
        lock.close()
    return 0
if __name__=='__main__':sys.exit(main())
