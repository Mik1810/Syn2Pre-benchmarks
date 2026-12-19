"""Four candidate physical operations; NumPy executable semantic model.
No claim that general contraction or exact search has constant hardware cost.
"""
import numpy as np
from . import field

def reflect(Y, v, mask, cost=0., tolerance=0., *, fused=False):
    """Residual and hard compatibility from the same observation."""
    yy=Y[:,mask]; vv=v[mask]; d=yy-vv
    e=(np.maximum(0,(yy*yy).sum(1)+vv@vv-2*yy@vv) if fused else (d*d).sum(1))+cost
    ok=np.max(np.abs(d),axis=1)<=tolerance if mask.any() else np.ones(len(Y),bool)
    return e,ok

def realize(Y, E, mass, temperature):
    """Min-energy selection plus normalized weighted contraction."""
    j=int(np.argmin(E)); w=field.reflect(-(E-E[j])/(2*temperature),mass)
    return j,w,field.realize(w,Y)

def bind(left, right, tolerance):
    """Shared compatibility detector over a Cartesian product; stream pairs."""
    mask=np.ones(right.shape[1],bool)
    for i,a in enumerate(left):
        _,ok=reflect(right,a,mask,tolerance=tolerance)
        for j in np.flatnonzero(ok): yield i,int(j)

def consolidate(Y, cost, mass):
    """Exact contraction onto classes of identical endpoint and cost keys."""
    groups={}
    for i,key in enumerate(np.c_[Y,cost]): groups.setdefault(tuple(key),[]).append(i)
    g=list(groups.values()); return g,np.array([mass[v].sum() for v in g])

def adapt(C, residual, f=None, eta=.2):
    """Local residual update; scalar unit feature for explicit realizations."""
    C+=eta*residual if f is None else eta*np.outer(residual,f)/len(f)
