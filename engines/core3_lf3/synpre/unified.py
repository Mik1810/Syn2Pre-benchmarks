"""One B2 population of experienced pairs of B1 actualities.
An actuality is a nonnegative normalized activation on B1 addresses. A B2
witness retains both distributions (not their flattened outer product).
The single-address representation is just a lossless sparse encoding.
"""
import json
import numpy as np
from . import field, plasticity


def normalized(a):
    a=np.asarray(a,float)
    if a.ndim!=1 or not np.isfinite(a).all() or np.any(a<0) or not a.sum()>0:
        raise ValueError('An actuality must have finite nonnegative nonzero activity')
    return a/a.sum()


def sparse(a):return [[int(i),float(a[i])] for i in np.flatnonzero(a)]


def key(source,destination):
    p,q=sparse(source),sparse(destination)
    if len(p)==len(q)==1:return f'{p[0][0]}:{q[0][0]}'
    return json.dumps([p,q],separators=(',',':'))


def endpoints(k):
    if not k.startswith('['):
        u,v=map(int,k.split(':'));return [[u,1.]],[[v,1.]]
    return json.loads(k)


def acquire(pop, source, destination):
    """One experience increments exactly one witness's mass. No tag or cap.
    Distributed states retain their geometry, including joint organization.
    """
    p,q=normalized(source),normalized(destination)
    if len(p)!=len(q):raise ValueError('Both actualities must share the B1 address space')
    k=key(p,q);pop[k]=plasticity.phi(pop.get(k,0.));return k


def reflect_realize(pop, source, evidence, n):
    """One normalized B2 actuality. Source marginal exposure M_u is acquired.
    For witness (p,q), response is sum(p_u s_u/M_u)*sum(q_v e_v).
    Phi contracts the destination distributions conditioned by the evidence.
    The singleton fast path is algebraically the same computation.
    """
    if not pop:return {},np.zeros(n)
    keys=list(pop);m=np.fromiter(pop.values(),float)
    source=np.asarray(source,float);evidence=np.asarray(evidence,float)
    if not any(k.startswith('[') for k in keys):
        uv=np.array([tuple(map(int,k.split(':'))) for k in keys]);u,v=uv.T
        out=field.realize(m,addresses=u,size=n)
        with np.errstate(divide='ignore'):
            logresponse=np.log(source[u])+np.log(evidence[v])
        a=field.reflect(logresponse,m/out[u]); dst=field.realize(a,addresses=v,size=n)
    else:
        rows=[endpoints(k) for k in keys];out=np.zeros(n)
        for mass,(p,q) in zip(m,rows):
            for i,w in p:out[i]+=mass*w
        ratio=np.divide(source,out,out=np.zeros(n),where=out>0)
        left=np.array([sum(w*ratio[i] for i,w in p) for p,q in rows]);right=np.array([sum(w*evidence[i] for i,w in q) for p,q in rows]);
        with np.errstate(divide='ignore'):
            a=field.reflect(np.log(left)+np.log(right),m)
        dst=np.zeros(n)
        for b,r,(_,q) in zip(a,right,rows):
            if b and r>0:
                for i,w in q:dst[i]+=b*w*evidence[i]/r
    return {k:float(w) for k,w in zip(keys,a) if w>0},dst


