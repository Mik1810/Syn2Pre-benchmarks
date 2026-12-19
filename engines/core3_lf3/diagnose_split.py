import numpy as np, json
from pathlib import Path
from numpy.lib.stride_tricks import sliding_window_view
from synpre.coupled import soft


def calc(Y,X,target,method):
 s=Y[:,:X.shape[1]].std(0);s[s==0]=1
 A=Y[:,:X.shape[1]]/s;B=X/s
 D=((A[:,None,:]-A[None,:,:])**2).sum(-1);D[D<1e-14]=np.inf; near=D.min(1);near[~np.isfinite(near)]=1
 err=((B[:,None,:]-A[None,:,:])**2).sum(-1)
 if method=='global': q=err
 elif method=='neighbor':q=err/near
 elif method=='relative':q=err/np.min(near) # only test
 elif method=='query':q=err/np.maximum(np.partition(err,1,axis=1)[:,1:2],1e-14)
 elif method=='combined':q=err/np.sqrt(near*np.maximum(np.min(near),1e-14))
 elif method=='inverse':q=4*np.log(np.maximum(err,1e-16))
 elif method=='compact':q=err/near*4
 weights=np.array([soft(-.5*r) for r in q]);out=weights@Y[:,X.shape[1]:]
 return float(np.sqrt(np.mean((out-target)**2))),float(np.mean(1/(weights**2).sum(1)))
S=np.genfromtxt('school/experiments/data/sine_train.csv',delimiter=',',skip_header=1);T=np.genfromtxt('school/experiments/data/sine_test.csv',delimiter=',',skip_header=1)[:20]
R=sliding_window_view(np.fromstring(Path('lecture/data/real_train.txt').read_text(),sep=' '),4);Q=sliding_window_view(np.fromstring(Path('lecture/data/real_test.txt').read_text(),sep=' '),4)
for method in ['global','neighbor','relative','query','combined','inverse','compact']:
 print(method,calc(S,T[:,:1],T[:,1:],method),calc(R,Q[:,:3],Q[:,3:],method))
