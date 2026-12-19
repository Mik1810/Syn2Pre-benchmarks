"""LF3 typed-relation kernel. B1 and B2 share the field response and
contraction law. B1 real geometry retains the LF1 competitive distinctions;
B2 is one sparse acquired relation on the B1 symbolic interface.
"""
import numpy as np
import copy
from . import field, unified, plasticity


def enabled():return True

def dump(s):
    return {k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in s.items()} if s is not None else None

def load(s):
    if s is None:return None
    if s.get('version')!=5:raise ValueError('LF3 requires version-5 contrast state; educate a newborn')
    a={k:np.asarray(v,float) if k in ('mean','m2','contrast1','last1') else v for k,v in s.items()}
    a['real']=np.asarray(a['real'],bool)
    return a

def initial(n,d):
    return dict(version=5,events=0,mean=np.zeros(d),m2=np.zeros(d),contrast1=np.zeros((n,d)),real=np.ones(d,bool),last1=np.zeros(n),last2={},population={},plastic2={},present=False,actual_events=0)

def real_mask(I):
    sch=I.provenance.get('schema');voc=I.provenance.get('vocabulary')
    if sch is None or voc is None:return np.ones(I.Y.shape[1],bool)
    return np.array([t=='r' for t,labels in zip(sch['left']+sch['right'],voc) for _ in range(1 if t=='r' else len(labels))],bool)

def scale(s,real):
    v=s['m2']/max(s['events'],1)
    return np.where(real&(v>0),np.sqrt(np.maximum(v,0)),1.)

def resize(s,n,d,colmap):
    oldn,oldd=s['contrast1'].shape
    if (oldn,oldd)==(n,d):return s
    idx=np.asarray(colmap,int);assert len(idx)==oldd and oldn<=n
    for k in ('mean','m2'):
        t=np.zeros(d);t[idx]=s[k];s[k]=t
    for k in ('contrast1',):
        t=np.zeros((n,d));t[:oldn,idx]=s[k];s[k]=t
    s['last1']=np.pad(s['last1'],(0,n-oldn));return s

def distinction_radius(I,s,mask,sc,x):
    n=len(I.symbols)
    if not mask.any() or n<2:return 1.
    # Compute only the nearest competitor to the winning realization, rather
    # than allocating the entire witness-by-witness distance matrix.
    A=I.Y[:,mask]/sc[mask];e=np.sum((A-x[mask]/sc[mask])**2,axis=1);w=int(e.argmin())
    dist=np.sum((A-A[w])**2,axis=1);p=dist[dist>0];near=float(p.min()) if len(p) else 1.
    q=float(np.partition(e,1)[1]);p=e[e>0]
    if q<=0:q=float(p.min()) if len(p) else near
    return max(min(q,near)/max(1,int(np.count_nonzero(np.ptp(A,axis=0)>0))),np.finfo(float).tiny)

def psi(I,s,x,mask,hard=False,tolerance=1e-8):
    sc=scale(s,s['real']);r=(I.Y[:,mask]-x[mask])/sc[mask];radius=distinction_radius(I,s,mask,sc,x)
    # Nonfinite responses have zero support; no fixed learned-precision bound.
    with np.errstate(over='ignore',invalid='ignore'):
        q=np.where(r==0,0.,np.exp(plasticity.log_precision(s['contrast1'][:,mask]))*r*r/radius)
    ell=(s['contrast1'][:,mask]-.5*q).sum(1)-.5*I.cost
    admissible=np.all(np.abs(I.Y[:,mask]-x[mask])<=tolerance,axis=1) if hard else np.ones(len(I.symbols),bool)
    if hard:ell=-.5*I.cost
    a=field.reflect(ell,I.mass,admissible)
    return a,ell,q,admissible

def exact_activity(I,x,mask):
    ok=np.all(I.Y[:,mask]==x[mask],axis=1)
    return field.reflect(np.zeros(len(ok)),I.mass,ok)

def evolve_psi(s,mask,q,delta,mass):
    if not mask.any():return
    # Both fields call the same constitutive law, with their local geometry.
    s['contrast1'][:,mask] = plasticity.psi(
        s['contrast1'][:,mask], q, delta[:,None], mass[:,None])


