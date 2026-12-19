"""One scalar character stream; uniform causal delay encoding; original temporal Lab.
No command/operand/result segmentation during education, no parser, no compiler.
During examination a fixed clock alternates externally arriving characters and
feedback of the first undisclosed sample. No character-specific execution logic.
"""
from pathlib import Path
from itertools import product
import argparse, json, tempfile
import numpy as np
from lab import Lab
from synpre import BipolarOS
ROOT=Path(__file__).parent
NAME='lesson.serial'
SCHEMA=['uniform causal delay: current character, preceding character']

def read_stream(path):
    return Path(path).read_text().removesuffix('\n')

def delay(previous,current):
    return [ord(current),ord(previous)]

def present(lab,raw):
    lab.start(dict(mode='temporal',policy='learn',name=NAME,schema=SCHEMA))
    for pos,(p,c) in enumerate(zip(raw,raw[1:])):
        # Same temporal adapter and causal delay as the sinusoid exercise.
        lab.step(dict(position=pos,a=delay(p,c)),publish=False)

def project(machine,minus):
    q=machine.execute(NAME,minus=minus,hard=True)
    I=machine.instructions[NAME]; support=set(q['support'])
    # The right endpoint is (x[t+2],x[t+1]); project its second coordinate.
    return sorted({chr(int(v[1])) for v,s in zip(I.plus,I.symbols) if s in support})

def run(machine,raw):
    # First input character seeds the serial channel. No semantic type checks.
    source=iter(raw); initial=next(source,None)
    if initial is None:raise ValueError('Provide an initial character')
    channel=[initial]; steps=[]
    for c in source:
        channel.append(c)
        q=project(machine,delay(*channel[-2:]))
        if len(q)!=1:
            return dict(status='ambiguous' if q else 'unsupported',output=None,stream=''.join(channel)+'?',alternatives=q)
        steps.append(dict(context=''.join(channel[-2:]),completion=q[0]));channel.append(q[0])
    return dict(status='complete',output=channel[-1],stream=''.join(channel),steps=steps)

def benchmark():
    ed=ROOT/'education'; a=read_stream(ed/'history_A.txt');b=read_stream(ed/'history_B.txt')
    with tempfile.TemporaryDirectory() as t:
        l=Lab(Path(t)/'a.json');present(l,a);p=ROOT/'educated_serial_machine.json';l.o.save(p)
        m=BipolarOS.load(p);snapshot=m.instructions[NAME].dump()
        # Independent examination oracle. Never used during presentation or execution.
        oracle={'I':lambda x:x,'N':lambda x:1-x,'Z':lambda x:0,'O':lambda x:1}
        def expected(w,x):
            for c in w:x=oracle[c](x)
            return str(x)
        n=0
        for k in range(6):
            for w in product('INZO',repeat=k):
                for x in (0,1):
                    r=run(m,str(x)+''.join(w));assert r['status']=='complete' and r['output']==expected(w,x),(w,x,r);n+=1
        rng=np.random.default_rng(7)
        for _ in range(100):
            w=''.join(rng.choice(list('INZO'),32));x=int(rng.integers(2));assert run(m,str(x)+w)['output']==expected(w,x)
        example=run(m,read_stream(ed/'probe.txt'));unknown=run(m,'0X');assert snapshot==m.instructions[NAME].dump()
        alt=Lab(Path(t)/'b.json');present(alt,b);alternate=run(alt.o,'0NON')
        present(l,b);both=run(l.o,'0NON')
        ext=Lab(Path(t)/'ext.json');present(ext,a);present(ext,read_stream(ed/'extension.txt'));extension=run(ext.o,'0ENE')
        assert example['output']=='0' and alternate['output']=='1' and both['status']=='ambiguous' and unknown['status']=='unsupported' and extension['output']=='1'
        partial={c:project(m,[ord(c),None]) for c in 'INZO'}
        return dict(history_A=a,history_B=b,witnesses=len(snapshot['symbols']),samples=len(a),exhaustive=n,random_long=100,long_length=32,example=example,alternate=alternate,both=both,unknown=unknown,extension=extension,command_only=partial,frozen_relation_unchanged=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',help='single input: initial character followed by raw program');p.add_argument('--education',type=Path,help='optional raw teaching history instead of checkpoint');p.add_argument('--state',default=str(ROOT/'educated_serial_machine.json'));a=p.parse_args()
    if a.input is not None:
        if a.education:
            with tempfile.TemporaryDirectory() as t:
                l=Lab(Path(t)/'state.json');present(l,read_stream(a.education));r=run(l.o,a.input)
        else:r=run(BipolarOS.load(a.state),a.input)
    else:
        r=benchmark();(ROOT/'serial_language_results.json').write_text(json.dumps(r,indent=2))
    print(json.dumps(r,indent=2))
