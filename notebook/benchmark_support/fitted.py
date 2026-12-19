"""Fitted estimators are local to this notebook. Only use trusted local caches."""
from pathlib import Path
import os
import hashlib
import joblib
import numpy as np
import sklearn
import torch

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "models" / "fits"
events = []

def save(path, write):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    try:
        write(tmp)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def cached(key, signature, train):
    fingerprint = joblib.hash((signature, sklearn.__version__, np.__version__))
    path = CACHE / f"{key}-{fingerprint[:16]}.joblib"
    if path.exists():
        events.append((key, "loaded"))
        return joblib.load(path)
    fitted = train()
    save(path, lambda tmp: joblib.dump(fitted, tmp))
    events.append((key, "trained"))
    return fitted

def fit(key, estimator, x, y):
    return cached(key, (repr(estimator), x, y), lambda: estimator.fit(x, y))

def weights(key, model, train, signature=None, provided=None):
    path = CACHE / f"{key}-{joblib.hash(signature)[:16]}.pt"
    if provided is not None and provided.exists():
        path = provided
    if path.exists():
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        events.append((key, "loaded"))
    else:
        train(model)
        save(path, lambda tmp: torch.save(model.state_dict(), tmp))
        events.append((key, "trained"))
    return model.eval()

def mnist_svm(x, y):
    from sklearn.svm import SVC
    return cached("02/mnist_svm", ("rbf",10,x,y),
        lambda: SVC(C=10, gamma="scale", cache_size=1500).fit(x.reshape(len(x),784)/255,y.astype(int)))

from sklearn.neural_network import MLPClassifier
from torch import nn
from numpy.lib.stride_tricks import sliding_window_view

def digit_scores(x, y, tr, va, te, tests, visible):
    from sklearn.svm import SVC
    import pandas as pd
    results = []
    for group, mask in [('full', np.ones(64, bool)), ('checkerboard', visible)]:
        def select():
            candidates = [SVC(C=a).fit(x[tr][:,mask], y[tr]) for a in (1,10,100)]
            return max(candidates, key=lambda model: model.score(x[va][:,mask], y[va]))
        svm = cached('02/' + group + '_svm', (x[tr],y[tr],x[va],y[va],mask), select)
        for mode, images in tests.items():
            if (mode == 'checkerboard') == (group == 'checkerboard'):
                accuracy = np.mean(svm.predict(images.reshape(len(te),64)[:,mask]) == y[te])
                results.append(['SVM-RBF', mode, 100*accuracy])
        for name in ('MLP','CNN'):
            for seed in range(5):
                torch.manual_seed(seed)
                def train(net):
                    train_digit(net, x[tr]*mask, y[tr], x[va]*mask, y[va])
                net = weights(f"02/{group}_{name}_{seed}", network(name), train,
                              (x[tr],y[tr],x[va],y[va],mask))
                for mode, images in tests.items():
                    if (mode == 'checkerboard') != (group == 'checkerboard'):
                        continue
                    with torch.no_grad():
                        q = torch.tensor(images.reshape(len(te),64)*mask, dtype=torch.float)
                        results.append([name,mode,100*np.mean(net(q).argmax(1).numpy()==y[te])])
    return pd.DataFrame(results, columns=['model','mode','accuracy']).pivot_table(
        index='model', columns='mode', values='accuracy')

def threshold_models(x, test, seed, n):
    from sklearn.linear_model import LogisticRegression
    for name, estimator in [
        ("Logistic regression", LogisticRegression(max_iter=1000)),
        ("MLP", MLPClassifier(hidden_layer_sizes=(32,16), random_state=seed,
                              early_stopping=True, n_iter_no_change=30, max_iter=500))]:
        model = fit(f"07/{name}_{seed}_{n}", estimator, x[:n]/7, (x[:n].sum(1)>=28).astype(int))
        yield name, model.predict_proba(test/7)

