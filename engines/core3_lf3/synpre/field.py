"""One witness response/contraction law, dense or sparse.
A zero response excludes a witness; finite log response grades it.
"""
import numpy as np


def reflect(log_response, mass=None, admissible=None):
    z=np.asarray(log_response,float).copy()
    if mass is not None:
        with np.errstate(divide='ignore'):
            z+=np.log(np.asarray(mass,float))
    if admissible is not None:z[~np.asarray(admissible,bool)]=-np.inf
    valid=np.isfinite(z);a=np.zeros_like(z)
    if not valid.any():return a
    a[valid]=np.exp(np.clip(z[valid]-z[valid].max(),-745,0))
    return a/a.sum()


def realize(a, Y=None, *, addresses=None, size=None):
    a=np.asarray(a,float)
    if addresses is None:return a@Y
    return np.bincount(np.asarray(addresses,int),weights=a,minlength=size)


def temporal(source,destination,mass,previous,evidence,n):
    """B2 reflection on source actuality and destination evidence; phi projects.
    Outgoing masses are conditional on source, as in Core 03. Sparse endpoint
    addresses replace dense one-hot maps. Exact zeros and graded responses coexist.
    """
    u=np.asarray(source,int);v=np.asarray(destination,int);m=np.asarray(mass,float)
    if not len(m):return np.zeros(0),np.zeros(n)
    outgoing=realize(m,addresses=u,size=n)
    with np.errstate(divide='ignore'):
        z=np.log(np.asarray(previous)[u])+np.log(np.asarray(evidence)[v])
    a=reflect(z,m/outgoing[u]);return a,realize(a,addresses=v,size=n)

