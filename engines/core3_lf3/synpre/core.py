"""Experimental coupled-dyad core, based on the School 04 finite-witness API.
Acquired typed relations take the new graded path. Exact/legacy modes and
structural constructions keep their historical contracts. See DYAD_CORE_README.
"""
from dataclasses import dataclass
try:
    from . import coupled
except ImportError:
    import coupled
import numpy as np
from . import actuality
import os
from itertools import product
try:
    from .primitives import reflect, realize, bind, consolidate, adapt
except ImportError:
    from primitives import reflect, realize, bind, consolidate, adapt

@dataclass
class Instruction:
    name: str
    minus: np.ndarray
    plus: np.ndarray
    symbols: list
    mass: np.ndarray = None
    cost: np.ndarray = None
    provenance: dict = None
    dyad_state: dict = None
    def __post_init__(self):
        self.minus=np.asarray(self.minus,float); self.plus=np.asarray(self.plus,float)
        n=len(self.minus)
        if not n or self.minus.ndim!=2 or self.plus.ndim!=2 or len(self.plus)!=n or len(self.symbols)!=n: raise ValueError('invalid coupling dimensions')
        self.mass=np.ones(n) if self.mass is None else np.asarray(self.mass,float)
        self.cost=np.zeros(n) if self.cost is None else np.asarray(self.cost,float)
        if self.mass.shape!=(n,) or self.cost.shape!=(n,) or not np.isfinite(np.r_[self.minus.ravel(),self.plus.ravel(),self.mass,self.cost]).all() or np.any(self.mass<=0) or np.any(self.cost<0): raise ValueError('invalid coupling values')
        self.provenance=self.provenance or {}
        self.dyad_state=coupled.load(self.dyad_state)
    def dump(self):
        d=dict(name=self.name,minus=self.minus.tolist(),plus=self.plus.tolist(),symbols=self.symbols,mass=self.mass.tolist(),cost=self.cost.tolist(),provenance=self.provenance)
        if self.dyad_state is not None:d["dyad_state"]=coupled.dump(self.dyad_state)
        return d
    @classmethod
    def load(cls,d): return cls(**d)
    @property
    def Y(self): return np.c_[self.minus,self.plus]

def boundary(x,n):
    if x is None: return np.zeros(n),np.zeros(n,bool)
    if len(x)!=n: raise ValueError(f'expected {n} boundary coordinates')
    m=np.array([v is not None for v in x]); y=np.array([0. if v is None else v for v in x],float)
    if not np.isfinite(y).all(): raise ValueError('nonfinite observation')
    return y,m