def hmm_predict(x, steps, seed, rate):
    from hmmlearn.hmm import CategoricalHMM
    def train():
        model = CategoricalHMM(n_components=7, n_features=7, n_iter=50,
            init_params="", random_state=int(seed), emissionprob_prior=1.01, transmat_prior=1.01)
        model.emissionprob_ = .9*np.eye(7) + .1/7
        model.startprob_ = np.full(7, 1/7)
        model.transmat_ = np.full((7,7), 1/7)
        model.fit(x[:384,None])
        return model.emissionprob_, model.transmat_
    E,T = cached(f"08/hmm_{rate}_{seed}", x[:384], train)
    # Condition on the two most recent readings, as in the sensor experiment.
    state = E[:, x[steps-2]].T / 7
    state = (state @ T) * E[:, x[steps-1]].T
    state /= state.sum(1,keepdims=True)
    return (state @ T @ E).argmax(1)

def delayed_scores(x,k,seed):
    inputs = torch.tensor(np.stack([x[t-k:t] for t in range(384,480,2)]),dtype=torch.long)
    data = torch.tensor(sliding_window_view(x[:384], k+1).copy(),dtype=torch.long)
    def train(model):
        opt = torch.optim.Adam(model.parameters(),lr=.01)
        for _ in range(100):
            opt.zero_grad()
            loss = nn.functional.cross_entropy(model(data[:,:-1]), data[:,-1])
            loss.backward()
            opt.step()
    for name in ("LSTM","Transformer"):
        torch.manual_seed(seed)
        model = weights(f"09/{name}_{k}_{seed}", SequenceModel(name,k,2), train,x[:384])
        with torch.no_grad():
            yield name, np.mean(model(inputs).argmax(1).numpy() == x[384:480:2])

def train_mnist(model, name, x, y):
    images = torch.tensor(x/255,dtype=torch.float32)
    labels = torch.tensor(y,dtype=torch.long)
    opt = torch.optim.Adam(model.parameters(),lr=.001)
    for _ in range(12 if name == "MLP" else 10):
        for ids in torch.randperm(len(images)).chunk((len(x)+127)//128):
            opt.zero_grad()
            nn.functional.cross_entropy(model(images[ids]),labels[ids]).backward()
            opt.step()

def network(name):
    if name == "MLP":
        return nn.Sequential(nn.Linear(64,128), nn.ReLU(), nn.Linear(128,64),
                             nn.ReLU(), nn.Linear(64,10))
    return nn.Sequential(nn.Unflatten(1,(1,8,8)),
                         nn.Conv2d(1,16,3,padding=1),nn.ReLU(),
                         nn.Conv2d(16,32,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),
                         nn.Flatten(),nn.Linear(512,64),nn.ReLU(),nn.Linear(64,10))

def train_digit(net,x,y,v,labels):
    opt = torch.optim.Adam(net.parameters(),lr=.002)
    loss = nn.CrossEntropyLoss()
    x,y,v,labels = [torch.as_tensor(a,dtype=t) for a,t in
                    zip([x,y,v,labels],[torch.float,torch.long,torch.float,torch.long])]
    best = float("inf")
    for epoch in range(40):
        for ids in torch.randperm(len(x)).chunk(10):
            opt.zero_grad()
            loss(net(x[ids]),y[ids]).backward()
            opt.step()
        with torch.no_grad():
            score = loss(net(v),labels).item()
            if score < best:
                best,step = score,epoch+1
                state = {k:a.clone() for k,a in net.state_dict().items()}
    net.load_state_dict(state)


class SequenceModel(nn.Module):
    def __init__(self, kind, h, symbols):
        super().__init__()
        self.kind = kind
        self.embedding = nn.Embedding(symbols, 16)
        if kind == "LSTM":
            self.block = nn.LSTM(16, 16, batch_first=True)
        else:
            self.position = nn.Parameter(torch.randn(h, 16))
            self.block = nn.TransformerEncoderLayer(
                d_model=16, nhead=2, dim_feedforward=32, dropout=0, batch_first=True)
        self.output = nn.Linear(16, symbols)

    def forward(self, x):
        values = self.embedding(x)
        if self.kind == "LSTM":
            states, _ = self.block(values)
        else:
            states = self.block(values + self.position)
        return self.output(states[:, -1])

