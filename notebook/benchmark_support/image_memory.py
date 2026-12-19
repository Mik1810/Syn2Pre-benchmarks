"""Linux/WSL CPU inference memory. Run python -m benchmark_support.image_memory."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from .time_images import im, torch, np, KEYS, OUT, Instruction, distances, threadpool_limits, timed
from synpre import BipolarOS
from time import perf_counter


def kib(field):
    for line in Path('/proc/self/status').read_text().splitlines():
        if line.startswith(field + ':'):
            return int(line.split()[1])
    raise RuntimeError('This measurement requires Linux /proc.')


def prepare(key, folder):
    cfg = dict(im.cases())[key]
    (raw, truth), data = im.datasets(cfg, True)
    images, labels = data[:2] if key == '05/I_42' else data[0]
    x = images.flatten(1).mul(255).round().byte().numpy().astype(float) / 255
    np.save(folder/'x.npy', x)
    np.save(folder/'y.npy', labels.numpy())
    np.save(folder/'raw.npy', raw)
    np.save(folder/'q.npy', raw.transpose(0,3,1,2).reshape(len(raw),-1).astype(float)/255)
    return truth


def worker(key, model, folder):
    cfg = dict(im.cases())[key]
    extra = {}
    initial = kib('VmRSS')
    prior_peak = kib('VmHWM')
    if model == 'CNN':
        checkpoint = (im.MODELS/'cpu_times'/key).with_suffix('.pt')
        net = im.load_model(checkpoint, cfg)
        size = sum(t.numel()*t.element_size() for t in net.state_dict().values())
        q = im.pixels(np.load(folder/'raw.npy'))
        with torch.inference_mode():
            pred = torch.cat([net(z).argmax(1) for z in q.split(128)]).numpy()
    else:
        x = np.load(folder/'x.npy')
        y = np.load(folder/'y.npy')
        q = np.load(folder/'q.npy')
        if model == '1-NN':
            norms = np.einsum('ij,ij->i',x,x)
            size = x.nbytes + y.nbytes + norms.nbytes
            pred = np.concatenate([y[distances(x,norms,q[i:i+64]).argmin(1)]
                                   for i in range(0,len(q),64)])
        else:
            machine = BipolarOS()
            def install():
                return machine.install(Instruction('images', x.copy(), np.eye(cfg.get('red',2))[y],
                                                   list(range(len(x)))))
            # Measure setup separately below. During the RAM run the training
            # matrix is already resident and can be installed directly.
            table = machine.install(Instruction('images', x, np.eye(cfg.get('red',2))[y],
                                                list(range(len(x)))))
            size = sum(t.nbytes for t in vars(table).values() if isinstance(t,np.ndarray))
            temp = 10. if key == '04/base_42' else 30.
            def classify(row):
                # Exactly the backend entry point of Lab.control(':complete ...').
                result = machine.execute('images', minus=row, temperature=temp)
                return int(np.argmax(result['plus']))
            classify(q[0])
            _, single = timed(lambda: classify(q[0]), 5)
            start = perf_counter()
            pred = np.array([classify(row) for row in q])
            extra.update(test_s=perf_counter()-start,one_ms=1000*single)
    peak = kib('VmHWM')
    assert peak > prior_peak, 'Startup masked the inference peak'
    # File writes take place after the RAM and inference measurements.
    if model != 'CNN':
        checkpoint = folder/'weights.npz'
        if model == '1-NN':
            np.savez(checkpoint, features=x, labels=y, norms=norms)
        else:
            from .native_disk import save_session
            checkpoint = save_session(table, folder)
            _, extra['fit_s'] = timed(install)
    extra['disk_bytes'] = checkpoint.stat().st_size
    return dict(model_bytes=size, baseline_KiB=initial, peak_KiB=peak,
                extra_MiB=(peak-initial)/1024, pred=pred.tolist(), **extra)


def run():
    OUT.mkdir(exist_ok=True,parents=True)
    records = []
    for key in reversed(KEYS):
        source = im.COUNT if key.startswith('04') else im.PETS
        with tempfile.TemporaryDirectory() as temp:
            truth = prepare(key, Path(temp))
            for row in json.loads((source/'cpu_times.json').read_bytes()):
                if row['key'] != key:
                    continue
                print('Starting',key,row['model'],flush=True)
                args = [sys.executable,'-m','benchmark_support.image_memory',key,row['model'],temp]
                record = json.loads(subprocess.check_output(args))
                predicted = np.asarray(record.pop('pred'))
                assert predicted.shape == truth.shape
                assert int((predicted == truth).sum()) == row['correct']
                record.update(key=key, model=row['model'])
                record['correct'] = int((predicted == truth).sum())
                print(record,flush=True)
                records.append(record)
                (OUT/'native_progress.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
    assert len(records) == 12
    (OUT/'memory.json').write_text(json.dumps(records,indent=2,ensure_ascii=False),encoding='utf-8')


if __name__ == '__main__':
    torch.set_num_threads(4)
    with threadpool_limits(limits=4,user_api='blas'):
        if len(sys.argv) == 1:
            run()
        else:
            print(json.dumps(worker(sys.argv[1],sys.argv[2],Path(sys.argv[3]))))