def _plastic_geometry(pop,source,evidence,n):
    keys=list(pop);m=np.fromiter(pop.values(),float)
    if not keys:return keys,m,None,None,None,None
    p=np.asarray(source,float);e=np.asarray(evidence,float)
    if not any(k.startswith('[') for k in keys):
        u,v=np.array([tuple(map(int,k.split(':'))) for k in keys]).T
        exposure=field.realize(m,addresses=u,size=n)
        left=p[u]/exposure[u];right=e[v]
        # Hellinger affinity to normalized source, destination evidence relative to its maximum.
        affinity1=np.sqrt(p[u]/max(p.sum(),np.finfo(float).tiny));affinity2=np.sqrt(e[v]/max(e.max(),np.finfo(float).tiny))
        rows=(u,v)
    else:
        rows=[endpoints(k) for k in keys];exposure=np.zeros(n)
        for mass,(a,b) in zip(m,rows):
            for i,w in a:exposure[i]+=mass*w
        ratio=np.divide(p,exposure,out=np.zeros(n),where=exposure>0)
        left=np.array([sum(w*ratio[i] for i,w in a) for a,b in rows]);right=np.array([sum(w*e[i] for i,w in b) for a,b in rows])
        pp=np.sqrt(p/max(p.sum(),np.finfo(float).tiny));ee=np.sqrt(e/max(e.max(),np.finfo(float).tiny))
        affinity1=np.array([sum(np.sqrt(w)*pp[i] for i,w in a) for a,b in rows]);affinity2=np.sqrt(right/max(e.max(),np.finfo(float).tiny))
    # bounded nonnegative distinction, not a novelty threshold
    q=2*(1-np.clip(np.stack([affinity1,affinity2],axis=1),0,1))
    with np.errstate(divide='ignore'):ell=np.log(left)+np.log(right)
    return keys,m,ell,q,rows,right

def plastic_reflect(pop,params,source,evidence,n):
    if not pop:return {},np.zeros(n),None
    if not params:
        a,r=reflect_realize(pop,source,evidence,n);return a,r,None
    keys,m,ell,q,rows,right=_plastic_geometry(pop,source,evidence,n)
    t=np.array([params.get(k,[0.,0.]) for k in keys]);e=np.asarray(evidence,float);s=np.asarray(source,float)
    # Exact singleton support bypasses graded correction, as B1 hard reflection does.
    exact=isinstance(rows,tuple) and np.count_nonzero(s)==1 and np.all((e==0)|(e==e.max()))
    if not exact:
        # An undisclosed destination is constant evidence and contributes no correction.
        mask=np.array([True,not np.all(e==e[0])]);ell=ell+((t-.5*np.expm1(plasticity.log_precision(t))*q)*mask).sum(1)
    a=field.reflect(ell,m);dst=np.zeros(n)
    if isinstance(rows,tuple):dst=field.realize(a,addresses=rows[1],size=n)
    else:
        for b,r,(_,d) in zip(a,right,rows):
            if b and r>0:
                for i,w in d:dst[i]+=b*w*e[i]/r
    return {k:float(w) for k,w in zip(keys,a) if w>0},dst,(keys,m,q,a)

def plastic_acquire(pop,params,p,q,k):
    # Lossless exact specialization: the observed singleton transition already
    # specifies its empirical mass. No graded parameters in that subspace.
    if not params and not k.startswith('[') and not any(z.startswith('[') for z in pop):return
    keys,m,ell,dist,rows,right=_plastic_geometry(pop,p,np.ones(len(p)),len(p))
    a,_,_=plastic_reflect(pop,params,p,np.ones(len(p)),len(p));prior=np.array([a.get(z,0.) for z in keys]);target=np.array([float(z==k) for z in keys])
    # Reverse boundary: same conditional exposure and same local contrast.
    if isinstance(rows,tuple):
        u,v=rows;out=field.realize(m,addresses=v,size=len(q));rev=q[v]/out[v];qr=2*(1-np.sqrt(q[v]))
    else:
        out=np.zeros(len(q))
        for mass,(_,b) in zip(m,rows):
            for i,w in b:out[i]+=mass*w
        ratio=np.divide(q,out,out=np.zeros_like(q),where=out>0)
        rev=np.array([sum(w*ratio[i] for i,w in b) for _,b in rows]);qr=2*(1-np.clip([sum(np.sqrt(w*q[i]) for i,w in b) for _,b in rows],0,1))
    t=np.array([params.get(z,[0.,0.]) for z in keys]);dist[:,1]=qr
    with np.errstate(divide='ignore'):logrev=np.log(rev)
    if not (isinstance(rows,tuple) and np.count_nonzero(q)==1):logrev+=t[:,1]-.5*np.expm1(plasticity.log_precision(t[:,1]))*qr
    reverse=field.reflect(logrev,m)
    updated = plasticity.psi(t, dist, np.stack([target-prior,target-reverse],axis=1), m[:,None])
    for z,old,new in zip(keys,t,updated):
        if np.any(old != new):
            if np.any(new):params[z]=new.tolist()
            else:params.pop(z,None)
