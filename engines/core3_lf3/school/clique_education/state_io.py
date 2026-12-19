"""Preserve native OS or Developmental 01 envelope on add-on installation."""
import json,os
from pathlib import Path
from synpre import BipolarOS,Instruction

def load_state(path):
    if path is None:return BipolarOS(),None
    d=json.loads(Path(path).read_text());native=d.get('os',d);o=BipolarOS()
    for i in native['instructions']:o.install(Instruction.load(i))
    o.history=native['history'];o.stats=native['stats'];o.pending=native.get('pending');o.core.ticks=native['ticks'];o.core.audit=native['audit']
    return o,d if 'os' in d else None

def save_state(o,path,envelope=None):
    if envelope is None:o.save(path);return
    d=dict(envelope);native=dict(d['os']);native.update(instructions=[i.dump() for i in o.instructions.values()],history=o.history,stats=o.stats,pending=o.pending,ticks=o.core.ticks,audit=o.core.audit);d['os']=native
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(d,allow_nan=False));os.replace(tmp,p)
