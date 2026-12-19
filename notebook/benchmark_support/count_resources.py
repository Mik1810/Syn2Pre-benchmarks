"""Independent CPU workers for the two object-counting experiments on slide 34."""
import gc
import hashlib
import json
import os
from pathlib import Path
import pickle
import platform
import subprocess
import sys
import threading
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
CASES = {32: "04/base_42", 64: "04/64_5_42"}
MODELS = ("Syn2Pre", "LF3", "CNN")


def compare(side, folder, *, smoke=False, models=MODELS):
    """Run sequentially, with one clean interpreter per model."""
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", PYTHONHASHSEED="42",
               OMP_NUM_THREADS="4", MKL_NUM_THREADS="4", OPENBLAS_NUM_THREADS="4")
    rows = []
    for model in models:
        path = Path(folder) / f"{side}_{model}.json"
        if path.exists() and not smoke:
            row = json.loads(path.read_bytes())
            assert (row["side"], row["model"], row["smoke"]) == (side, model, False)
            print(f"{side} x {side} | {model} | completed earlier in this run", flush=True)
        else:
            print(f"{side} x {side} | {model} | fitting and testing", flush=True)
            cmd = [sys.executable, "-B", "-m", "benchmark_support.count_resources",
                   str(side), model, str(int(smoke))]
            result = subprocess.run(cmd, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(result.stdout)
            row = json.loads(result.stdout.strip().splitlines()[-1])
            if not smoke:
                tmp = path.with_suffix(".writing")
                tmp.write_text(json.dumps(row, indent=2), encoding="utf-8")
                tmp.replace(path)
        if rows and row["split_sha256"] != rows[0]["split_sha256"]:
            raise ValueError("Inputs or test order differ between workers")
        rows.append(row)
        print(f"  Fit {row['fit_s']:.2f} s, test {row['test_s']:.2f} s", flush=True)
    return rows


def json_size(key, module):
    """Native School 04 :save size of the Syn2Pre training table, without timing."""
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", PYTHONHASHSEED="42",
               OMP_NUM_THREADS="4", MKL_NUM_THREADS="4", OPENBLAS_NUM_THREADS="4")
    cmd = [sys.executable, "-B", "-m", f"benchmark_support.{module}", str(key), "Syn2Pre", "0", "1"]
    result = subprocess.run(cmd, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(result.stdout)
    return json.loads(result.stdout.strip().splitlines()[-1])


def native_json(info, fit, bind, test):
    """Write the fitted table with the original :save command and reload it."""
    import shlex
    import tempfile
    import synpre
    from syn2lab import Syn2Lab
    from unified_lab import Controller
    table = fit()
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        path = (temp / "session.json").resolve()
        lab = Syn2Lab(temp / "empty.json")
        lab.o.install(table)
        Controller(lab).control(":save " + shlex.quote(str(path)))
        size = path.stat().st_size
        restored = synpre.BipolarOS.load(path).instructions["images"]
        info["first_prediction"] = bind(restored)(test[0])
    info.update(json_bytes=size, json_MiB=size / 2**20)
    return info


def nearest_neighbor(features, x, y):
    """1-NN on the same scaled pixels as Syn2Pre, ties broken by training order."""
    from sklearn.neighbors import KNeighborsClassifier
    def fit():
        return KNeighborsClassifier(n_neighbors=1, algorithm="brute", n_jobs=1).fit(features(x), y)
    def bind(model):
        def predict(image):
            return int(model.predict(features(image[None]))[0])
        return predict
    return fit, bind


def measured(fn):
    import psutil
    process = psutil.Process()
    def rss():
        return process.memory_info().rss / 2**20
    stop = threading.Event()
    gc.collect()
    baseline = rss()
    samples = [baseline]
    def sample():
        while not stop.wait(.005):
            samples.append(rss())
    sampler = threading.Thread(target=sample)
    sampler.start()
    try:
        start = perf_counter()
        value = fn()
        seconds = perf_counter() - start
        samples.append(rss())
    finally:
        stop.set()
        sampler.join()
    return value, seconds, baseline, max(samples)


def worker(side, model, smoke, json_only=False):
    import numpy as np
    import torch
    from threadpoolctl import threadpool_limits
    from . import image_models as im
    im.device = "cpu"
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    torch.set_float32_matmul_precision("high")
    cfg = dict(im.cases())[CASES[side]]
    (test, truth), (train, validation) = im.datasets(cfg, True)
    # Recover original uint8 RGB values from the CNN loader before timing.
    def raw(pair):
        x, y = pair
        return x.permute(0, 2, 3, 1).mul(255).round().byte().numpy(), y.numpy()
    x, y = raw(train)
    vx, vy = raw(validation)
    del train, validation
    assert x.shape == (1200, side, side, 3) and len(test) == {32:512, 64:256}[side]
    if smoke:
        x, y, vx, vy, test, truth = (a[:n].copy() for a, n in
                                     zip((x,y,vx,vy,test,truth), (8,8,4,4,4,4)))
        im.VALIDATION_PATIENCE = 1
        im.LOSS_MIN_DELTA = 100
    digest = hashlib.sha256()
    for a in (x, y, vx, vy, test, truth):
        digest.update(a.tobytes())
    info = dict(side=side, model=model, smoke=smoke, seed=42, train=len(y), test=len(test),
                split_sha256=digest.hexdigest(), python=sys.version, torch=str(torch.__version__),
                numpy=np.__version__, platform=platform.platform(), threads=4, batch_size=1)
    if model == "CNN":
        # Match time_cnn.py by importing AdamW's lazy dependencies before timing.
        torch.optim.AdamW(im.cnn(5).parameters())
        def fit():
            net, epochs = im.fit(5, 42, im.inputs((x, y)), im.inputs((vx, vy)), training_only=True)
            info["epochs"] = epochs
            return net.eval()
        def bind(net):
            @torch.inference_mode()
            def predict(image):
                return int(net(im.pixels(image[None])).argmax(1).item())
            return predict
    elif model == "1-NN":
        fit, bind = nearest_neighbor(lambda a: a.reshape(len(a), -1).astype(float) / 255, x, y)
    else:
        if model == "LF3":
            core = ROOT.parent / "engines" / "core3_lf3"
            sys.path.insert(0, str(core))
            from .lf3_relations import educate
            options = {}
        else:
            from .setup import prepare, SCHOOL
            prepare()
            core = SCHOOL
            from synpre import Instruction
            options = dict(temperature=10. if side == 32 else 30.)
        import synpre
        assert Path(synpre.__file__).resolve().is_relative_to(core)
        info["core"] = str(synpre.__file__)
        def fit():
            inputs = x.reshape(len(x), -1).astype(float) / 255
            targets = np.eye(5)[y]
            if model == "LF3":
                table = educate("images", inputs, targets)
            else:
                table = Instruction("images", inputs, targets, list(range(len(x))))
            machine = synpre.BipolarOS()
            machine.install(table)
            return machine.instructions["images"]
        def bind(table):
            machine = synpre.BipolarOS()
            machine.install(table)
            def predict(image):
                row = image.reshape(-1).astype(float) / 255
                out = machine.execute("images", minus=row, **options)
                if model == "LF3" and out.get("temperature_source") != "acquired_psi":
                    raise ValueError("Expected LF3 acquired temperature")
                return int(np.argmax(out["plus"]))
            return predict

    if json_only:
        assert model == "Syn2Pre"
        return native_json(info, fit, bind, test)
    return profile_model(info, fit, bind, x[0], test, truth)


def profile_model(info, fit, bind, warmup, test, truth):
    """Common timing, process RSS and serialization boundaries for 02, 04 and 05."""
    import numpy as np
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=4):
        state, info["fit_s"], info["fit_base_MiB"], info["fit_peak_MiB"] = measured(fit)
        predict = bind(state)
        predict(warmup)  # Warm up on a training image, never on a test query.
        def evaluate():
            answers, times = [], []
            for image in test:
                start = perf_counter()
                answers.append(predict(image))
                times.append(1000 * (perf_counter() - start))
            return answers, times
        (answers, times), info["test_s"], info["test_base_MiB"], info["test_peak_MiB"] = measured(evaluate)
        payload = pickle.dumps(state, protocol=5)
        assert bind(pickle.loads(payload))(test[0]) == answers[0]
    info.update(correct=int(np.sum(truth == answers)), median_ms=float(np.median(times)),
                p95_ms=float(np.percentile(times, 95)), saved_MiB=len(payload)/2**20,
                predictions=answers, latency_ms=times)
    return info


if __name__ == "__main__":
    print(json.dumps(worker(int(sys.argv[1]), sys.argv[2], bool(int(sys.argv[3])),
                            len(sys.argv) > 4 and bool(int(sys.argv[4])))))
