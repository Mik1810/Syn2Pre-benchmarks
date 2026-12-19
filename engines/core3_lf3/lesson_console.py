"""Lesson 2 console extension, operating on the live Lab object.
Only encoding, masking, and serial feedback are supplied here. No instruction semantics.
"""
from pathlib import Path
import shlex, json
from serial_interpreter import NAME, present, run, read_stream
HELP='''\nLesson 1–2: one raw stream
:serial-learn FILE       learn a raw character history (retain previous learning)
:serial-run CHARACTERS   frozen alternating completion of raw characters
:serial-query MASK      four chronological positions, ? = undisclosed; e.g. 0N??
:serial-help            these commands
The first two positions are the past delay vector in chronological order;
the last two are the future delay vector. Use quotes for masks/paths with spaces.
Native commands :inspect lesson.serial, :reverse, :compose, :quotient also work.
'''

def query(o,pattern):
    if len(pattern)!=4: raise ValueError('Mask must be four characters, e.g. 0N??')
    p=[None if c=='?' else ord(c) for c in pattern]
    I=o.instructions[NAME]
    q=o.execute(NAME,minus=p[:2][::-1],plus=p[2:][::-1],hard=True)
    support=set(q['support'])
    rows=[]
    for i,(l,r,w) in enumerate(zip(I.minus,I.plus,I.symbols)):
        if w in support:
            text=''.join(chr(int(x)) for x in [l[1],l[0],r[1],r[0]])
            rows.append(dict(stream=text,mass=float(I.mass[i])))
    alternatives=sorted({a['stream'] for a in rows})
    return dict(mask=pattern,status='unsupported' if not rows else 'determinate' if len(alternatives)==1 else 'ambiguous',alternatives=alternatives,witnesses=len(rows),work=q['work'],rows=rows)

def dispatch(lab,line):
    cmd,*a=shlex.split(line)
    if cmd==':serial-help' and not a:return HELP
    if len(a)!=1:raise ValueError('Supply one file, stream or mask; :serial-help')
    if cmd==':serial-learn':
        raw=read_stream(a[0])
        if len(raw)<4:raise ValueError('Need at least four characters')
        if len(raw)>100000:raise ValueError('Teaching history exceeds 100000 characters')
        if '?' in raw:raise ValueError('? is reserved as mask marker in this teaching interface')
        before=len(lab.o.instructions[NAME].symbols) if NAME in lab.o.instructions else 0
        present(lab,raw)
        return dict(characters=len(raw),memory=NAME,witnesses_before=before,witnesses_after=len(lab.o.instructions[NAME].symbols),acquisition='original temporal adapter')
    if cmd==':serial-run':
        if len(a[0])>10000:raise ValueError('Maximum 10000 characters')
        return run(lab.o,a[0])
    if cmd==':serial-query':return query(lab.o,a[0])
    raise ValueError('Unknown lesson command; :serial-help')
