"""MNIST. One original School 04 execution per image, deterministic restart."""
from pathlib import Path
import csv, hashlib, sys, time, os, json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/02_digits/mnist"
SCHOOL = ROOT.parent / "engines" / "school04"
sys.path.insert(0, str(SCHOOL))
from synpre import BipolarOS, Instruction, Core
assert Path(sys.modules[Core.__module__].__file__).resolve() == SCHOOL / "synpre/core.py"
STEPS = {"original": (0,0), "left1": (0,-1), "right1": (0,1), "left3": (0,-3),
         "right3": (0,3), "left5": (0,-5), "right5": (0,5), "up3": (-3,0), "down3": (3,0)}

def dataset():
    path = DATA / "mnist.npz"
    if not path.exists():
        from urllib.request import urlretrieve
        urlretrieve("https://storage.googleapis.com/tensorflow/tf-keras-datasets/mnist.npz", path)
    assert hashlib.sha256(path.read_bytes()).hexdigest()=="731c5ac602752760c8e48fbffcf8c3b850d9dc2a2aedcf2cc48468fc17b673d1"
    with np.load(path) as f:
        return tuple(f[k] for k in ("x_train","y_train","x_test","y_test"))

def move(image, step):
    dy,dx = STEPS[step]
    padded = np.pad(image,5)
    return padded[5-dy:33-dy,5-dx:33-dx]

def order(target):
    rng = np.random.default_rng(42)
    groups = [rng.permutation(np.flatnonzero(target==k)) for k in range(10)]
    return [int(g[i]) for i in range(max(map(len,groups))) for g in groups if i<len(g)]

def install(x,y):
    lab = BipolarOS()
    lab.install(Instruction("digits",x.reshape(len(x),784)/255,y[:,None],list(range(len(y)))))
    return lab

def predict(lab, labels, image):
    # The original benchmark uses a scalar label for each training image.
    result = lab.execute("digits", minus=image.ravel()/255, temperature=.5)
    return int(np.bincount(labels, weights=result["weights"], minlength=10).argmax())

def run(folder, worker=0, workers=1):
    import fcntl
    folder.mkdir(exist_ok=True,parents=True)
    file = folder / f"part{worker}.csv"
    lock = (folder/f"worker{worker}.lock").open("w")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    x,y,z,t = dataset()
    lab = install(x,y)
    done=set()
    if file.exists():
        with file.open() as stream:
            for row in csv.DictReader(stream):
                done.add((int(row["id"]),row["step"]))
    start=time.monotonic()
    n=0
    with file.open("a",buffering=1) as stream:
        writer=csv.writer(stream,lineterminator="\n")
        if not file.stat().st_size: writer.writerow(["id","step","truth","prediction"])
        for i in order(t)[:500][worker::workers]:
            for step in STEPS:
                if (i,step) in done: continue
                label=predict(lab,y,move(z[i],step))
                writer.writerow([i,step,int(t[i]),label])
                n+=1
                if n%50==0: print(worker,len(done)+n,round((time.monotonic()-start)/n,3),flush=True)

if __name__=="__main__":
    run(Path(sys.argv[1]),*map(int,sys.argv[2:]))
