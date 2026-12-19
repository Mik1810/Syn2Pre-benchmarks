"""Linux CPU resource audit. Run each mode in a separate process."""
from mnist_native import dataset, install, predict, DATA, ROOT
import sys, tempfile, shlex, resource, json, pickle
from pathlib import Path
import numpy as np

def peak():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024

def measure(name, out):
    if name == 'SynPre':
        from syn2lab import Syn2Lab
        from unified_lab import Controller
    elif name == 'SVM':
        from sklearn.svm import SVC
    elif name in ['MLP','CNN']:
        import torch
        from torch import nn
        torch.set_num_threads(3)
        torch.manual_seed(0)
    x,y,z,t=dataset()
    q=z[0].reshape(-1)/255
    base=peak()
    if name=='SynPre':
        machine=install(x,y)
        guess=predict(machine,y,z[0])
        mem=peak()
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'session.json'
            lab=Syn2Lab(Path(temp)/'empty.json', max_witnesses=60000)
            lab.o.install(machine.instructions['digits'])
            Controller(lab).control(':save '+shlex.quote(str(path)))
            size=path.stat().st_size
            assert size>180000000
    elif name=='1NN':
        a=x.reshape(len(x),784)/255
        guess=y[np.argmin(((a-q)**2).sum(1))]
        mem=peak()
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'data.npz'
            np.savez(path,x=a,y=y.astype(int))
            size=path.stat().st_size
    elif name=='SVM':
        clf=SVC(C=10,gamma='scale',cache_size=1500).fit(x.reshape(len(x),784)/255,y.astype(int))
        guess=clf.predict(q[None])[0]
        mem=peak()
        size=len(pickle.dumps(clf,protocol=5))
    else:
        a=torch.tensor(x/255,dtype=torch.float32)
        b=torch.tensor(y,dtype=torch.long)
        if name=='MLP':
            net=nn.Sequential(nn.Flatten(),nn.Linear(784,256),nn.ReLU(),
                              nn.Linear(256,128),nn.ReLU(),nn.Linear(128,10))
        else:
            net=nn.Sequential(nn.Unflatten(1,(1,28)),nn.Conv2d(1,32,3,padding=1),
                nn.ReLU(),nn.MaxPool2d(2),nn.Conv2d(32,64,3,padding=1),nn.ReLU(),
                nn.MaxPool2d(2),nn.Flatten(),nn.Linear(64*49,128),nn.ReLU(),nn.Linear(128,10))
        opt=torch.optim.Adam(net.parameters(),lr=.001)
        for epoch in range(12 if name=='MLP' else 10):
            for ids in torch.randperm(len(a)).chunk((len(x)+127)//128):
                opt.zero_grad()
                nn.functional.cross_entropy(net(a[ids]),b[ids]).backward()
                opt.step()
        with torch.inference_mode():
            guess=net.eval()(torch.tensor(q.reshape(1,28,28),dtype=torch.float32)).argmax().item()
        mem=peak()
        path=out/(name+'.pt')
        torch.save(net.state_dict(),path)
        size=path.stat().st_size
    info=dict(model=name,baseline=base,peak_MiB=mem,including_save_MiB=peak(),bytes=size,first_prediction=int(guess))
    print(info,flush=True)
    (out/(name+'.json')).write_text(json.dumps(info,indent=2))

if __name__=='__main__':
    out=Path(sys.argv[2]).resolve()
    out.mkdir(exist_ok=True,parents=True)
    measure(sys.argv[1],out)
