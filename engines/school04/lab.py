"""Local sensory instrument for unchanged SynPre 2.0. No learned parser."""
import argparse, json, math, shlex, os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from synpre import BipolarOS
from synpre.core import Instruction
from console import dispatch
from control_language import parse, report, HELP

ROOT=Path(__file__).resolve().parent
MAX_WITNESSES=10000

def vector(x):
    if not isinstance(x,list) or not 1<=len(x)<=512 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e12 for v in x):
        raise ValueError('Expected finite numeric vector, 1–512 coordinates, magnitude <= 1e12')
    return [float(v) for v in x]

def brief(i):
    return dict(name=i.name, witnesses=len(i.symbols), dimensions=[i.minus.shape[1],i.plus.shape[1]], provenance=i.provenance)

class Lab:
    def __init__(self,path, max_witnesses=MAX_WITNESSES):
        if max_witnesses < 0: raise ValueError("max_witnesses must be nonnegative")
        self.max_witnesses=max_witnesses
        self.path=Path(path); self.o=BipolarOS(); self.trace=[]; self.activity=None; self.episode=None; self.serial=0
        if self.path.exists():self.restore(self.path)
    def restore(self,p):
        new=BipolarOS.load(p); d=json.loads(Path(p).read_text()).get('lab',{})
        self.o=new; self.trace=d.get('trace',[]);self.activity=d.get('activity');self.episode=d.get('episode');self.serial=d.get('serial',0)
        # A browser's unsaved stimulus buffer cannot be resumed after restore.
        self.episode=None
    def save(self,p=None,*,stream=None,unified_stream=None):
        p=Path(p or self.path); p.parent.mkdir(parents=True,exist_ok=True)
        d=dict(version='2.0',instructions=[i.dump() for i in self.o.instructions.values()],history=self.o.history,stats=self.o.stats,pending=self.o.pending,ticks=self.o.core.ticks,audit=self.o.core.audit,lab=dict(trace=self.trace,activity=self.activity,serial=self.serial))
        if hasattr(self,'metadata'):d['lab']['syn2pre']=self.metadata()
        if stream is not None:d['stream']=stream
        if unified_stream is not None:d['unified_stream']=unified_stream
        tmp=p.with_name(p.name+'.tmp'); tmp.write_text(json.dumps(d,allow_nan=False)); os.replace(tmp,p)
    def event(self,kind,detail):
        self.serial+=1; e=dict(id=self.serial,kind=kind,**detail);self.trace.append(e);self.trace=self.trace[-200:];return e
    def status(self):
        return dict(objects=[brief(i) for i in self.o.instructions.values()],ticks=self.o.core.ticks,audit=self.o.core.audit,pending=self.o.pending is not None,activity=self.activity,trace=self.trace[-40:],episode=self.episode and {k:v for k,v in self.episode.items() if k!='history'})
    def start(self,d):
        mode=d['mode']; policy=d['policy']; name=d['name']; schema=d['schema']
        if mode not in ('temporal','paired') or policy not in ('capture','learn','frozen'):raise ValueError('Invalid protocol')
        if not isinstance(name,str) or not name or len(name)>100 or name.startswith('@'):raise ValueError('Invalid memory name')
        if not isinstance(schema,list) or len(schema)!=(1 if mode=='temporal' else 2) or any(not isinstance(s,str) or len(s)>150 for s in schema):raise ValueError('Invalid sensory schema')
        old=self.o.instructions.get(name)
        if policy!='capture' and old and (old.provenance.get('adapter')!='empirical-v1' or old.provenance.get('mode')!=mode or old.provenance.get('schema')!=schema):raise ValueError('Memory name already used with a different protocol/encoding; choose a fresh name')
        if policy=='frozen' and not old:raise ValueError('Frozen mode needs a previously acquired sensory memory')
        self.episode=dict(mode=mode,policy=policy,name=name,schema=schema,position=0,history=[])
        self.activity=None;self.event('control',dict(action='start presentation',mode=mode,policy=policy,name=name,schema=schema));return self.status()
    def step(self,d,*,publish=True):
        ep=self.episode
        if not ep or d['position']!=ep['position']:raise ValueError('Presentation out of sync; start again')
        a=vector(d['a']); b=vector(d['b']) if ep['mode']=='paired' else None
        old=self.o.instructions.get(ep['name']); history=ep['history']; mode=ep['mode']; policy=ep['policy']
        if history and len(a)!=len(history[-1]):raise ValueError('Input dimension changed within stream')
        x=y=center=None
        if mode=='paired':x,y=a,b
        elif len(history)>=2:x,center,y=history[-2],history[-1],a
        if x is not None and policy!='capture' and old and (len(x)!=old.minus.shape[1] or len(y)!=old.plus.shape[1]):raise ValueError('Input dimension does not match memory')
        ticks=self.o.core.ticks; prediction=None; delta='none'; witnessed=None; observed=None
        if x is not None:
            if policy!='capture' and old:
                # Target is not supplied to this completion. Use the original kernel.
                prediction=self.o.execute(ep['name'],minus=x,hard=True)
                if prediction['status']!='contradiction':
                    # exact witnessed target membership; expected vector need not itself be a witness
                    support=set(prediction['support'])
                    observed=any(all(u==v for u,v in zip(row,y)) for row,s in zip(old.plus,old.symbols) if s in support)
            if policy=='learn':
                # External empirical acquisition policy: explicit exact tuple identity.
                # Native execution does not implement this growth rule.
                key=json.dumps([x,center,y],separators=(',',':'))
                if old and key in old.symbols:
                    j=old.symbols.index(key);old.mass[j]+=1;delta='mass +1';witnessed=key
                elif old and self.max_witnesses and len(old.symbols)>=self.max_witnesses:delta='capacity reached; no new witness'
                else:
                    m=[] if old is None else old.minus.tolist();p=[] if old is None else old.plus.tolist();s=[] if old is None else list(old.symbols);w=[] if old is None else old.mass.tolist()
                    self.o.install(Instruction(ep['name'],m+[x],p+[y],s+[key],mass=w+[1],provenance=dict(adapter='empirical-v1',mode=mode,schema=ep['schema'],rule='exact temporal triple' if mode=='temporal' else 'exact simultaneous pair')))
                    delta='new witness';witnessed=key
        history.append(a);ep['history']=history[-2:];ep['position']+=1
        self.activity=dict(name=ep['name'],mode=mode,policy=policy,position=ep['position'],sensory_a=a,sensory_b=b,minus=x,center=center,observed_plus=y,prediction=prediction,delta=delta,witnessed=witnessed,target_in_support=observed,ticks=self.o.core.ticks-ticks,stored_before=0 if old is None else len(old.symbols))
        if publish:self.event('sensory',dict(position=ep['position'],name=ep['name'],a=a,b=b,delta=delta,work=prediction['work'] if prediction else 0,active=len(prediction['support']) if prediction else 0,ticks=self.o.core.ticks-ticks))
        return self.status() if publish else self.activity
    def control(self,line):
        if not line.startswith(':'):raise ValueError('Control terminal accepts colon commands only. Use sensory panels for raw input.')
        cmd,args=parse(line); before=self.o.core.ticks
        if cmd==':new':
            self.o=BipolarOS();self.trace=[];self.activity=None;self.episode=None;self.serial=0;result='Newborn created'
        elif cmd==':help':result=HELP
        elif cmd==':status':result=self.o.status()
        elif cmd==':objects':result=[brief(i) for i in self.o.instructions.values()]
        elif cmd==':inspect':result=self.o.instructions[args['name']].dump()
        elif cmd==':save':self.save(args['path']);result='Saved '+args['path']
        elif cmd==':restore':self.restore(args['path']);result='Restored '+args['path']
        elif cmd==':load':result=self.o.curriculum(json.loads(Path(args['path']).read_text()));self.episode=None;self.activity=None
        elif cmd==':complete':
            result=self.o.execute(**args);self.episode=None
            self.activity=dict(name=args['name'],policy='human control',minus=args.get('minus'),observed_plus=args.get('plus'),prediction=result,delta='none',ticks=self.o.core.ticks-before,stored_before=len(self.o.instructions[args['name']].symbols))
        else:
            op=cmd[1:]
            if op=='grid':result=brief(self.o.install(self.o.core.learn_grid(**args)))
            elif op=='regulate':result=self.o.regulated(**args)
            elif op in ('study','feedback'):result=getattr(self.o,op)(**args)
            else:result=brief(getattr(self.o,op)(**args))
            self.episode=None;self.activity=None
        self.event('control',dict(action=line,ticks=self.o.core.ticks-before));return dict(result=result,report=report(result),**self.status())
    def memory(self,name,offset=0):
        i=self.o.instructions[name]; offset=max(0,int(offset));end=min(offset+100,len(i.symbols));return dict(**brief(i),offset=offset,rows=[dict(index=j,minus=i.minus[j].tolist(),symbol=i.symbols[j],plus=i.plus[j].tolist(),mass=float(i.mass[j]),cost=float(i.cost[j])) for j in range(offset,end)])