class Core:
    def __init__(self): self.ticks=0; self.audit={}
    def acquire_observation(self,I,old,encoded,colmap=None):
        kind="sequence" if I.provenance.get("schema",{}).get("order") is not None else "record"
        return self.maintain_actuality(self.observe(I,kind=kind,education=(old,encoded,colmap)))
    def dyad_execute(self,I,minus=None,plus=None,*,coupling=True,cycles=None):
        if I.dyad_state is None:raise ValueError("No acquired dyad state")
        x,m=boundary(minus,I.minus.shape[1]); z,k=boundary(plus,I.plus.shape[1]);return coupled.execute(I,np.r_[x,z],np.r_[m,k],coupling=coupling)
    def dyad_step(self,I,actuality=None,steps=1,*,commit=False,coupling=True):
        return coupled.internal_step(I,actuality,steps,commit=commit,coupling=coupling)
    def tick(self,name): self.ticks+=1;self.audit[name]=self.audit.get(name,0)+1
    def observe(self,I,minus=None,plus=None,**kw):
        return actuality.observe(self,I,minus,plus,**kw)
    def maintain_actuality(self,observed,*,commit=True):
        return actuality.maintain_actuality(observed,commit=commit)
    def reset_actuality(self,I):
        actuality.reset(I)
    def execute(self,I,minus=None,plus=None,**kw):
        # Existing OS examination contract: an independent observation.
        return self.maintain_actuality(self.observe(I,minus,plus,**kw),commit=False)
    def _execute_compat(self,I,minus=None,plus=None,*,temperature=0.1,mode='exact',sweeps=1,hard=False,tolerance=1e-8):
        """Psi reflects joint real residual; phi realizes selected/weighted witnesses.
        hard=True filters by endpoint compatibility, not intrinsic path cost.
        Unknown coordinates never enter the energy. Hard contradiction is explicit.
        """
        if temperature<=0 or not np.isfinite(temperature) or tolerance<0: raise ValueError('invalid temperature/tolerance')
        self.tick('execute'); x,m=boundary(minus,I.minus.shape[1]); z,k=boundary(plus,I.plus.shape[1]);v=np.r_[x,z]; mask=np.r_[m,k]; Y=I.Y
        if I.dyad_state is not None:
            if mode!='exact':raise ValueError('LF3 uses the common witness response; direct/local grid modes belong to legacy instructions')
            return coupled.execute(I,v,mask,hard=hard,tolerance=tolerance)
        if I.provenance.get('adapter')=='typed-observation-v1':raise ValueError('Typed relation has no LF3 state; educate a newborn')
        def energy(ids):
            return reflect(Y[ids],v,mask,I.cost[ids])[0]
        if mode=='exact' or hard or not mask.any():
            # fused masked contraction (no candidate x coordinate residual tensor)
            E,ok=reflect(Y,v,mask,I.cost,tolerance,fused=True); ids=np.arange(len(Y)); work=len(ids)
            support=ok if hard else np.ones(len(ids),bool)
            trace=[]
        else:
            bits=I.provenance.get('bits')
            if bits is None or len(Y)!=2**bits: raise ValueError('local inference requires binary-grid instruction')
            if mode not in ('direct','local'): raise ValueError('unknown mode')
            C=np.asarray(I.provenance['linear']); idx=int(((v*mask)@C>=0)@ (2**np.arange(bits-1,-1,-1))); prev=float(energy([idx])[0]); trace=[prev];work=1
            for _ in range(sweeps if mode=='local' else 0):
                for j in range(bits):
                    alt=idx^(1<<j); en=float(energy([alt])[0]);work+=1
                    if en<prev-1e-12:idx,prev=alt,en
                trace.append(prev)
            ids=np.array([idx]); E=np.array([prev]);support=np.ones(1,bool)
        if not support.any(): return dict(status='contradiction',support=[],weights=[],minus=None,plus=None,energy=None,work=work,trace=trace)
        ii=ids[support]; en=E[support]; j,w,avg=realize(Y[ii],en,I.mass[ii],temperature); best=int(ii[j]); split=len(x)
        # MAP by energy (distinct from posterior mode if prior masses differ).
        return dict(status='compatible' if hard else 'graded',support=[I.symbols[j] for j in ii],weights=w.tolist(),selected=I.symbols[best],index=best,minus=avg[:split].tolist(),plus=avg[split:].tolist(),map_minus=I.minus[best].tolist(),map_plus=I.plus[best].tolist(),energy=float(en.min()),work=work,trace=trace,exhaustive=(mode=='exact' or hard or not mask.any()))
    def choose(self,labels,loss,cost=None,weight=1.):
        """Meta-instruction: digital alternatives, real utility/cost coordinates.
        Both real boundaries clamped to zero; min energy selects alternative.
        """
        loss=np.asarray(loss,float); cost=np.zeros(len(loss)) if cost is None else np.asarray(cost,float)
        # common translation preserves argmin, permits optimistic negative losses
        shift=loss.min(); I=Instruction('@regulate',np.sqrt(np.maximum(loss-shift,0))[:,None],np.sqrt(weight*cost)[:,None],list(labels))
        self.tick('regulation'); return self.execute(I,[0.],[0.])['selected']
    def reverse(self,I,name):
        self.tick('reverse');return Instruction(name,I.plus,I.minus,list(I.symbols),I.mass,I.cost,{'reverse':I.name,**({'dyad_status':'active (reversed)'} if I.dyad_state is not None else {})},coupled.dump(coupled.reverse_state(I)))
    def compose(self,A,B,name,tol=0.,max_pairs=None):
        """Relational join: B candidates are witness pairs; real interface
        residual tests compatibility. Cost adds, multiplicity multiplies.
        Exact finite-interface semantics when tol=0; not general function composition.
        """
        if A.plus.shape[1]!=B.minus.shape[1] or tol<0: raise ValueError('incompatible interfaces')
        if max_pairs is not None and len(A.symbols)*len(B.symbols)>max_pairs: raise ValueError('join budget exceeded')
        self.tick('compose'); rows=list(bind(A.plus,B.minus,tol))
        if not rows: raise ValueError('empty composition')
        i,j=np.array(rows).T
        return Instruction(name,A.minus[i],B.plus[j],[[A.symbols[a],B.symbols[b]] for a,b in rows],A.mass[i]*B.mass[j],A.cost[i]+B.cost[j],{'compose':[A.name,B.name],'tolerance':tol,'pairs_examined':len(A.symbols)*len(B.symbols),**({'dyad_status':'legacy structural construction; acquired dyad not transported'} if A.dyad_state is not None or B.dyad_state is not None else {})})
    def quotient(self,I,name):
        """Exact extensional quotient preserving weighted endpoint predictions."""
        self.tick('quotient'); g,masses=consolidate(I.Y,I.cost,I.mass); idx=[v[0] for v in g]
        return Instruction(name,I.minus[idx],I.plus[idx],[f'q{j}' for j in range(len(g))],masses,I.cost[idx],{'quotient':I.name,'members':[[I.symbols[i] for i in v] for v in g],**({'dyad_status':'legacy structural construction; acquired dyad not transported'} if I.dyad_state is not None else {})})
    def assimilate(self,I,name,eta=.2,epochs=100):
        """Re-educate a coupling table from a teacher's witness realizations.
        Local residual updates; no copying endpoint matrices into new instruction.
        Witness correspondence is supplied by the teacher (supervised alignment).
        """
        self.tick('assimilate'); Y=np.zeros_like(I.Y); target=I.Y
        for _ in range(epochs):adapt(Y,target-Y,eta=eta)
        n=I.minus.shape[1];return Instruction(name,Y[:,:n],Y[:,n:],list(I.symbols),I.mass.copy(),I.cost.copy(),{'assimilated':I.name,'epochs':epochs,'eta':eta,'max_error':float(np.max(abs(Y-target))),**({'dyad_status':'legacy structural construction; acquired dyad not transported'} if I.dyad_state is not None else {})})
    def learn_grid(self,name,examples,n_minus,bits=5,pairs=False,seed=0,eta=.05,epochs=1):
        """Unsupervised hard EM with local decoder residual updates.
        All bits generated as possible witnesses; phi maps via learned decoder.
        No targets supplied to the inference routine separately.
        """
        if not 1<=bits<=12:raise ValueError('bits must be 1..12')
        X=np.asarray(examples,float); B=np.array(list(product((-1.,1.),repeat=bits))); F=B
        if pairs:F=np.c_[B,np.stack([B[:,i]*B[:,j] for i in range(bits) for j in range(i+1,bits)],1)] if bits>1 else B
        C=np.random.default_rng(seed).normal(0,.35,(X.shape[1],F.shape[1])); self.tick('learn_grid')
        for _ in range(epochs):
            for x in X:
                Y=F@C.T; i=int(np.argmin(reflect(Y,x,np.ones(len(x),bool))[0])); f=F[i];adapt(C,x-Y[i],f,eta)
        Y=F@C.T
        return Instruction(name,Y[:,:n_minus],Y[:,n_minus:],[list(map(int,b)) for b in B],provenance={'bits':bits,'pairs':pairs,'linear':C[:,:bits].tolist(),'decoder':C.tolist(),'education_examples':len(X)*epochs})
