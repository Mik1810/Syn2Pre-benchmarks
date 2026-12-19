"""Experimental R B1 R <-> R2 B2 R2 CoreISA branch.
Two field laws: psi (masked reflection + contrastive plasticity) and phi
(weighted realization + consolidation). NumPy semantic implementation.
No external temperature in graded dyad execution. Exact legacy semantics retained.
"""
import numpy as np
import os
import copy

ETA = .025               # inherited constitutive step, not a validation knob
B2_CAP = 32              # inherited finite prototype capacity
MAX_CELLS = 1_500_000    # fail-safe for this research implementation
CYCLES = 2               # fixed numerical alternation budget, not learned clock
BIRTH = .15              # inherited novelty threshold in R2 activity space

def enabled():
    return os.environ.get('SYNPRE_CORE','dyad').lower() != 'legacy'

def soft(z):
    z=np.asarray(z,float); w=np.exp(np.clip(z-z.max(),-745,0)); return w/w.sum()

def psi(Y, x, mask, h, logp, scale, mass, cost=0., feedback=None):
    """The same local reflection law at both levels, in log response coordinates."""
    r=(Y[:,mask]-x[mask])/scale[mask]
    q=np.exp(np.clip(logp[:,mask],-9,9))*r*r
    response=(h[:,mask]-.5*q).sum(1)-.5*cost
    logit=response+np.log(mass)
    if feedback is not None: logit=logit+feedback
    return soft(logit), response, q

def phi(Y, a):
    """Realization as identification/weighted contraction."""
    return a@Y

def evolve_psi(h,logp,mask,q,delta):
    if not mask.any(): return
    h[:,mask]=np.clip(h[:,mask]+ETA*delta[:,None],-8,8)
    logp[:,mask]=np.clip(logp[:,mask]+np.clip(-.5*ETA*delta[:,None]*q,-.12,.12),-9,9)

def evolve_phi(Y, mass, x, j):
    mass[j]+=1; Y[j]+=(x-Y[j])/mass[j]

def dump(s):
    return {k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in s.items()} if s is not None else None

def load(s):
    if s is None:return None
    a={k:np.asarray(v,float) if k in ('mean','m2','h1','lp1','Y2','h2','lp2','mass2','last1','last2','real') else v for k,v in s.items()}
    if 'real' in a:a['real']=a['real'].astype(bool)
    return a

def initial(n,d):
    return dict(version=1,events=0,mean=np.zeros(d),m2=np.zeros(d),h1=np.zeros((n,d)),lp1=np.zeros((n,d)),Y2=np.empty((0,2*n)),h2=np.empty((0,2*n)),lp2=np.empty((0,2*n)),mass2=np.empty(0),last1=np.zeros(n),last2=np.empty(0),real=np.ones(d,bool))

def scale(s, real):
    # Reference dispersion acquired at the real boundary. It is not a separate
    # relevance or temperature parameter. Local logp adds differentiation.
    v=s['m2']/max(s['events'],1)
    return np.where(real & (v>0),np.sqrt(np.maximum(v,0)),1.)

def real_mask(I):
    meta=I.provenance; sch=meta.get('schema'); voc=meta.get('vocabulary')
    if sch is None or voc is None: return np.ones(I.Y.shape[1],bool)
    return np.array([t=='r' for t,labels in zip(sch['left']+sch['right'],voc) for _ in range(1 if t=='r' else len(labels))],bool)

def resize(s,n,d,colmap):
    """Transport acquired state through the existing OS vocabulary expansion."""
    oldn,oldd=s['h1'].shape
    if oldn==n and oldd==d:return s
    idx=np.asarray(colmap,int); assert len(idx)==oldd and oldn<=n
    for k in ('mean','m2'):
        t=np.zeros(d);t[idx]=s[k];s[k]=t
    for k in ('h1','lp1'):
        t=np.zeros((n,d));t[:oldn,idx]=s[k];s[k]=t
    for k in ('Y2','h2','lp2'):
        t=np.zeros((len(s['mass2']),2*n));t[:,:oldn]=s[k][:,:oldn];t[:,n:n+oldn]=s[k][:,oldn:];s[k]=t
    t=np.zeros(n);t[:oldn]=s['last1'];s['last1']=t
    return s

def reflect1(I,s,x,mask,sc,feedback=None):
    return psi(I.Y,x,mask,s['h1'],s['lp1'],sc,I.mass,I.cost,feedback)

