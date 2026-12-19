"""Domain-independent Unicode delay sensor and native completion readout.
No lexical or grammatical logic. The original Lab.step empirical acquisition
policy is deliberately retained; it is host-side, not a Core learning primitive.
The Human Control language may compile masks and native relational curricula.
"""
from pathlib import Path
import json, shlex

HELP = '''\nRaw stream (no interpretation of sensory characters)
:raw-learn NAME WIDTH FILE      one Unicode stream, uniform causal delay sensor
:raw-check NAME FILE            inspect all consecutive complete boundary pairs
:raw-text NAME "TEXT"            same check, explicit Human Control string
:raw-mask NAME "TEXT" POSITIONS  mask 0-based positions, comma separated; - means none
:raw-next NAME "LEFT"            complete right boundary from exact left boundary
:raw-help
All characters including spaces, punctuation, ? and newlines are sensory values.
The mask is specified separately. Native :load, :compose, :reverse, :quotient
construct relations in Human Control; they never parse sensory text.\n'''

def read_raw(path):
    return Path(path).read_bytes().decode('utf-8')

def encode(s):
    if not isinstance(s,str): raise ValueError('Expected Unicode string')
    return [ord(c) for c in s]

def decode(xs):
    return ''.join(chr(int(x)) for x in xs)

def learn(lab,name,width,text):
    width=int(width); x=encode(text)
    if not 2<=width<=32: raise ValueError('Delay width must be 2–32')
    if not width+2<=len(x)<=4000: raise ValueError('Supply width+2 to 4000 characters per presentation')
    schema=[f'raw Unicode causal delay width={width}, chronological order']
    old=lab.o.instructions.get(name)
    before=len(old.symbols) if old else 0
    lab.start(dict(mode='temporal',policy='learn',name=name,schema=schema))
    missed=0
    for pos in range(len(x)-width+1):
        a=lab.step(dict(position=pos,a=x[pos:pos+width]),publish=False)
        missed+=a['delta'].startswith('capacity reached')
    return dict(name=name,characters=len(x),delay_width=width,temporal_lag=2,
                witnesses_before=before,witnesses_after=len(lab.o.instructions[name].symbols),capacity_misses=missed,
                acquisition='original Lab temporal witness rule')

def check(o,name,text):
    x=encode(text); I=o.instructions[name]; a=I.minus.shape[1]; b=I.plus.shape[1]; width=a+b
    if not width<=len(x)<=4000: raise ValueError(f'Provide {width}–4000 characters; no padding or trimming')
    misses=[]; work=0; total=len(x)-width+1
    for j in range(total):
        r=o.execute(name,minus=x[j:j+a],plus=x[j+a:j+width],hard=True)
        work+=r['work']
        if not r['support']:misses.append(dict(position=j,window=text[j:j+width]))
    return dict(name=name,characters=len(x),window_width=width,windows=total,supported=total-len(misses),unsupported=len(misses),all_supported=not misses,first_unsupported=misses[:30],work=work,
                interpretation='exact support for every tested window, not a proof of grammaticality')

def query(o,name,text,positions=()):
    I=o.instructions[name]; a=I.minus.shape[1]; b=I.plus.shape[1]; x=encode(text)
    if len(x)!=a+b:raise ValueError(f'Provide exactly {a+b} characters (including placeholders)')
    if any(not 0<=p<len(x) for p in positions):raise ValueError('Mask positions outside input')
    for p in positions:x[p]=None
    r=o.execute(name,minus=x[:a],plus=x[a:],hard=True)
    # Readout only: use support and weights already computed by native execute.
    support={json.dumps(s,sort_keys=True):w for s,w in zip(r['support'],r['weights'])}; out={}
    for l,p,s in zip(I.minus,I.plus,I.symbols):
        w=support.get(json.dumps(s,sort_keys=True))
        if w is not None:
            v=decode(l)+decode(p);out[v]=out.get(v,0.)+w
    ordered=sorted(out,key=lambda v:(-out[v],v))
    return dict(name=name,mask_positions=list(positions),support=len(r['support']),distinct_realizations=len(out),status='unsupported' if not out else 'determinate' if len(out)==1 else 'ambiguous',alternatives=[dict(text=v,weight=out[v]) for v in ordered[:100]],work=r['work'])

def next_block(o,name,left):
    I=o.instructions[name];a=I.minus.shape[1];b=I.plus.shape[1]
    if len(left)!=a:raise ValueError(f'Provide exactly {a} characters for left boundary')
    return query(o,name,left+('\x00'*b),range(a,a+b))

def dispatch(lab,line):
    cmd,*a=shlex.split(line)
    if cmd==':raw-help' and not a:return HELP
    if cmd==':raw-learn' and len(a)==3:return learn(lab,a[0],int(a[1]),read_raw(a[2]))
    if cmd==':raw-check' and len(a)==2:return check(lab.o,a[0],read_raw(a[1]))
    if cmd==':raw-text' and len(a)==2:return check(lab.o,a[0],a[1])
    if cmd==':raw-mask' and len(a)==3:return query(lab.o,a[0],a[1],[] if a[2]=='-' else [int(v) for v in a[2].split(',')])
    if cmd==':raw-next' and len(a)==2:return next_block(lab.o,a[0],a[1])
    raise ValueError('Invalid raw control; :raw-help')

def sensory(lab,data):
    # Raw payload is never passed through shlex, control dispatch, or a parser.
    mode=data['mode']; name=data['name']; text=data['text']
    if mode=='learn':return learn(lab,name,data['width'],text)
    if mode=='check':return check(lab.o,name,text)
    if mode=='next':return next_block(lab.o,name,text)
    raise ValueError('Unknown sensory mode')
