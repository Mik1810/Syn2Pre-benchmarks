"""Time the CPU checkpoints and memory models. Run time_cnn first."""
import json
import sys
from time import perf_counter
from statistics import median

from .time_cnn import im, torch, OUT, KEYS
import numpy as np
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(im.ROOT.parent / 'engines' / 'school04'))
from synpre import BipolarOS, Instruction


def timed(fn, repeats=3):
    runs = []
    for _ in range(repeats):
        start = perf_counter()
        result = fn()
        runs.append(perf_counter() - start)
    return result, median(runs)


def distances(x, norms, q):
    return np.maximum(0, (q*q).sum(1)[:,None] + norms - 2*(q @ x.T))


def measure(key, weights=OUT, include_school=True):
    cfg = dict(im.cases())[key]
    path = weights / key
    fit = json.loads(path.with_suffix('.json').read_bytes())
    (raw, truth), data = im.datasets(cfg, True)
    augmented = key == '05/I_42'
    images, labels = data[:2] if augmented else data[0]
    x = images.flatten(1).mul(255).round().byte().numpy().astype(float)/255
    y = labels.numpy()
    q = raw.transpose(0,3,1,2).reshape(len(raw),-1).astype(float)/255
    temp = 10. if key == '04/base_42' else 30.
    classes = cfg.get('red', 2)
    results = []

    def report(name, setup, predict, queries, **extra):
        predict(queries[:1])
        _, single = timed(lambda: predict(queries[:1]), 5)
        pred, elapsed = timed(lambda: predict(queries), 1)
        row = dict(key=key, model=name, stored=len(x), test=len(q),
                   fit_s=setup, one_ms=1000*single, test_s=elapsed,
                   correct=int((pred==truth).sum()), **extra)
        print(row, flush=True)
        results.append(row)
        return pred

    # Load from the same CPU fit. Keep file access outside the test timer.
    load = lambda: im.load_model(path.with_suffix('.pt'), cfg)
    load()
    net, loading = timed(load)
    @torch.inference_mode()
    def cnn(batch):
        return torch.cat([net(z).argmax(1) for z in batch.split(128)]).numpy()
    report('CNN', fit['seconds'], cnn, im.pixels(raw), epochs=fit['epochs'], load_s=loading)

    # Fit an exhaustive nearest-neighbor index by copying the examples and
    # caching their squared norms. The label is taken from the closest row.
    def index():
        features = x.copy()
        return features, y.copy(), np.einsum('ij,ij->i', features, features)
    (features, targets, norms), setup = timed(index)
    def nearest(batch):
        return np.concatenate([targets[distances(features,norms,batch[i:i+64]).argmin(1)]
                               for i in range(0,len(batch),64)])
    report('1-NN', setup, nearest, q)
    del features, targets, norms

    # Lab.control calls BipolarOS.execute for :complete. Use that same
    # backend entry point on each image, including the 64 x 64 tests.
    if include_school:
        machine = BipolarOS()
        def install():
            return machine.install(Instruction('images', x.copy(), np.eye(classes)[y],
                                               list(range(len(x)))))
        _, setup = timed(install)
        def synpre(batch):
            return np.array([np.argmax(machine.execute('images', minus=row,
                             temperature=temp)['plus']) for row in batch])
        report('Syn²Pre', setup, synpre, q)
    return results


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--saved', action='store_true',
                        help='Reuse the four distributed CPU fits and their recorded training times.')
    args = parser.parse_args()
    weights = im.MODELS/'cpu_times' if args.saved else OUT
    OUT.mkdir(exist_ok=True, parents=True)
    torch.set_num_threads(4)
    rows = []
    with threadpool_limits(limits=4, user_api='blas'):
        for key in KEYS:
            rows.extend(measure(key, weights))
    (OUT/'results.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf-8')
