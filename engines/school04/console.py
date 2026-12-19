"""External terminal and local browser interface; no Lisp semantics."""
import argparse,json,shlex
from pathlib import Path
from synpre import BipolarOS

def dispatch(o,line):
    if line.startswith(':'):
        cmd,*args=shlex.split(line)
        if cmd==':load':return o.curriculum(json.loads(Path(args[0]).read_text()))
        if cmd==':save':o.save(args[0]);return 'saved'
        if cmd==':restore':
            new=BipolarOS.load(args[0]);o.__dict__.update(new.__dict__);return 'restored'
        if cmd==':status':return o.status()
        if cmd==':help':return ':load curriculum.json | :save state.json | :restore state.json | :status | :quit; otherwise JSON instruction invocation'
        raise ValueError('unknown external command')
    d=json.loads(line);op=d.pop('op','execute')
    if op=='execute':return o.execute(**d)
    if op=='regulate':return o.regulated(**d)
    if op=='feedback':return o.feedback(**d)
    if op in ('compose','quotient','reverse','assimilate','educate'):return getattr(o,op)(**d).dump()
    if op=='study':return o.study(**d)
    if op=='grid':return o.install(o.core.learn_grid(**d)).dump()
    raise ValueError('unknown instruction request')
def main():
    p=argparse.ArgumentParser();p.add_argument('--state');p.add_argument('--curriculum');p.add_argument('--command');p.add_argument('--batch',action='store_true');a=p.parse_args();o=BipolarOS.load(a.state) if a.state and Path(a.state).exists() else BipolarOS()
    if a.curriculum:print(json.dumps(o.curriculum(json.loads(Path(a.curriculum).read_text())),indent=2))
    if a.command:print(json.dumps(dispatch(o,a.command),indent=2))
    if not (a.batch or a.command):
        print('SynPre 2.0 | :help')
        while True:
            try:
                line=input('synpre> ').strip()
                if line==':quit':break
                if line:print(json.dumps(dispatch(o,line),indent=2))
            except (EOFError,KeyboardInterrupt):break
            except Exception as e:print('Error:',e)
    if a.state:o.save(a.state)
if __name__=='__main__':main()