def coupled_episode(I,s,x,mask,*,coupling=True,cycles=CYCLES):
    """Actual B2 field is reflected and realized each cycle, then its R2
    realization re-enters B1. Queries evolve transient actualities, not acquired
    maps. Clamps are maintained; no target values are consulted.
    """
    n=len(I.symbols);m=I.minus.shape[1];sc=scale(s,s.get('real',real_mask(I))); ml=mask.copy();ml[m:]=False;mr=mask.copy();mr[:m]=False
    a,resp,q=reflect1(I,s,x,mask,sc); base=a.copy(); feedback=None; traces=[]
    left=reflect1(I,s,x,ml,sc)[0];right=reflect1(I,s,x,mr,sc)[0]
    rmask=np.r_[np.full(n,ml.any()),np.full(n,mr.any())]; b=np.empty(0); realized=np.empty(0)
    if len(s['mass2']) and mask.any():
        for _ in range(cycles):
            v=np.r_[left,right]
            b,_,_=psi(s['Y2'],v,rmask,s['h2'],s['lp2'],np.ones(2*n),s['mass2'])
            realized=phi(s['Y2'],b)
            # Both R2 boundaries are on the B1 address space. The realized
            # identification contributes a positive response to B1, not a
            # parameter update or a task-specific label readout.
            g=(realized[:n]+realized[n:])/2
            feedback=np.log1p(n*np.maximum(g,0)) if coupling else None
            a,resp,q=reflect1(I,s,x,mask,sc,feedback)
            traces.append(dict(b1=a.tolist(),b2=b.tolist(),r2_minus=realized[:n].tolist(),r2_plus=realized[n:].tolist()))
            if coupling:
                left=reflect1(I,s,x,ml,sc,feedback)[0];right=reflect1(I,s,x,mr,sc,feedback)[0]
    return a,resp,q,dict(base=base.tolist(),b1=a.tolist(),b2=b.tolist(),cycles=traces,coupled=bool(coupling),r2_observed=[bool(ml.any()),bool(mr.any())]),sc

def acquire(I,old,encoded,colmap=None):
    """Called on completed external observations only, never on a test query.
    B1's phi retains extensional witnesses for OS compatibility; B2's phi
    consolidates experiences of the two reflected B1 boundary activations.
    """
    if not enabled(): return
    n,d=I.Y.shape;m=I.minus.shape[1]
    if n*d+B2_CAP*2*n > MAX_CELLS:
        I.dyad_state=None;I.provenance['dyad_status']='capacity fallback';return
    if old is not None and old.dyad_state is None:
        # Do not silently reconstruct chronology from an old checkpoint.
        I.dyad_state=None;I.provenance['dyad_status']='legacy checkpoint; educate a newborn';return
    s=initial(n,d) if old is None else (old.dyad_state if old is I else copy.deepcopy(old.dyad_state))
    if old is not None: s=resize(s,n,d,colmap if colmap is not None else list(range(d)))
    I.dyad_state=s; s['real']=real_mask(I); x=np.asarray(encoded,float);full=np.ones(d,bool);ml=full.copy();ml[m:]=False;mr=~ml
    s['events']+=1; delta=x-s['mean'];s['mean']+=delta/s['events'];s['m2']+=delta*(x-s['mean']);sc=scale(s,s['real'])
    # Actual left/right reflections before their conjunction. The dyad acts
    # during acquisition too, not only on a frozen readout.
    active=os.environ.get('SYNPRE_DYAD_FEEDBACK','1')!='0'
    aL,_,qL,_,_=coupled_episode(I,s,x,ml,coupling=active);aR,_,qR,_,_=coupled_episode(I,s,x,mr,coupling=active)
    aF,_,_,_,_=coupled_episode(I,s,x,full,coupling=active)
    # Experiences retained as paired R2 realizations, rather than a scalar
    # description of B1 activation change. Both observed and conjunction
    # states enter the local contrast. B2 can distinguish different pairings.
    r2=np.r_[aL,aR]; N2=len(s['mass2']);rfull=np.ones(2*n,bool);rleft=rfull.copy();rleft[n:]=False;rright=~rleft
    if N2:
        a2,_,_=psi(s['Y2'],r2,rfull,s['h2'],s['lp2'],np.ones(2*n),s['mass2'])
        j=int(np.argmax(a2));dist=float(np.sum((s['Y2'][j]-r2)**2))
    else:dist=float('inf');j=0
    if N2==0 or (dist>BIRTH and N2<B2_CAP):
        s['Y2']=np.vstack((s['Y2'],r2));s['h2']=np.vstack((s['h2'],np.zeros(2*n)));s['lp2']=np.vstack((s['lp2'],np.full(2*n,np.log(8.))));s['mass2']=np.r_[s['mass2'],1.]
    else:
        evolve_phi(s['Y2'],s['mass2'],r2,j)
    a2,_,_=psi(s['Y2'],r2,rfull,s['h2'],s['lp2'],np.ones(2*n),s['mass2'])
    for mask2 in (rleft,rright):
        p,_,q=psi(s['Y2'],r2,mask2,s['h2'],s['lp2'],np.ones(2*n),s['mass2']);evolve_psi(s['h2'],s['lp2'],mask2,q,a2-p)
    # same law for B1; q is the local residual feature in each connection.
    evolve_psi(s['h1'],s['lp1'],ml,qL,aF-aL);evolve_psi(s['h1'],s['lp1'],mr,qR,aF-aR)
    s['last1']=aF;s['last2']=a2
    I.provenance['dyad_status']='active';

