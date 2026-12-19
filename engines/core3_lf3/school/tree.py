"""Local, declarative extension of the browser experimentation tree."""
import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'experiments'

def read_tree():
    cfg=json.loads((ROOT/'tree.json').read_text(encoding='utf-8'));out=[];seen=set()
    if not isinstance(cfg,list) or len(cfg)>100:raise ValueError('Tree must contain at most 100 entries')
    for e in cfg:
        if set(e)!={'id','title','description','script'} or not all(isinstance(v,str) for v in e.values()):raise ValueError('Tree entries require id, title, description, script strings')
        if not re.fullmatch(r'[A-Za-z0-9_-]+',e['id']) or e['id'] in seen:raise ValueError('Invalid or duplicate experiment id')
        seen.add(e['id']);p=(ROOT/e['script']).resolve()
        if not p.is_relative_to(ROOT.resolve()) or p.suffix!='.syn' or p.stat().st_size>200000:raise ValueError('Script must be a .syn file under school/experiments, at most 200 KB')
        out.append(dict(id=e['id'],title=e['title'],description=e['description'],commands=p.read_text(encoding='utf-8')))
    return out
