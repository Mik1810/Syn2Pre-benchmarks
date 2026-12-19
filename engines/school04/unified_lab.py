"""One server-owned machine; interactive requests and background presentations.
Background snapshots are published at independent intervals. The kernel is unchanged.
"""
import copy, itertools, json, math, os, shlex, signal, threading, time, uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from control_language import parse, report, HELP
import observations

EXTRA = '\nBackground execution\n:start       start configured stream or resume stopped stream\n:stop        stop at a sample boundary and checkpoint\n:status      live summary and background position\n:save PATH   checkpoint current machine (including resumable stream)\nWhile running: status, objects, inspect, help, save, stop, observation status and read-only extension status/help commands.\nAfter stopping, other commands are enabled; a modifying command abandons the paused presentation, but retains acquired objects unless explicitly reset/restored.\n'
READONLY={':status',':objects',':inspect',':help'}

class Controller:
    def __init__(self, lab):
        self.lab=lab; self.lock=threading.RLock(); self.stop_event=threading.Event(); self.worker=None
        self.cfg=None; self.phase='idle'; self.error=None; self.cpos=0; self.totals=self.zero(); self.elapsed=0.; self.cached=None; self.started=0.; self.origin=0
        self.max_default=lab.max_witnesses
        if lab.path.exists(): self.restore_stream(lab.path)
    @staticmethod
    def zero(): return dict(queries=0,hits=0,work=0,new_witnesses=0,repeats=0,capacity_misses=0)
    def restore_stream(self,path):
        s=json.loads(Path(path).read_text()).get('unified_stream')
        if s:
            self.cfg=s['config']; self.lab.episode=s['episode']; self.totals=s['totals']; self.elapsed=s['elapsed']; self.cpos=self.lab.episode['position']; self.phase='finished' if s['phase']=='finished' else 'stopped'; self.lab.max_witnesses=self.cfg['max_witnesses']
    def forget(self):
        self.cfg=None; self.phase='idle'; self.error=None; self.cpos=0; self.elapsed=0.; self.totals=self.zero(); self.cached=None; self.lab.max_witnesses=self.max_default
    def active(self): return self.phase in ('running','stopping')
    def position(self): return self.lab.episode['position'] if self.cfg and self.lab.episode else 0
    def duration(self): return self.elapsed+(time.monotonic()-self.started if self.started else 0.)
    def info(self):
        return dict(phase=self.phase,error=self.error,position=self.position(),checkpoint_position=self.cpos,elapsed_seconds=round(self.duration(),3),rate=round((self.position()-self.origin)/max(time.monotonic()-self.started,1e-6),2) if self.started else 0,config=self.cfg,metrics=dict(self.totals))
    def snapshot(self):
        # Do not publish an unbounded support vector; keep the exact support size.
        s=self.lab.status(); a=s.get('activity')
        if a:
            a=dict(a); p=a.get('prediction')
            if p:
                p=dict(p); p['support_size']=len(p['support']); p['support']=p['support'][:12]; a['prediction']=p
            s['activity']=a
        s['background']=self.info(); return copy.deepcopy(s)
    def status(self,live=False):
        with self.lock:
            if self.active() and self.cached is not None and not live:
                return self.cached
            return self.snapshot()
    def checkpoint(self,path=None):
        from stream_run import identity
        if self.cfg:
            if [identity(x['path']) for x in self.cfg['inputs']]!=self.cfg['inputs']: raise ValueError('Input changed; cannot checkpoint this stream')
            stream=dict(config=self.cfg,episode=self.lab.episode,totals=self.totals,elapsed=self.duration(),phase=self.phase)
        else: stream=None
        self.lab.save(path,unified_stream=stream)
        if path is None or Path(path).resolve()==self.lab.path.resolve(): self.cpos=self.position()
    def configure(self,d):
        from stream_run import ALL_FORMATS, FORMATS, KINDS, identity, audio_schema
        with self.lock:
            if self.active(): raise ValueError('Stop the current stream first')
            fmt=d.get('format','text'); fmt2=d.get('paired_format') or fmt
            if fmt not in ALL_FORMATS or fmt2 not in ALL_FORMATS: raise ValueError('Unsupported stream format')
            ids=[identity(d['input'])]+([identity(d['paired'])] if d.get('paired') else [])
            formats=[fmt]+([fmt2] if len(ids)==2 else [])
            audio=dict(rate=int(d.get('rate',16000)),nfft=int(d.get('nfft',512)),hop_ms=float(d.get('hop_ms',10)),bands=int(d.get('bands',40)),stride=int(d.get('stride',128)))
            if not (1000<=audio['rate']<=192000 and audio['nfft'] in (256,512) and 0<audio['hop_ms']<=60000 and 1<=audio['bands']<=256 and audio['stride']>0): raise ValueError('Invalid audio options')
            v=float(d.get('view_seconds',10)); c=float(d.get('checkpoint_seconds',300)); cap=int(d.get('max_witnesses',10000)); limit=int(d.get('limit',0))
            if not all(math.isfinite(x) and x>=0 for x in (v,c,cap,limit)): raise ValueError('Invalid intervals or limits')
            protocol=dict(mode='paired' if len(ids)==2 else 'temporal',policy=d.get('policy','learn'),name=d.get('name','stream'),schema=[audio_schema(f,**audio) if f in KINDS else FORMATS[f] for f in formats])
            # Lab.start validates all compatibility before changing the episode.
            self.lab.start(protocol); self.forget(); self.cfg=dict(inputs=ids,formats=formats,audio=audio,protocol=protocol,view_seconds=v,checkpoint_seconds=c,max_witnesses=cap,limit=limit); self.lab.max_witnesses=cap; self.phase='stopped'
            self.checkpoint(); return self.start()
    def start(self):
        from stream_run import identity
        with self.lock:
            if self.active(): return self.status(True)
            if not self.cfg or not self.lab.episode: raise ValueError('Configure a background stream first')
            if self.phase=='finished': raise ValueError('Stream finished; configure a new presentation to repeat it')
            if self.phase=='error': raise ValueError('Failed stream: configure a new presentation or restore last checkpoint')
            if [identity(x['path']) for x in self.cfg['inputs']]!=self.cfg['inputs']: raise ValueError('Input changed since checkpoint')
            if self.cfg['limit'] and self.position()>=self.cfg['limit']: raise ValueError('Configured sample limit already reached')
            self.stop_event.clear(); self.phase='running'; self.error=None; self.origin=self.position(); self.started=time.monotonic(); self.cached=self.snapshot()
            self.worker=threading.Thread(target=self.run,name='SynPre-stream',daemon=True); self.worker.start(); return self.cached
    def stop(self):
        with self.lock:
            if self.active(): self.phase='stopping'; self.stop_event.set()
            w=self.worker
        if w and w.is_alive(): w.join()
        return self.status(True)
    def run(self):
        from stream_run import samples
        cfg=self.cfg; src=[]; last_v=last_c=time.monotonic(); missing=object(); final='stopped'; error=None
        try:
            src=[samples(x['path'],f,cfg['audio']) for x,f in zip(cfg['inputs'],cfg['formats'])]
            stream=itertools.zip_longest(*src,fillvalue=missing) if len(src)==2 else ((x,None) for x in src[0])
            for _ in range(self.origin):
                if self.stop_event.is_set():break
                next(stream)
            while not self.stop_event.is_set():
                if cfg['limit'] and self.position()>=cfg['limit']: final='limit'; break
                try:x,y=next(stream)
                except StopIteration:final='finished'; break
                if x is missing or y is missing: raise ValueError('Paired streams have unequal sample counts')
                with self.lock:
                    if self.stop_event.is_set(): break
                    now=time.monotonic(); publish=bool(cfg['view_seconds'] and now-last_v>=cfg['view_seconds']); d=dict(position=self.position(),a=x)
                    if len(src)==2:d['b']=y
                    self.lab.step(d,publish=False); a=self.lab.activity; p=a['prediction']; t=self.totals
                    if p is not None:t['queries']+=1;t['hits']+=int(a['target_in_support'] is True);t['work']+=p['work']
                    k={'new witness':'new_witnesses','mass +1':'repeats','capacity reached; no new witness':'capacity_misses'}.get(a['delta'])
                    if k:t[k]+=1
                    if cfg['checkpoint_seconds'] and now-last_c>=cfg['checkpoint_seconds']:self.checkpoint();last_c=time.monotonic()
                    if publish:
                        self.lab.event('sensory',dict(position=self.position(),name=cfg['protocol']['name'],a=x,b=y,delta=a['delta'],work=p['work'] if p else 0,active=len(p['support']) if p else 0,ticks=a['ticks'])); self.cached=self.snapshot();last_v=time.monotonic()
                if self.position()%64==0:time.sleep(0)
        except Exception as e:final='error';error=str(e)
        finally:
            for s in src:s.close()
            with self.lock:
                self.elapsed=self.duration();self.started=0.;self.phase=final;self.error=error
                if final!='error':
                    try:self.checkpoint()
                    except Exception as e:self.phase='error';self.error=str(e)
                self.cached=self.snapshot()
    def raw_sensory(self,data):
        from raw_stream import sensory
        with self.lock:
            if self.active():raise ValueError('Stop background execution before raw sensory activity')
            if getattr(self.lab,'architecture','synpre')=='syn2pre':raise ValueError('Legacy raw panel requires :machine synpre; use the main Input Stream for Syn²Pre')
            before=self.lab.o.core.ticks
            result=sensory(self.lab,data)
            self.lab.episode=None;self.lab.activity=None;self.forget()
            self.lab.event('sensory',dict(action='raw '+data['mode'],name=data['name'],ticks=self.lab.o.core.ticks-before));self.checkpoint()
            return dict(result=result,report=report(result),**self.status(True))
    def text_probe(self,data):
        from dyad import tables
        with self.lock:
            if not hasattr(self.lab,'manual'):raise ValueError('This server has no Syn²Pre adapter')
            if self.active():raise ValueError('Stop current sensory stream before probing')
            name=data['name'];text=data['text'];I,_=tables(self.lab.o,name)
            if I is None or I.provenance['schema']!=['text/codepoint']:raise ValueError('Select an educated Unicode dyad')
            if not isinstance(text,str) or not 1<=len(text)<=64:raise ValueError('Supply 1–64 Unicode characters, maximum 63 if appending a target')
            values=[[ord(c)] for c in text]
            mask=data.get('mask',[])
            if any(type(i)!=int or not 0<=i<len(values) for i in mask):raise ValueError('Mask positions outside text')
            for i in mask:values[i]=None
            if data.get('next',True):values.append(None)
            self.lab.manual(name,list(zip(values,values[1:])),True)
            if data.get('converge',True):self.lab.probe.run()
            result=self.lab.probe.summary(True)
            result['text_alternatives']=[chr(int(v[0])) for v in result['target']['values'] if len(v)==1 and 0<=v[0]<=0x10ffff and int(v[0])==v[0]]
            self.checkpoint();return dict(result=result,report=report(result),**self.status(True))
    def control(self,line):
        if not isinstance(line,str) or len(line)>200000:raise ValueError('Control input must be text, maximum 200000 characters')
        lines=[(i,x.strip()) for i,x in enumerate(line.splitlines(),1) if x.strip() and not x.lstrip().startswith('#')]
        if not lines:return dict(result='No commands',report='No commands',**self.status(True))
        is_script=lines[0][1].split()[0]==':script'
        if is_script:
            if len(lines)!=1:raise ValueError(':script PATH must be submitted alone')
            args=shlex.split(lines[0][1]);
            if len(args)!=2:raise ValueError('Use :script PATH')
            if self.active():raise ValueError('Stop current stream before running a script')
            p=Path(args[1]);
            if p.stat().st_size>200000:raise ValueError('Script exceeds 200000 bytes')
            lines=[(i,x.strip()) for i,x in enumerate(p.read_text(encoding='utf-8').splitlines(),1) if x.strip() and not x.lstrip().startswith('#')]
        if len(lines)==1 and not is_script:return self._single_control(lines[0][1])
        if len(lines)>2000:raise ValueError('Maximum 2000 commands per script')
        # Serial execution, no transaction rollback: report exact stopping line.
        results=[];error=None
        for number,cmd in lines:
            try:
                if shlex.split(cmd)[0]==':script':raise ValueError('Nested scripts are not permitted')
                if cmd.startswith(':start'):raise ValueError('Background starts are separate commands, not script operations')
                r=self._single_control(cmd)
                if isinstance(r['result'],dict) and r['result'].get('status')=='failed':raise ValueError(str(r['result'].get('error')))
                results.append(dict(line=number,command=cmd,result=r['result']))
            except Exception as e:error=dict(line=number,command=cmd,message=str(e));break
        result=dict(status='failed' if error else 'completed',completed=len(results),error=error,results=results)
        return dict(result=result,report=observations.human_report(result),**self.status(True))
    def _single_control(self,line):
        cmd=shlex.split(line)[0] if line.strip() else ''
        if hasattr(self.lab,'observation') and cmd==':educate' and len(shlex.split(line))==2:
            if self.active():raise ValueError('Stop current stream before education')
            p=observations.education_path(shlex.split(line)[1])
            # Education is a normal trusted script, with the same parser and error reporting.
            if getattr(self,'_education_running',False):raise ValueError('Nested education files are not permitted')
            self._education_running=True
            try:return self.control(':script '+shlex.quote(str(p)))
            finally:self._education_running=False
        if cmd in (':start',':stop'):
            if len(shlex.split(line))!=1: raise ValueError(cmd+' takes no arguments')
            s=self.start() if cmd==':start' else self.stop(); result=s['background']; return dict(result=result,report=report(result),**s)
        with self.lock:
            if hasattr(self.lab,'observation') and (cmd in observations.COMMANDS or not cmd.startswith(':')):
                if self.active() and cmd!=':observation':raise ValueError('Stop current stream before observation input')
                readonly=cmd in (':observation',':test')
                try:
                    result=observations.dispatch(self.lab,line) if cmd.startswith(':') else observations.observe(self.lab,line)
                finally:
                    # Even on a file error, preceding observations are effective and checkpointed.
                    if not readonly:
                        self.lab.episode=None;self.lab.activity=None;self.lab.probe=None;self.lab.probe_name=None;self.forget();self.checkpoint()
                return dict(result=result,report=report(result) if cmd==':observation' else observations.human_report(result),**self.status(True))
            if hasattr(self.lab,'dyad_command') and cmd.startswith(':school-'):
                from school.bench import dispatch
                readonly=cmd in (':school-help',':school-bench',':school-path',':school-search',':school-clique-solve')
                if self.active() and cmd!=':school-help':raise ValueError('Stop current stream before starting a student experiment')
                before=self.lab.o.core.ticks
                result=dispatch(self.lab,line)
                if not readonly:
                    self.lab.episode=None;self.lab.activity=None;self.forget()
                    self.lab.event('control',dict(action=cmd,ticks=self.lab.o.core.ticks-before));self.checkpoint()
                return dict(result=result,report=report(result),**self.status(True))
            if hasattr(self.lab,'dyad_command') and (cmd.startswith(':dyad-') or cmd in (':machine',':merge',':cycle',':step',':converge')):
                args=shlex.split(line);readonly=cmd in (':dyad-status',':dyad-last') or cmd in (':machine',':dyad-settings') and len(args)==1
                if self.active() and not readonly:raise ValueError('Stop background execution before modifying or probing the dyad')
                result=self.lab.dyad_command(line)
                if not readonly:
                    if cmd in (':machine',':dyad-settings',':dyad-learn',':merge'):
                        self.lab.episode=None;self.forget()
                    self.lab.event('control',dict(action=cmd,ticks=0));self.checkpoint()
                return dict(result=result,report=report(result),**self.status(True))
            if cmd.startswith((':serial-',':raw-')):
                if getattr(self.lab,'architecture','synpre')=='syn2pre' and cmd not in (':raw-help',':serial-help'):raise ValueError('Legacy raw/serial curricula require :machine synpre')
                if cmd.startswith(':raw-'):from raw_stream import dispatch
                else:from lesson_console import dispatch
                readonly=cmd in (':serial-help',':raw-help')
                if self.active() and not readonly:raise ValueError('Stop background execution before serial activity')
                before=self.lab.o.core.ticks
                result=dispatch(self.lab,line)
                if not readonly:
                    self.lab.episode=None;self.lab.activity=None;self.forget()
                    self.lab.event('control',dict(action=line,ticks=self.lab.o.core.ticks-before));self.checkpoint()
                return dict(result=result,report=report(result),**self.status(True))
            if cmd.startswith((':ling-',':rec-',':ml-',':ac-')):
                if cmd.startswith(':ac-'):from assimilation import dispatch
                elif cmd.startswith(':ml-'):from multilingual import dispatch
                elif cmd.startswith(':rec-'):from recursive_linguistic import dispatch
                else:from linguistic import dispatch
                readonly=cmd in (':ling-help',':ling-status',':rec-help',':rec-status',':ml-help',':ml-status',':ac-help',':ac-status')
                if self.active() and not readonly:
                    raise ValueError('Stop background execution before linguistic computation')
                before=self.lab.o.core.ticks
                result=dispatch(self.lab.o,line)
                if not readonly:
                    self.lab.episode=None;self.lab.activity=None;self.forget()
                    self.lab.event('control',dict(action=cmd,ticks=self.lab.o.core.ticks-before));self.checkpoint()
                return dict(result=result,report=report(result),**self.status(True))
            cmd,args=parse(line)
            if self.active() and cmd not in READONLY|{':save'}:raise ValueError('Stop background execution before modifying or executing objects')
            if cmd==':status':result=dict(self.lab.o.status(),background=self.info())
            elif cmd==':help':
                from linguistic import HELP as LING_HELP
                from recursive_linguistic import HELP as REC_HELP
                from multilingual import HELP as ML_HELP
                from assimilation import HELP as AC_HELP
                from lesson_console import HELP as LESSON_HELP
                from raw_stream import HELP as RAW_HELP
                result=HELP+EXTRA+LING_HELP+REC_HELP+ML_HELP+AC_HELP+LESSON_HELP+RAW_HELP
                if hasattr(self.lab,'dyad_command'):
                    from syn2lab import HELP as DYAD_HELP
                    from school.bench import SCHOOL_HELP
                    from school.custom import HELP as CUSTOM_HELP
                    result+=observations.HELP+DYAD_HELP+SCHOOL_HELP+CUSTOM_HELP
            elif cmd==':objects':result=self.lab.status()['objects']
            elif cmd==':inspect':result=self.lab.o.instructions[args['name']].dump()
            elif cmd==':save':self.checkpoint(args['path']);result='Saved '+args['path']
            elif cmd==':restore':
                self.lab.restore(args['path']);self.forget();self.restore_stream(args['path']);self.checkpoint();result='Restored '+args['path']
            else:
                r=self.lab.control(line); self.forget();self.checkpoint();return dict(**r,background=self.info())
            return dict(result=result,report=report(result),**self.status(True))