def serve(lab,port,checkpoint_every=1,checkpoint_seconds=300):
    import time
    last_save=time.monotonic(); steps=0
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def reply(self,obj,status=200,html=False):
            body=(obj if html else json.dumps(obj,allow_nan=False)).encode();self.send_response(status);self.send_header('Content-Type','text/html; charset=utf-8' if html else 'application/json');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
        def do_GET(self):
            from urllib.parse import urlparse,parse_qs
            u=urlparse(self.path);q=parse_qs(u.query)
            try:
                if u.path=='/':self.reply((ROOT/'lab.html').read_text(),html=True)
                elif u.path=='/status':self.reply(lab.status())
                elif u.path=='/version':self.reply({'interface':'Audio UI 1.1','core':'2.0','directory':str(ROOT)})
                elif u.path=='/memory':self.reply(lab.memory(q['name'][0],q.get('offset',['0'])[0]))
                else:self.reply({'error':'not found'},404)
            except Exception as e:self.reply({'error':str(e)},400)
        def do_POST(self):
            nonlocal last_save, steps
            if self.headers.get('Host') not in (f'127.0.0.1:{port}',f'localhost:{port}') or (self.headers.get('Origin') and self.headers['Origin']!='http://'+self.headers['Host']):self.reply({'error':'origin rejected'},403);return
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=2_000_000:raise ValueError('Invalid request size')
                d=json.loads(self.rfile.read(n));f={'/start':lab.start,'/step':lab.step,'/control':lambda d:lab.control(d['line'])}.get(self.path)
                if not f:raise ValueError('Unknown endpoint')
                r=f(d)
                steps+=self.path=="/step"
                if self.path!="/step" or (checkpoint_every and steps>=checkpoint_every) or (checkpoint_seconds and time.monotonic()-last_save>=checkpoint_seconds):
                    lab.save();last_save=time.monotonic();steps=0
                self.reply(r)
            except Exception as e:self.reply({'error':str(e)},400)
    server=HTTPServer(('127.0.0.1',port),Handler);print(f'SynPre sensory laboratory: http://127.0.0.1:{port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:lab.save();server.server_close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--state',default='lab_state.json');p.add_argument('--port',type=int,default=8773);p.add_argument('--checkpoint-every',type=int,default=1);p.add_argument('--checkpoint-seconds',type=float,default=300);a=p.parse_args();
    if a.checkpoint_every<0 or a.checkpoint_seconds<0 or not math.isfinite(a.checkpoint_seconds):p.error('checkpoint intervals must be nonnegative')
    from unified_lab import serve as unified_serve
    unified_serve(Lab(a.state),a.port,a.checkpoint_every,a.checkpoint_seconds)
