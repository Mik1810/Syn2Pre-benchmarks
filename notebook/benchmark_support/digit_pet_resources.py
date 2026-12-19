"""CPU resource comparisons for the reduced MNIST and pet experiments."""
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

from .count_resources import ROOT, MODELS, profile_model, native_json, nearest_neighbor

SEEDS = (42,)  # one augmented run per configuration; earlier plan used 42, 43 and 44
CASES = ["02_mnist", "05_base"] + [f"05_{c}_{seed}" for c in "DE" for seed in SEEDS]
STEPS = dict(original=(0,0),left1=(0,-1),right1=(0,1),left3=(0,-3),right3=(0,3),
             left5=(0,-5),right5=(0,5),up3=(-3,0),down3=(3,0))


def compare(case, folder, *, smoke=False, models=MODELS):
    if case not in CASES:
        raise ValueError(case)
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", PYTHONHASHSEED="42",
               OMP_NUM_THREADS="4", MKL_NUM_THREADS="4", OPENBLAS_NUM_THREADS="4")
    rows = []
    for model in models:
        path = Path(folder) / f"{case}_{model}.json"
        if path.exists() and not smoke:
            row = json.loads(path.read_bytes())
            assert (row["case"], row["model"], row["smoke"]) == (case, model, False)
            print(case, model, "completed earlier in this run")
        else:
            print(case, model, "fitting and testing", flush=True)
            cmd = [sys.executable, "-B", "-m", "benchmark_support.digit_pet_resources",
                   case, model, str(int(smoke))]
            result = subprocess.run(cmd, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(result.stdout)
            row = json.loads(result.stdout.strip().splitlines()[-1])
        if rows and row["split_sha256"] != rows[0]["split_sha256"]:
            raise ValueError("Different training data or test order")
        if not smoke and not path.exists():
            tmp = path.with_suffix(".writing")
            tmp.write_text(json.dumps(row, indent=2), encoding="utf-8")
            tmp.replace(path)
        print(f"  Fit {row['fit_s']:.2f} s, test {row['test_s']:.2f} s", flush=True)
        rows.append(row)
    return rows


def digits():
    import numpy as np
    folder = ROOT / "data/02_digits/mnist"
    with np.load(folder/"mnist.npz") as data:
        x, y = data["x_train"][:5000].copy(), data["y_train"][:5000].copy()
        z, t = data["x_test"], data["y_test"]
    with (folder/"native.csv").open() as f:
        rows = list(csv.DictReader(f))
    ids = [int(r["id"]) for r in rows]
    groups = [r["step"] for r in rows]
    assert len(set(ids)) == 500 and len(set(zip(ids, groups))) == len(rows) == 4500
    assert np.array_equal(t[ids], [int(r["truth"]) for r in rows])
    def shifted(i, step):
        dy, dx = STEPS[step]
        return np.pad(z[i],5)[5-dy:33-dy,5-dx:33-dx]
    test = np.stack([shifted(i,s) for i,s in zip(ids,groups)])
    return x, y, test, t[ids], groups


def worker(case, model, smoke, json_only=False):
    import numpy as np
    import torch
    from torch import nn
    from . import image_models as im
    im.device = "cpu"
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    mnist = case == "02_mnist"
    augmented = case.startswith(("05_D", "05_E"))
    seed = int(case[-2:]) if augmented else (0 if mnist else 42)
    temperature = .5 if mnist else 30.
    if mnist:
        x, y, test, truth, groups = digits()
        if smoke:
            x,y = x[:8].copy(), y[:8].copy()
        vx,vy = x[:0],y[:0]
    else:
        torch.set_float32_matmul_precision("high")
        n = 800 if case.startswith("05_E") else 400
        if augmented:
            with (im.PETS/"results.csv").open(encoding="utf-8-sig") as f:
                temperature, = [float(r["temperature"]) for r in csv.DictReader(f)
                                if r["temperature"] and r["case"] == case[3] and int(r["seed"]) == seed]
        with np.load(im.PETS/"photos.npz") as data:
            raw = data["x32"]
        labels = np.load(im.PETS/"labels.npy")
        ids = np.arange(n)
        if smoke:
            ids = np.concatenate([np.flatnonzero(labels[:n]==k)[:4] for k in (0,1)])
        x, y = raw[ids], labels[ids]
        vx, vy = raw[2752:2880].copy(), labels[2752:2880].copy()
        test, truth = raw[-480:].copy(), labels[-480:].copy()
        del raw
        groups = ["seen"]*240 + ["unseen"]*240
        if augmented:
            # Generate the same five views once per worker, outside both timers.
            views = im.variants(im.pixels(x), seed)
            x = views.permute(0,2,3,1).mul(255).round().byte().contiguous().numpy()
            y = np.tile(y,5)
            del views
    if smoke:
        test, truth, groups = test[:4].copy(), truth[:4].copy(), groups[:4]
        im.VALIDATION_PATIENCE = 1
        im.LOSS_MIN_DELTA = 100
    digest = hashlib.sha256()
    for a in (x,y,vx,vy,test,truth):
        digest.update(a.tobytes())
    info = dict(case=case, model=model, smoke=smoke, seed=seed, train=len(y), test=len(test),
                split_sha256=digest.hexdigest(), python=sys.version, torch=str(torch.__version__),
                numpy=np.__version__, platform=platform.platform(), threads=4, batch_size=1)
    if model == "CNN":
        torch.optim.AdamW(im.cnn(2).parameters())
        if mnist:
            from .fitted import train_mnist
        def fit():
            if mnist:
                torch.manual_seed(seed)
                net = nn.Sequential(nn.Unflatten(1,(1,28)),nn.Conv2d(1,32,3,padding=1),
                    nn.ReLU(),nn.MaxPool2d(2),nn.Conv2d(32,64,3,padding=1),nn.ReLU(),
                    nn.MaxPool2d(2),nn.Flatten(),nn.Linear(64*49,128),nn.ReLU(),nn.Linear(128,10))
                train_mnist(net, "CNN", x, y)
                epochs = 10
            elif augmented:
                # im.train uses the final 608 rows for 128 validation and 480 test
                # slots. With training_only=True the test slots are never read.
                n = len(y)//5
                clean = np.concatenate((x[:n],vx,np.zeros_like(vx, shape=(480,32,32,3))))
                labels = np.concatenate((y[:n],vy,np.zeros(480,dtype=y.dtype)))
                net, epochs = im.train(im.pixels(x),torch.tensor(y,dtype=torch.long),
                                       im.pixels(clean),torch.tensor(labels,dtype=torch.long),
                                       seed,training_only=True)
            else:
                net, epochs = im.fit(2,seed,im.inputs((x,y)),im.inputs((vx,vy)),training_only=True)
            info["epochs"] = epochs
            return net.eval()
        def bind(net):
            @torch.inference_mode()
            def predict(image):
                data = torch.tensor(image[None]/255,dtype=torch.float32) if mnist else im.pixels(image[None])
                return int(net(data).argmax(1).item())
            return predict
    elif model == "1-NN":
        def features(batch):
            if augmented:
                batch = batch.transpose(0,3,1,2)
            return batch.reshape(len(batch),-1).astype(float)/255
        fit, bind = nearest_neighbor(features, x, y)
    else:
        if model == "LF3":
            core = ROOT.parent/"engines"/"core3_lf3"
            sys.path.insert(0,str(core))
            from .lf3_relations import educate
            from synpre import field
            options = {}
        else:
            from .setup import prepare, SCHOOL
            prepare()
            core = SCHOOL
            from synpre import Instruction
            options = dict(temperature=temperature)
            info["temperature"] = temperature
        import synpre
        assert Path(synpre.__file__).resolve().is_relative_to(core)
        info["core"] = str(synpre.__file__)
        def features(batch):
            if augmented:
                batch = batch.transpose(0,3,1,2)
            return batch.reshape(len(batch),-1).astype(float)/255
        def fit():
            inputs = features(x)
            targets = y[:,None].astype(float) if mnist else np.eye(2)[y]
            if model == "LF3":
                table = educate("images",inputs,targets)
            else:
                table = Instruction("images",inputs,targets,list(range(len(y))))
            machine = synpre.BipolarOS()
            machine.install(table)
            return machine.instructions["images"]
        def bind(table):
            machine = synpre.BipolarOS()
            machine.install(table)
            def predict(image):
                out = machine.execute("images",minus=features(image[None])[0],**options)
                if model == "LF3" and out.get("temperature_source") != "acquired_psi":
                    raise ValueError("Expected LF3 acquired temperature")
                if mnist:
                    addresses = table.plus[:,0].astype(int)
                    if model == "LF3":
                        votes = field.realize(out["dyad"]["b1"],addresses=addresses,size=10)
                    else:
                        votes = np.bincount(addresses,weights=out["weights"],minlength=10)
                    return int(np.argmax(votes))
                return int(np.argmax(out["plus"]))
            return predict
    if json_only:
        assert model == "Syn2Pre"
        return native_json(info,fit,bind,test)
    row = profile_model(info,fit,bind,x[0],test,truth)
    correct = truth == row["predictions"]
    row["accuracy_by_group"] = {g:float(correct[np.asarray(groups)==g].mean()*100)
                                for g in dict.fromkeys(groups)}
    return row


if __name__ == "__main__":
    print(json.dumps(worker(sys.argv[1],sys.argv[2],bool(int(sys.argv[3])),
                            len(sys.argv) > 4 and bool(int(sys.argv[4])))))