def serve(lab,port,checkpoint_every=1,checkpoint_seconds=300):
    ctl=Controller(lab); root=Path(__file__).resolve().parent; uploads=lab.path.resolve().parent/'stream_inputs';last_save=time.monotonic();steps=0
    class Handler(BaseHTTPRequestHandler):
        # A browser can open a speculative connection before sending a request.
        timeout = 30
        def log_message(self,*a):pass
        def reply(self,obj,status=200,html=False):
            body=(obj if html else json.dumps(obj,allow_nan=False)).encode();self.send_response(status);self.send_header('Content-Type','text/html; charset=utf-8' if html else 'application/json');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
        def local(self):return self.headers.get('Host') in (f'127.0.0.1:{port}',f'localhost:{port}') and (not self.headers.get('Origin') or self.headers['Origin']=='http://'+self.headers['Host'])
        def do_GET(self):
            u=urlparse(self.path);q=parse_qs(u.query)
            try:
                if u.path=='/':self.reply((root/('simple_console.html' if hasattr(lab,'dyad_command') else 'lab.html')).read_text(),html=True)
                elif u.path=='/advanced':self.reply((root/'syn2pre.html').read_text(),html=True)
                elif u.path=='/lab':self.reply((root/'lab.html').read_text(),html=True)
                elif u.path=='/school':self.reply((root/'school'/'guide.html').read_text(),html=True)
                elif u.path=='/school/tree':
                    from school.tree import read_tree
                    self.reply(read_tree())
                elif u.path=='/school/manual':self.reply((root/'school'/'manual.html').read_text(encoding='utf-8'),html=True)
                elif u.path=='/school/manual.pdf':
                    body=(root/'TECHNICAL_MANUAL.pdf').read_bytes();self.send_response(200);self.send_header('Content-Type','application/pdf');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
                elif u.path=='/status':self.reply(ctl.status(q.get('live')==['1']))
                elif u.path=='/version':self.reply(dict(interface='Syn²Pre School 04 · CoreISA 0.1 · Observation Console' if hasattr(lab,'dyad_command') else 'Unified Stream UI 1.3 — Lesson 3 console + Raw Language 01',core='2.0 / CoreISA 0.1',directory=str(root),author='Pasquale Caianiello',affiliation='DISIM, University of L’Aquila',documentation_edition='2026-12-04 AB',ai_assisted=True))
                elif u.path=='/memory':
                    with ctl.lock:m=lab.memory(q['name'][0],q.get('offset',['0'])[0])
                    self.reply(m)
                else:self.reply({'error':'not found'},404)
            except Exception as e:self.reply({'error':str(e)},400)
        def do_POST(self):
            nonlocal last_save,steps
            if not self.local():self.reply({'error':'origin rejected'},403);return
            try:
                n=int(self.headers.get('Content-Length','0'));u=urlparse(self.path)
                if u.path=='/upload':
                    if not n>0:raise ValueError('Empty file or missing Content-Length')
                    name=Path(parse_qs(u.query).get('name',['input'])[0]).name;uploads.mkdir(parents=True,exist_ok=True);p=uploads/(uuid.uuid4().hex+'_'+name);tmp=p.with_suffix(p.suffix+'.part')
                    try:
                        with tmp.open('wb') as f:
                            while n:
                                b=self.rfile.read(min(n,1024*1024))
                                if not b:raise ValueError('Incomplete upload')
                                f.write(b);n-=len(b)
                        os.replace(tmp,p)
                    finally:tmp.unlink(missing_ok=True)
                    self.reply(dict(path=str(p)));return
                if not 0<n<=2_000_000:raise ValueError('Invalid request size')
                d=json.loads(self.rfile.read(n))
                if u.path=='/background/start':r=ctl.configure(d)
                elif u.path=='/background/resume':r=ctl.start()
                elif u.path=='/background/stop':r=ctl.stop()
                elif u.path=='/control':r=ctl.control(d['line'])
                elif u.path=='/raw-stream':r=ctl.raw_sensory(d)
                elif u.path=='/dyad/probe':r=ctl.text_probe(d)
                else:
                    with ctl.lock:
                        if ctl.active():raise ValueError('Stop background execution before interactive presentation')
                        if u.path=='/start':r=lab.start(d);ctl.forget()
                        elif u.path=='/step':
                            if ctl.cfg:raise ValueError('Start an interactive presentation first')
                            r=lab.step(d);steps+=1
                        else:raise ValueError('Unknown endpoint')
                        if u.path=='/start' or (checkpoint_every and steps>=checkpoint_every) or (checkpoint_seconds and time.monotonic()-last_save>=checkpoint_seconds):ctl.checkpoint();last_save=time.monotonic();steps=0
                        r=dict(**r,background=ctl.info())
                self.reply(r)
            except Exception as e:self.reply({'error':str(e)},400)
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler); print(f'SynPre unified dashboard: http://127.0.0.1:{port}',flush=True)
    def terminate(*_):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,terminate)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        ctl.stop()
        if ctl.phase!='error':ctl.checkpoint()
        server.server_close()
