"""Live Syn²Pre adapter. Original lab, kernel and OS are retained.
All text, sound, image and numeric frames use the existing sensory routes.
The dyad is a named pair of native Instructions in the same persistent OS.
"""
import argparse,json,math,shlex
from pathlib import Path
from lab import Lab, vector
from dyad import ADAPTER, names, tables, valid_name, append, quantize, Probe
from control_language import vec, report
from synpre import BipolarOS
import observations

HELP='''\nSyn²Pre 01 — Boolean dyad (native tables, external set scheduler)
:machine [synpre|syn2pre]           choose architecture for new sensory presentations
:dyad-settings [horizon=N] [rounds=N] [quantum=Q]
    horizon = 1–63 past frames; rounds=0 for convergence; quantum=0 exact
:dyad-status                      acquired dyads and settings
:dyad-learn NAME "TEXT"            new literal Unicode episode (no hidden parsing)
:dyad-query NAME V V ? ...         temporal vector constraints; ? unknown scalar, * unknown vector
:dyad-text NAME "TEXT" MASK         Unicode probe; MASK is comma-separated zero-based indices, - none
:dyad-next NAME "PAST"              causal next Unicode character probe to convergence
:dyad-pair NAME V->V V->? ...      paired-stream constraint chain
:dyad-cycle [N]                    resume the active manual probe (alias :cycle, :step)
:dyad-converge                     run the manual probe to convergence (alias :converge)
:dyad-last                         inspect active manual probe
:inspect dyad.NAME.B1              native sensory witnesses
:inspect dyad.NAME.B2              native symbolic adjacency witnesses (opaque B1 addresses)
:merge PATH                        merge native objects from trusted checkpoint; reject unequal collisions
:script PATH                       execute a trusted UTF-8 colon-command script, stop on first error
Multi-line Human Control executes commands in order (blank lines and # comments ignored).
The manual probe is transient; checkpointing retains acquired B1/B2 tables and settings.
The original curricula and dialogue tools remain native/legacy activities, not dyad education.
Select :machine synpre for the old :raw-* and :serial-* laboratory exercises.
'''

