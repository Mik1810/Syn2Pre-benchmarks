import numpy as np
from synpre import field
from synpre.primitives import reflect,realize
rng=np.random.default_rng(20261214)
err=0.
for _ in range(500):
 n=13;d=6;Y=rng.normal(size=(n,d));x=rng.normal(size=d);M=rng.random(d)>.5;m=rng.uniform(.1,10,n);T=.7
 E,ok=reflect(Y,x,M);w=m*np.exp(-(E-E.min())/(2*T));w/=w.sum();j,a,y=realize(Y,E,m,T)
 err=max(err,float(abs(w-a).max()),float(abs(y-w@Y).max()));assert j==E.argmin()
 mask=rng.random(n)>.4;a=field.reflect(-E,m,mask);assert np.all(a[~mask]==0)
 if mask.any():assert abs(a.sum()-1)<1e-14
 u=rng.integers(0,n,60);v=rng.integers(0,n,60);mass=rng.uniform(.1,5,60);prev=rng.random(n);prev[rng.random(n)<.3]=0;ev=rng.random(n);ev[rng.random(n)<.3]=0
 a,dst=field.temporal(u,v,mass,prev,ev,n);out=np.bincount(u,weights=mass,minlength=n);z=mass/out[u]*prev[u]*ev[v]
 if z.sum():z/=z.sum()
 err=max(err,float(abs(z-a).max()));assert np.allclose(dst,np.bincount(v,weights=z,minlength=n),atol=1e-14)
 assert np.allclose(dst,field.realize(a,np.eye(n)[v]),atol=1e-14)
assert err<1e-13
assert not field.reflect([-np.inf,-np.inf]).any()
print('PASS 500 randomized dense/sparse, hard/graded contraction cases; max error',err)