def acquire(I,old,encoded,colmap=None,*,previous=True,boundary=True):
    n,d=I.Y.shape;m=I.minus.shape[1]
    if old is not None and old.dyad_state is None:raise ValueError('LF3 requires newborn education for legacy relations')
    s=initial(n,d) if old is None else (old.dyad_state if old is I else copy.deepcopy(old.dyad_state))
    if old is not None:s=resize(s,n,d,colmap if colmap is not None else list(range(d)))
    I.dyad_state=s;s['real']=real_mask(I);x=np.asarray(encoded,float)
    full=np.ones(d,bool);ml=full.copy();ml[m:]=False;mr=~ml
    s['events']+=1;delta=x-s['mean'];s['mean']+=delta/s['events'];s['m2']+=delta*(x-s['mean'])
    # Actual fully disclosed witness; partial boundary actualities use the same
    # finite support reflection. No hard winner for a graded observation.
    current=exact_activity(I,x,full);aL,_,qL,_=psi(I,s,x,ml);aR,_,qR,_=psi(I,s,x,mr)
    left=exact_activity(I,x,ml)
    # One B2 field. An independent record supplies two observations of its
    # present (partial and full). A stream supplies successive full actualities.
    # The caller selects what is observed, not a population type.
    source=s['last1'] if previous and s['present'] else (left if boundary else np.zeros(n))
    b,realized=reflect2(s,source,np.ones(n),n)
    if source.sum():acquire2(s,source,current)
    # B2's prediction of the disclosed present participates in B1 contrast.
    if realized.sum():
        with np.errstate(divide='ignore'):
            joint=field.reflect(np.log(aL)+np.log(realized))
        if joint.sum():aL=joint
    evolve_psi(s,ml,qL,current-aL,I.mass);evolve_psi(s,mr,qR,current-aR,I.mass)
    s['last2'],_=reflect2(s,source,current,n)
    s['last1']=current;s['present']=True;s['actual_events']+=1
    I.provenance['dyad_status']='LF3 shared phi/psi plasticity'

def execute(I,x,mask,*,coupling=True,previous=None,hard=False,tolerance=1e-8):
    s=I.dyad_state;n=len(I.symbols);m=I.minus.shape[1]
    a,ell,q,ok=psi(I,s,x,mask,hard,tolerance);base=a.copy();b={}
    if coupling and a.sum():
        if previous is not None and previous.sum():
            # Current evidence, without counting the B1 mass twice.
            ev=field.reflect(ell,admissible=ok)
            b,dst=reflect2(s,previous,ev,n)
        else:
            # No previous external actuality: the disclosed partial state is
            # the source; only exact compatibility is imposed on the destination.
            b,dst=reflect2(s,a,ok.astype(float),n)
        if dst.sum():a=dst
    if not a.sum():return dict(status='contradiction',support=[],weights=[],minus=None,plus=None,energy=None,work=n,trace=[])
    y=field.realize(a,I.Y);best=int(a.argmax());ids=np.flatnonzero(a);raw=float(np.min(np.sum((I.Y[:,mask]-x[mask])**2,axis=1)+I.cost))
    trace=dict(base=base.tolist(),b1=a.tolist(),b2=b,r1_phi=y.tolist(),r1_psi_actual=q.sum(1).tolist(),r1_observed_mask=mask.tolist(),r1_psi_radius=distinction_radius(I,s,mask,scale(s,s['real']),x),cycles=[],coupled=bool(b))
    return dict(status='compatible' if hard else 'graded',support=[I.symbols[j] for j in ids],weights=a[ids].tolist(),selected=I.symbols[best],index=best,minus=y[:m].tolist(),plus=y[m:].tolist(),map_minus=I.minus[best].tolist(),map_plus=I.plus[best].tolist(),energy=raw,work=n+len(s['population']),trace=[],exhaustive=True,dyad=trace,reflection_response=ell.tolist(),temperature_source='acquired_psi',actuality={'b1':{str(j):float(a[j]) for j in ids},'b2':b,'temporal_used':bool(b) and previous is not None})

def reverse_state(I):
    if I.dyad_state is None:return None
    s=copy.deepcopy(I.dyad_state);n,d=I.Y.shape;m=I.minus.shape[1];cols=np.r_[np.arange(m,d),np.arange(m)]
    for k in ('mean','m2','real'):s[k]=s[k][cols]
    for k in ('contrast1',):s[k]=s[k][:,cols]
    s['last1']=np.zeros(n);s['last2']={};s['present']=False;return s

def internal_step(I,a=None,steps=1,*,commit=False,coupling=True):
    if steps<1:raise ValueError('steps must be positive')
    s=I.dyad_state;n=len(I.symbols);a=s['last1'].copy() if a is None else np.asarray(a,float);trace=[];b={}
    if a.shape!=(n,) or not np.isfinite(a).all() or np.any(a<0) or a.sum()<=0:raise ValueError('Invalid B1 actuality')
    a=a/a.sum()
    for k in range(steps):
        b,new=reflect2(s,a,np.ones(n),n) if coupling else ({},a)
        if not new.sum():new=a
        trace.append(dict(step=k+1,b1=new.tolist(),b2=b,change=float(np.abs(new-a).sum())));a=new
    if commit:s.update(last1=a,last2=b,present=True)
    return dict(b1=a.tolist(),b2=b,realization=field.realize(a,I.Y).tolist(),trace=trace,committed=commit)


def reflect2(s, source, evidence, n):
    return unified.plastic_reflect(s['population'], s['plastic2'], source, evidence, n)[:2]


def acquire2(s, source, destination):
    k = unified.acquire(s['population'], source, destination)
    unified.plastic_acquire(s['population'], s['plastic2'], source, destination, k)
    return k
