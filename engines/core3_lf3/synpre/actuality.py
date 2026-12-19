"""LF3: observe and maintain actuality. No second B2 store."""
import numpy as np
from . import coupled, unified

def state(I):
    if I is None or I.dyad_state is None:return None
    s=I.dyad_state
    return dict(version=5,events=s['actual_events'],b1={str(i):float(v) for i,v in enumerate(s['last1']) if v>0} if s['present'] else {},b2=s['last2'],population=s['population'],present=s['present'])

def reset(I):
    if I is not None and I.dyad_state is not None:
        s=I.dyad_state;s['last1']=np.zeros(len(I.symbols));s['last2']={};s['present']=False

def observe(core,I,minus=None,plus=None,*,kind='probe',education=None,experience=None,**kw):
    if education is not None:return {'I':I,'kind':kind,'education':education}
    if experience is not None:
        p,q=map(unified.normalized,experience)
        if I.dyad_state is None or len(p)!=len(I.symbols) or len(q)!=len(p):raise ValueError('Experience must address the acquired B1 field')
        return {'I':I,'kind':kind,'experience':(p.copy(),q.copy())}
    # A sequence supplies ongoing context; a record/probe supplies an independent
    # present. This is an adapter observation choice, not a B2 object type.
    if I.dyad_state is not None and kw.get('mode','exact')=='exact':
        from .core import boundary
        x,m=boundary(minus,I.minus.shape[1]);z,k=boundary(plus,I.plus.shape[1]);s=I.dyad_state
        prev=s['last1'] if kind=='sequence' and s['present'] else None
        use=prev is not None or I.provenance.get('schema',{}).get('order') is None
        core.tick('execute');r=coupled.execute(I,np.r_[x,z],np.r_[m,k],previous=prev,coupling=use,hard=kw.get('hard',False),tolerance=kw.get('tolerance',1e-8))
    else:r=core._execute_compat(I,minus,plus,**kw)
    return dict(I=I,kind=kind,result=r)

def maintain_actuality(observed,*,commit=True):
    I=observed['I'];kind=observed['kind']
    if 'experience' in observed:
        p,q=observed['experience'];s=I.dyad_state
        if commit:
            coupled.acquire2(s,p,q);s['last2'],_=coupled.reflect2(s,p,q,len(p));s['last1']=q.copy();s['present']=True;s['actual_events']+=1
        return None
    if 'education' in observed:
        if not commit:raise ValueError('education must be committed')
        old,x,colmap=observed['education'];coupled.acquire(I,old,x,colmap,previous=kind=='sequence',boundary=kind!='sequence');return None
    r=observed['result'];s=I.dyad_state
    if commit and s is not None and kind!='probe' and r['status']!='contradiction':
        a=r.get('actuality',{});s['last1']=np.array([a.get('b1',{}).get(str(i),0.) for i in range(len(I.symbols))]);s['last2']=a.get('b2',{});s['present']=True;s['actual_events']+=1
    return r