class Syn2Lab(Lab):
    def __init__(self,path,max_witnesses=10000,architecture='syn2pre'):
        self.observation=observations.fresh();self.architecture=architecture;self.settings=dict(horizon=8,rounds=0,quantum=0.);self.probe=None;self.probe_name=None;self.probe_temporal=True
        super().__init__(path,max_witnesses)
    def metadata(self):return dict(architecture=self.architecture,settings=self.settings,observation=self.observation)
    def restore(self,p):
        super().restore(p)
        meta=json.loads(Path(p).read_text()).get('lab',{}).get('syn2pre',{})
        # Old checkpoints carry native objects but no architecture choice.
        a=meta.get('architecture',self.architecture)
        if a not in ('synpre','syn2pre'):raise ValueError('Unknown saved architecture')
        self.observation=meta.get('observation',observations.fresh());self.architecture=a;self.settings=dict(horizon=8,rounds=0,quantum=0.)
        self.settings.update(meta.get('settings',{}));self.validate_settings(self.settings)
        self.probe=None;self.probe_name=None
    @staticmethod
    def validate_settings(s):
        if set(s)!= {'horizon','rounds','quantum'} or not 1<=s['horizon']<=63 or not 0<=s['rounds']<=256 or not math.isfinite(s['quantum']) or not 0<=s['quantum']<=1e12 or int(s['horizon'])!=s['horizon'] or int(s['rounds'])!=s['rounds']:
            raise ValueError('horizon=1–63; rounds=0–256; quantum=0–1e12')
    def dyad_status(self):
        d=[]
        for name,I in self.o.instructions.items():
            if I.provenance.get('adapter')==ADAPTER and I.provenance.get('field')=='B1':
                J=self.o.instructions.get(names(I.provenance['name'])[1]);d.append(dict(name=I.provenance['name'],B1=len(I.symbols),B2=0 if J is None else len(J.symbols),schema=I.provenance['schema'],mode=I.provenance['mode'],quantum=I.provenance['quantum']))
        return dict(architecture=self.architecture,settings=dict(self.settings),memories=d,probe=self.probe_name)
    def status(self):return dict(**super().status(),syn2pre=self.dyad_status(),observation=observations.status(self))
    def start(self,d):
        if self.architecture=='synpre':return super().start(d)
        mode=d['mode'];policy=d['policy'];name=valid_name(d['name']);schema=d['schema']
        if mode not in ('temporal','paired') or policy not in ('learn','frozen','capture'):raise ValueError('Invalid protocol')
        if not isinstance(schema,list) or len(schema)!=(1 if mode=='temporal' else 2) or any(not isinstance(s,str) or len(s)>150 for s in schema):raise ValueError('Invalid sensory schema')
        I,J=tables(self.o,name);s=dict(self.settings);self.validate_settings(s)
        if policy!='capture' and I is not None and (I.provenance['mode']!=mode or I.provenance['schema']!=schema or I.provenance['quantum']!=s['quantum']):raise ValueError('Incompatible dyad schema/mode/quantum; choose fresh name or matching settings')
        if policy=='frozen' and I is None:raise ValueError('Frozen mode needs an educated dyad')
        self.episode=dict(architecture='syn2pre',mode=mode,policy=policy,name=name,schema=schema,position=0,history=[],previous_witness=None,settings=s)
        self.probe=None;self.probe_name=None;self.activity=None;self.event('control',dict(action='start Syn²Pre presentation',mode=mode,policy=policy,name=name,schema=schema));return self.status()
    def step(self,d,*,publish=True):
        ep=self.episode
        if not ep or ep.get('architecture')!='syn2pre':return super().step(d,publish=publish)
        if d['position']!=ep['position']:raise ValueError('Presentation out of sync')
        raw=vector(d['a']);raw_b=vector(d['b']) if ep['mode']=='paired' else None
        cfg=ep['settings'];a=quantize(raw,cfg['quantum']);b=quantize(raw_b,cfg['quantum']) if raw_b is not None else None
        hist=ep['history'];paired=ep['mode']=='paired';policy=ep['policy'];name=ep['name'];I,J=tables(self.o,name)
        if hist:
            prev=hist[-1][0] if paired else hist[-1]
            if len(prev)!=len(a) or paired and len(hist[-1][1])!=len(b):raise ValueError('Input dimension changed within stream')
        x,y=(a,b) if paired else ((hist[-1],a) if hist else (None,None))
        if policy!='capture' and I is not None and (len(a)!=I.minus.shape[1] or (len(b) if paired else len(a))!=I.plus.shape[1]):raise ValueError('Input dimension does not match memory')
        before=self.o.core.ticks;old_count=0 if I is None else len(I.symbols);pred=None;summary=None;observed=None;witness=None;delta='none';b2delta='none'
        if x is not None and policy!='capture':
            if I is not None:
                # Target is deliberately absent. No newly acquired witness is visible to the probe.
                clamps=[(p[0],p[1]) for p in hist[-max(0,cfg['horizon']-1):]] if paired and cfg['horizon']>1 else []
                if paired:clamps.append((a,None))
                else:
                    past=hist[-cfg['horizon']:];clamps=list(zip(past,past[1:]+[None]))
                probe=Probe.observe(self.o.core,I,J,clamps).run(cfg['rounds'])
                observed=tuple(y) in probe.values(-1,'plus');pred=probe.readout();summary=probe.summary(temporal=not paired)
            if policy=='learn':
                n1,n2=names(name);meta=dict(adapter=ADAPTER,name=name,mode=ep['mode'],schema=ep['schema'],quantum=cfg['quantum'])
                witness,delta=append(self.o,n1,I,x,y,self.max_witnesses,dict(**meta,field='B1'))
                prev=ep['previous_witness']
                if prev is not None and witness is not None:
                    _,b2delta=append(self.o,n2,J,[prev],[witness],self.max_witnesses,dict(**meta,field='B2',addresses=n1))
                ep['previous_witness']=witness
        hist.append([a,b] if paired else a);ep['history']=hist[-cfg['horizon']:];ep['position']+=1
        self.activity=dict(name=names(name)[0],dyad_name=name,mode=ep['mode'],policy=policy,position=ep['position'],sensory_a=raw,sensory_b=raw_b,minus=x,center=None,observed_plus=y,prediction=pred,dyad=summary,delta=delta,B2_delta=b2delta,witnessed=witness,target_in_support=observed,ticks=self.o.core.ticks-before,stored_before=old_count)
        if publish:self.event('sensory',dict(position=ep['position'],name=name,a=raw,b=raw_b,delta=delta,work=pred['work'] if pred else 0,active=len(pred['support']) if pred else 0,ticks=self.o.core.ticks-before))
        return self.status() if publish else self.activity
    def manual(self,name,clamps,temporal):
        I,J=tables(self.o,name)
        if I is None:raise ValueError('No B1 for '+name)
        if temporal and I.provenance['mode']!='temporal' or not temporal and I.provenance['mode']!='paired':raise ValueError('Probe must match temporal/paired memory')
        # Same sensory quantum as education, including partial coordinates.
        q=I.provenance['quantum']
        def clamp(v):
            if v is None:return None
            return [None if x is None else quantize([x],q)[0] for x in v]
        self.probe=Probe.observe(self.o.core,I,J,[(clamp(a),clamp(b)) for a,b in clamps]);self.probe_name=name;self.probe_temporal=temporal
        return self.probe.summary(temporal)
    def dyad_command(self,line):
        cmd,*a=shlex.split(line)
        if cmd==':machine':
            if not a:return self.dyad_status()
            if len(a)!=1 or a[0] not in ('synpre','syn2pre'):raise ValueError('Use :machine synpre or :machine syn2pre')
            self.architecture=a[0];self.episode=None;self.activity=None;self.probe=None;self.probe_name=None;return self.dyad_status()
        if cmd==':dyad-settings':
            s=dict(self.settings)
            for v in a:
                k,value=v.split('=',1)
                if k not in s:raise ValueError('Unknown setting '+k)
                s[k]=float(value) if k=='quantum' else int(value)
            self.validate_settings(s);self.settings=s;return self.dyad_status()
        if cmd==':dyad-status' and not a:return self.dyad_status()
        if cmd==':merge' and len(a)==1:
            other=BipolarOS.load(a[0]);conflicts=[n for n,i in other.instructions.items() if n in self.o.instructions and i.dump()!=self.o.instructions[n].dump()]
            if conflicts:raise ValueError('Unequal name collisions; no objects imported: '+', '.join(conflicts[:20]))
            added=[n for n in other.instructions if n not in self.o.instructions]
            for n in added:self.o.install(other.instructions[n])
            return dict(imported=len(added),names=added,identical=len(other.instructions)-len(added),note='Only native instructions imported; source history, pending operations and stats not merged')
        if cmd==':dyad-learn' and len(a)==2:
            if self.architecture!='syn2pre':raise ValueError('Select :machine syn2pre first')
            if not 2<=len(a[1])<=4000:raise ValueError('Supply 2–4000 Unicode characters')
            self.start(dict(mode='temporal',policy='learn',name=a[0],schema=['text/codepoint']))
            for pos,c in enumerate(a[1]):self.step(dict(position=pos,a=[ord(c)]),publish=False)
            self.episode=None;return self.dyad_status()
        if cmd in (':dyad-text',':dyad-next'):
            expected=3 if cmd==':dyad-text' else 2
            if len(a)!=expected:raise ValueError('See :help for Unicode probe syntax')
            I,_=tables(self.o,a[0]);
            if I is None or I.provenance['schema']!=['text/codepoint']:raise ValueError('Use an educated Unicode text dyad')
            values=[[ord(c)] for c in a[1]]
            if cmd==':dyad-next':values.append(None)
            else:
                positions=[] if a[2]=='-' else [int(v) for v in a[2].split(',')]
                if any(not 0<=p<len(values) for p in positions):raise ValueError('Mask outside input')
                for p in positions:values[p]=None
            result=self.manual(a[0],list(zip(values,values[1:])),True)
            if cmd==':dyad-next':self.probe.run();result=self.probe.summary(True)
            result['text_alternatives']=[''.join(chr(int(v[0])) for v in [row]) for row in result['target']['values'] if len(row)==1 and 0<=row[0]<=0x10ffff and int(row[0])==row[0]]
            return result
        if cmd==':dyad-query' and len(a)>=3:
            values=[vec(v) for v in a[1:]];return self.manual(a[0],list(zip(values,values[1:])),True)
        if cmd==':dyad-pair' and len(a)>=2:
            clamps=[]
            for p in a[1:]:
                x,y=p.split('->');clamps.append((vec(x),vec(y)))
            return self.manual(a[0],clamps,False)
        if cmd in (':dyad-cycle',':cycle',':step',':dyad-converge',':converge',':dyad-last'):
            if self.probe is None:raise ValueError('Open a manual probe with :dyad-text or :dyad-query')
            if cmd in (':dyad-cycle',':cycle',':step'):
                if len(a)>1:raise ValueError('Supply at most one round count')
                rounds=int(a[0]) if a else 1
                if not 1<=rounds<=256:raise ValueError('Rounds must be 1–256')
                self.probe.run(rounds)
            elif a:raise ValueError('Command takes no arguments')
            elif cmd in (':dyad-converge',':converge'):self.probe.run()
            return self.probe.summary(self.probe_temporal)
        raise ValueError('Invalid Syn²Pre control; :help')
    def control(self,line):
        # Old native curriculum and object operations are unchanged. Any mutation
        # invalidates a transient probe that holds a reference to a native table.
        self.probe=None;self.probe_name=None
        r=super().control(line)
        if line.strip()==':new':self.observation=observations.fresh();r.update(self.status())
        return r

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--state',default='syn2pre_state.json');p.add_argument('--port',type=int,default=8782);p.add_argument('--architecture',choices=['synpre','syn2pre'],default='syn2pre');p.add_argument('--checkpoint-every',type=int,default=1);p.add_argument('--checkpoint-seconds',type=float,default=300);a=p.parse_args()
    from unified_lab import serve
    serve(Syn2Lab(a.state,architecture=a.architecture),a.port,a.checkpoint_every,a.checkpoint_seconds)
