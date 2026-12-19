"""Measure the School 04 :save file before inference, without timing the test again."""
import hashlib
import json
import shlex
import tempfile
from pathlib import Path
from .time_images import im, torch, np, KEYS, OUT, Instruction, BipolarOS
from syn2lab import Syn2Lab
from unified_lab import Controller


def save_session(table, folder):
    path = (folder/'session.json').resolve()
    lab = Syn2Lab(folder/'empty.json')
    lab.o.install(table)
    Controller(lab).control(':save ' + shlex.quote(str(path)))
    return path


def fingerprint(table):
    digest = hashlib.sha256()
    digest.update(json.dumps([table.name, table.symbols, table.provenance]).encode())
    for array in (table.minus, table.plus, table.mass, table.cost):
        digest.update(str(array.shape).encode())
        digest.update(np.ascontiguousarray(array).view(np.uint8))
    return digest.hexdigest()


def training_instruction(key):
    cfg = dict(im.cases())[key]
    _, data = im.datasets(cfg, True)
    photos, labels = data[:2] if key == '05/I_42' else data[0]
    x = photos.flatten(1).mul(255).round().byte().numpy().astype(float) / 255
    return Instruction('images', x, np.eye(cfg.get('red', 2))[labels.numpy()],
                       list(range(len(x))))


if __name__ == '__main__':
    torch.set_num_threads(4)
    OUT.mkdir(exist_ok=True, parents=True)
    records = []
    for key in KEYS:
        with tempfile.TemporaryDirectory() as temp:
            print('Saving', key, flush=True)
            table = training_instruction(key)
            expected = fingerprint(table)
            path = save_session(table, Path(temp))
            size = path.stat().st_size
            del table
            print('Checking', key, size, flush=True)
            restored = BipolarOS.load(path)
            if fingerprint(restored.instructions['images']) != expected:
                raise ValueError(f'Checkpoint mismatch for {key}')
            del restored
            records.append(dict(key=key, disk_bytes=size, instruction_sha256=expected))
            (OUT/'native_disk.json').write_text(json.dumps(records,indent=2))
            print('Verified', key, flush=True)
