"""Bipolar OS: symbolic names and real-valued evidence over core instructions.
Python provides scheduling, I/O and bounded enumeration, not a second language interpreter.
"""
import json, hashlib, os
from pathlib import Path
import numpy as np
from .core import Core, Instruction

class BipolarOS:
    def __init__(self):
        self.core=Core();self.instructions={};self.history=[];self.stats={};self.pending=None
    def install(self,I):
        if I.name.startswith('@'):raise ValueError('reserved instruction name')
        self.instructions[I.name]=I;return I
    def educate(self,name,examples):
        # Witness names are merely addresses, both endpoint realizations supplied by examples.
        return self.install(Instruction(name,[x[0] for x in examples],[x[1] for x in examples],[f'w{i}' for i in range(len(examples))],provenance={'education':'paired examples'}))
    def execute(self,name,minus=None,plus=None,**kw):return self.core.execute(self.instructions[name],minus,plus,**kw)
    def compose(self,a,b,name):return self.install(self.core.compose(self.instructions[a],self.instructions[b],name))
    def quotient(self,a,name):return self.install(self.core.quotient(self.instructions[a],name))
    def reverse(self,a,name):return self.install(self.core.reverse(self.instructions[a],name))
    def assimilate(self,a,name,**kw):return self.install(self.core.assimilate(self.instructions[a],name,**kw))
    def signature(self,I):
        # Conservative exact quotient of finite coupling tables, including multiplicity/cost.
        Q=self.core.quotient(I,'@canonical'); rows=sorted(tuple(row) for row in np.c_[Q.Y,Q.cost,Q.mass]);return (Q.minus.shape[1],Q.plus.shape[1],tuple(rows))
    def score(self,I,examples):
        errors=[]
        for x,y in examples:
            r=self.core.execute(I,x,None,hard=True)
            if r['status']=='contradiction':errors.append(1e6)
            else:errors.append(float(np.mean((np.asarray(r['plus'])-np.asarray(y))**2)))
        return float(np.mean(errors))
    def study(self,name,primitives,train,validation,*,depth=4,budget=512,patience=2,penalty=1e-5):
        """Breadth-first recursive generation. Candidate behaviors are quotiented;
        train scores drive nominations; validation decides retention. No test access.
        """
        if not train or not validation or depth<1 or budget<1 or patience<1:raise ValueError('empty education or invalid budget')
        frontier=[];seen=set();examined=0;rounds=[];best=None;stale=0
        for p in primitives:
            I=self.instructions[p];sig=self.signature(I)
            if sig not in seen:seen.add(sig);frontier.append((I,[p]))
        for d in range(1,depth+1):
            candidates=frontier[:max(0,budget-examined)]
            if not candidates:break
            scores=[self.score(I,train) for I,_ in candidates];examined+=len(candidates)
            # Nominate with the same bipolar core used for ordinary completion.
            k=self.core.choose(list(range(len(candidates))),scores,[len(p) for _,p in candidates],penalty)
            I,p=candidates[k]; val=self.score(I,validation); objective=val+penalty*len(p)
            accept=best is None or self.core.choose(['retain','accept'],[best[0],objective])=='accept'
            if accept:best=(objective,I,p,scores[k],val);stale=0
            else:stale+=1
            rounds.append(dict(depth=d,examined=len(candidates),nominee=p,train=scores[k],validation=val,accepted=accept,distinct=len(seen)))
            if stale>=patience or examined>=budget or (best and best[4]<1e-12 and best[3]<1e-12):break
            nxt=[]
            for I,p in candidates:
                for q in primitives:
                    try:J=self.core.compose(I,self.instructions[q],'>'.join(p+[q]))
                    except ValueError:continue
                    sig=self.signature(J)
                    if sig not in seen:seen.add(sig);nxt.append((J,p+[q]))
                    if len(nxt)>=budget:break
                if len(nxt)>=budget:break
            frontier=nxt
        if best is None:raise ValueError('no candidates')
        _,I,p,tr,va=best; J=self.core.quotient(I,name);J.provenance.update({'acquired_program':p,'train_loss':tr,'validation_loss':va}); self.install(J)
        status='satisfied' if max(tr,va)<1e-12 else 'bored' if stale>=patience else 'budget_or_frontier'
        report=dict(name=name,status=status,program=p,examined=examined,distinct=len(seen),rounds=rounds,train_loss=tr,validation_loss=va);self.history.append(report);return report
    def regulated(self,name,minus,plus,weight=.05,explore=True):
        if self.pending is not None:raise ValueError('give feedback before another regulated episode')
        I=self.instructions[name];bits=I.provenance.get('bits')
        if not bits:raise ValueError('regulation expects binary-grid instruction')
        a=self.core.execute(I,minus,plus,mode='direct'); n=sum(v is not None for v in (minus or [])+(plus or [])); key=f'{name}:{n}:{int(np.floor(np.log1p(a["energy"]/max(n,1))*4))}'
        modes=['direct','one','four','exact']; cost=np.array([0,bits,4*bits,2**bits],float); s=self.stats.setdefault(key,{'sum':[0.]*4,'n':[0]*4}); sums=np.array(s['sum']); counts=np.array(s['n']); prior=(sums+2)/(counts+2); bonus=.7*np.sqrt(np.log(2+counts.sum())/(counts+1)) if explore else 0
        k=self.core.choose(list(range(4)),prior-bonus,cost/(2**bits),weight); mode=modes[k]
        r=a if k==0 else self.core.execute(I,minus,plus,mode='exact' if k==3 else 'local',sweeps=1 if k==1 else 4)
        self.pending=dict(key=key,index=k,minus=minus,plus=plus,result=r);return dict(mode=mode,result=r,work=1+(0 if k==0 else r['work']),situation=key)
    def feedback(self,minus,plus):
        if self.pending is None:raise ValueError('no pending episode')
        p=self.pending; target=np.r_[minus,plus].astype(float); I=self.instructions[p['key'].rsplit(':',2)[0]]; m=np.array([v is None for v in (p['minus'] if p['minus'] is not None else [None]*I.minus.shape[1])+(p['plus'] if p['plus'] is not None else [None]*I.plus.shape[1])]); pred=np.r_[p['result']['minus'],p['result']['plus']];
        if not m.any():raise ValueError('no unobserved coordinates to score')
        loss=float(np.mean((target[m]-pred[m])**2)); s=self.stats[p['key']];i=p['index'];s['sum'][i]+=loss;s['n'][i]+=1;self.pending=None;return loss
    def save(self,path):
        d=dict(version='2.0',instructions=[I.dump() for I in self.instructions.values()],history=self.history,stats=self.stats,pending=self.pending,ticks=self.core.ticks,audit=self.core.audit); path=Path(path);path.parent.mkdir(parents=True,exist_ok=True); tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(d,indent=2,allow_nan=False));os.replace(tmp,path)
    @classmethod
    def load(cls,path):
        d=json.loads(Path(path).read_text());o=cls();[o.install(Instruction.load(i)) for i in d['instructions']];o.history=d['history'];o.stats=d['stats'];o.pending=d.get('pending');o.core.ticks=d['ticks'];o.core.audit=d['audit'];return o
    def curriculum(self,d):
        results=[]
        for lesson in d['lessons']:
            op=lesson['op'];args={k:v for k,v in lesson.items() if k!='op'}
            if op=='educate':r=self.educate(**args).name
            elif op=='grid':r=self.install(self.core.learn_grid(**args)).name
            elif op=='study':r=self.study(**args)
            elif op in ('compose','quotient','reverse','assimilate'):r=getattr(self,op)(**args).name
            elif op=='execute':r=self.execute(**args)
            else:raise ValueError('unknown curriculum activity '+op)
            results.append(r)
        return results
    def status(self):return dict(instructions=[dict(name=i.name,witnesses=len(i.symbols),dimensions=[i.minus.shape[1],i.plus.shape[1]],provenance=i.provenance) for i in self.instructions.values()],history=self.history,ticks=self.core.ticks,audit=self.core.audit,regulator_classes=len(self.stats),pending=self.pending is not None)
