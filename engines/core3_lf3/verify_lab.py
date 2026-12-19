"""Deterministic sensory-adapter smoke tests; no extra packages beyond NumPy."""
from tempfile import TemporaryDirectory
from pathlib import Path
from lab import Lab

def present(lab, seq, policy, name='test', paired=None):
    mode='paired' if paired is not None else 'temporal'
    lab.start(dict(mode=mode,policy=policy,name=name,schema=['text/utf8']*(2 if paired is not None else 1)))
    for i,c in enumerate(seq):
        d=dict(position=i,a=[ord(c)])
        if paired is not None:d['b']=[ord(paired[i])]
        lab.step(d)
    return lab.status()

with TemporaryDirectory() as d:
    p=Path(d)/'state.json';lab=Lab(p);seq='ababbbabbbabba'
    s=present(lab,seq,'capture');assert not s['objects'] and s['ticks']==0
    s=present(lab,seq,'learn');assert len(s['objects'])==1
    expected=set(zip(seq,seq[1:],seq[2:]));assert s['objects'][0]['witnesses']==len(expected)
    assert sum(lab.o.instructions['test'].mass)==len(seq)-2
    before=lab.o.instructions['test'].dump();ticks=s['ticks'];s=present(lab,seq,'frozen');assert lab.o.instructions['test'].dump()==before and s['ticks']-ticks==len(seq)-2
    s=present(lab,'aaa','learn',name='paired',paired='xyx');assert len(lab.o.instructions['paired'].symbols)==2 and sum(lab.o.instructions['paired'].mass)==3
    lab.save();restored=Lab(p);assert restored.o.instructions['test'].dump()==before and restored.o.core.ticks==lab.o.core.ticks
    assert restored.episode is None
    # Raw text cannot run control commands; bytes are just observations.
    s=present(restored,':new','capture');assert len(s['objects'])==2
    restored.control(':new');assert restored.status()['objects']==[] and restored.o.core.ticks==0
    print('PASS: capture, temporal growth, frozen replay, paired channels, checkpoint, literal colon input, newborn')
    print('Sequence:',len(seq),'samples;',len(expected),'distinct triples;',len(seq)-2,'observations')
