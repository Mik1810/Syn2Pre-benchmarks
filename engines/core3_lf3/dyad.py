"""Syn²Pre 01: finite Boolean dyad with exact bilateral support.
The two native Instructions are learned from witnessed pairs and witnessed
adjacencies. The host schedules set-valued observation/completion. Scalar
witness addresses are opaque, and used only with exact equality.
"""
from dataclasses import dataclass
import numpy as np
from synpre.core import Instruction

ADAPTER = 'syn2pre-boolean-v1'

def names(name):
    return 'dyad.'+name+'.B1', 'dyad.'+name+'.B2'

def key(a,b):
    return tuple(a), tuple(b)

def valid_name(name):
    if not isinstance(name,str) or not name or len(name)>80 or name.startswith('@') or any(c.isspace() for c in name):
        raise ValueError('Dyad name: 1–80 non-whitespace characters, not starting with @')
    return name

def tables(o,name):
    n1,n2=names(valid_name(name))
    I=o.instructions.get(n1);J=o.instructions.get(n2)
    if I is not None:
        if I.provenance.get('adapter')!=ADAPTER or I.provenance.get('field')!='B1' or I.provenance.get('name')!=name or I.symbols!=list(range(len(I.symbols))):
            raise ValueError('B1 was replaced or is not a native dyad memory: '+n1)
    if J is not None:
        if I is None or J.provenance.get('adapter')!=ADAPTER or J.provenance.get('field')!='B2' or J.provenance.get('name')!=name or J.symbols!=list(range(len(J.symbols))) or J.minus.shape[1]!=1 or J.plus.shape[1]!=1:
            raise ValueError('Invalid dyad B2 memory: '+n2)
        addr=np.r_[J.minus[:,0],J.plus[:,0]]
        if np.any(addr<0) or np.any(addr>=len(I.symbols)) or np.any(addr!=np.floor(addr)):
            raise ValueError('B2 refers to unavailable B1 addresses')
    return I,J

def append(o,name,I,a,b,cap,provenance):
    """Native relation acquisition: exact observed rows only. Return address or None."""
    if I is not None:
        if len(a)!=I.minus.shape[1] or len(b)!=I.plus.shape[1]:
            raise ValueError('Sensory dimension differs from acquired memory')
        idx=np.flatnonzero(np.all(I.minus==a,axis=1)&np.all(I.plus==b,axis=1))
        if len(idx):
            j=int(idx[0]);I.mass[j]+=1;return j,'mass +1'
        if cap and len(I.symbols)>=cap:return None,'capacity reached; no new witness'
        j=len(I.symbols)
        new=Instruction(name,np.vstack([I.minus,a]),np.vstack([I.plus,b]),I.symbols+[j],np.r_[I.mass,1.],np.r_[I.cost,0.],dict(provenance))
    else:
        j=0;new=Instruction(name,[a],[b],[j],provenance=dict(provenance))
    o.install(new);return j,'new witness'

def quantize(frame,quantum):
    if not quantum:return list(frame)
    # Only the sensor is quantized; the field uses exact equality of bin centres.
    v=np.round(np.asarray(frame,dtype=float)/quantum)*quantum
    if not np.isfinite(v).all() or np.max(np.abs(v))>1e12:raise ValueError('Quantized frame outside allowed range')
    return v.tolist()

@dataclass
class Probe:
    """A finite externally clamped chain, with active support in both fields.
    A B2 edge is active precisely when both endpoint B1 witnesses are active.
    The projections are extensional support operations, never mean readouts.
    """
    I:Instruction
    J:Instruction|None
    D:list
    work:int
    def __post_init__(self):
        self.edges=[] if self.J is None else list(zip(map(int,self.J.minus[:,0]),map(int,self.J.plus[:,0])))
        self.Z=[set(range(len(self.edges))) for _ in range(max(0,len(self.D)-1))] if self.J is not None else []
        self.D=[set(a) for a in self.D]
        self.cycles=0;self.converged=(len(self.D)<=1 or self.J is None)
        self.trace=[self.counts()]
    @classmethod
    def observe(cls,core,I,J,clamps):
        if not 1<=len(clamps)<=63:raise ValueError('Supply 1–63 successive boundary pairs')
        D=[];work=0;cache={}
        for a,b in clamps:
            k=(None if a is None else tuple(a),None if b is None else tuple(b))
            if k not in cache:
                r=core.execute(I,minus=a,plus=b,hard=True,tolerance=0.)
                cache[k]=set(r['support']);work+=r['work']
            D.append(cache[k].copy())
        return cls(I,J,D,work)
    def counts(self):
        return dict(cycle=self.cycles,B1=sum(map(len,self.D)),B2=sum(map(len,self.Z)))
    def step(self):
        if self.converged:return
        nz=[];nd=[set(s) for s in self.D]
        for i,s in enumerate(self.Z):
            z={j for j in s if self.edges[j][0] in self.D[i] and self.edges[j][1] in self.D[i+1]}
            self.work+=len(s)+2*len(z);nz.append(z)
            nd[i]&={self.edges[j][0] for j in z};nd[i+1]&={self.edges[j][1] for j in z}
        self.cycles+=1
        self.converged=nd==self.D and nz==self.Z
        self.D,self.Z=nd,nz;self.trace.append(self.counts())
    def run(self,rounds=0):
        if not 0<=rounds<=256:raise ValueError('Internal cycle limit must be 0–256')
        for _ in range(rounds or (2*len(self.D)+2)):
            if self.converged:break
            self.step()
        return self
    @property
    def contradiction(self):return any(not d for d in self.D)
    def values(self,idx,side):
        if self.contradiction:return set()
        A=self.I.minus if side=='minus' else self.I.plus
        return {tuple(A[j]) for j in self.D[idx]}
    def temporal_values(self):
        out=[self.values(0,'minus')]
        for i in range(len(self.D)):
            v=self.values(i,'plus')
            if i+1<len(self.D):v&=self.values(i+1,'minus')
            out.append(v)
        return out
    def summary(self,temporal=True,limit=24):
        def view(v):return dict(count=len(v),values=[list(a) for a in sorted(v)[:limit]],truncated=len(v)>limit)
        result=dict(status='contradiction' if self.contradiction else 'compatible',converged=self.converged,cycles=self.cycles,work=self.work,has_B2=self.J is not None,
                    B1_support=[len(s) for s in self.D],B2_support=[len(s) for s in self.Z],trace=self.trace,
                    B1_addresses=[sorted(s)[:limit] for s in self.D],B2_addresses=[sorted(s)[:limit] for s in self.Z])
        if temporal:result['positions']=[view(v) for v in self.temporal_values()]
        else:result['positions']=[dict(minus=view(self.values(i,'minus')),plus=view(self.values(i,'plus'))) for i in range(len(self.D))]
        result['target']=view(self.values(-1,'plus'))
        return result
    def readout(self):
        # Only a unique endpoint is a determined completion. No probability amplification.
        s=sorted(self.D[-1]) if not self.contradiction else []
        v=self.values(-1,'plus');u=self.values(-1,'minus')
        return dict(status='contradiction' if not s else 'compatible',support=s,weights=[],minus=list(next(iter(u))) if len(u)==1 else None,
                    plus=list(next(iter(v))) if len(v)==1 else None,selected=s[0] if len(s)==1 else None,energy=None,work=self.work,trace=self.trace,exhaustive=True)