def execute(I,x,mask,*,coupling=True,cycles=CYCLES):
    a,resp,_,trace,_=coupled_episode(I,I.dyad_state,x,mask,coupling=coupling,cycles=cycles)
    y=phi(I.Y,a);best=int(np.argmax(resp + (np.log1p(len(a)*np.maximum((np.array(trace['cycles'][-1]['r2_minus'])+np.array(trace['cycles'][-1]['r2_plus']))/2,0)) if coupling and trace['cycles'] else 0)))
    # Energy convention: raw base residual energy for legacy diagnostics; local
    # reflection scores are separately exposed, since they include h and feedback.
    raw=float(np.min(np.sum((I.Y[:,mask]-x[mask])**2,axis=1)+I.cost));m=I.minus.shape[1]
    return dict(status='graded',support=list(I.symbols),weights=a.tolist(),selected=I.symbols[best],index=best,minus=y[:m].tolist(),plus=y[m:].tolist(),map_minus=I.minus[best].tolist(),map_plus=I.plus[best].tolist(),energy=raw,work=len(a)*(3+(3 if coupling else 1)*len(trace['cycles']))+len(trace['b2'])*len(trace['cycles']),trace=[],exhaustive=True,dyad=trace,reflection_response=resp.tolist(),temperature_source='acquired_psi')


def reverse_state(I):
    if I.dyad_state is None:return None
    s=copy.deepcopy(I.dyad_state);n,d=I.Y.shape;m=I.minus.shape[1];cols=np.r_[np.arange(m,d),np.arange(m)];c2=np.r_[np.arange(n,2*n),np.arange(n)]
    for k in ('mean','m2','real'):s[k]=s[k][cols]
    for k in ('h1','lp1'):s[k]=s[k][:,cols]
    for k in ('Y2','h2','lp2'):s[k]=s[k][:,c2]
    return s

def internal_step(I, a=None, steps=1, *, commit=False, coupling=True):
    """Unclamped numerical alternation of acquired fields. No external input.
    Explicit development probe; not invoked during frozen OS examination.
    """
    s=I.dyad_state;n=len(I.symbols)
    if s is None or not len(s['mass2']):raise ValueError('No acquired B2 field')
    if not 1<=steps<=256:raise ValueError('steps must be 1..256')
    a=s['last1'].copy() if a is None else np.asarray(a,float).copy()
    if a.shape!=(n,) or not np.isfinite(a).all() or np.any(a<0) or a.sum()<=0:raise ValueError('Invalid B1 actuality')
    a/=a.sum();trace=[];m=np.ones(2*n,bool)
    for k in range(steps):
        b,_,_=psi(s['Y2'],np.r_[a,a],m,s['h2'],s['lp2'],np.ones(2*n),s['mass2'])
        r=phi(s['Y2'],b);g=(r[:n]+r[n:])/2
        new=soft(np.log(I.mass)+np.log1p(n*np.maximum(g,0))) if coupling else I.mass/I.mass.sum()
        trace.append(dict(step=k+1,b1=new.tolist(),b2=b.tolist(),change=float(np.abs(new-a).sum())))
        a=new
    if commit:s['last1']=a.copy();s['last2']=b.copy()
    return dict(b1=a.tolist(),b2=b.tolist(),realization=phi(I.Y,a).tolist(),trace=trace,committed=commit)
