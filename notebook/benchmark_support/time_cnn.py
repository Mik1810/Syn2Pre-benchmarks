"""Run one full CPU fit per selected configuration, including validation."""
import json
import os
from pathlib import Path
from time import perf_counter

os.environ["CUDA_VISIBLE_DEVICES"] = ""
from . import image_models as im
import torch

KEYS = ['05/base_42', '04/base_42', '04/64_5_42', '05/I_42']
OUT = Path("models/refits/timings")


def measure(key):
    cfg = dict(im.cases())[key]
    _, data = im.datasets(cfg, True)
    print('Training', key, flush=True)
    start = perf_counter()
    if key == '05/I_42':
        net, epochs = im.train(*data, cfg['seed'], training_only=True)
    else:
        net, epochs = im.fit(cfg.get('red', 2), cfg['seed'], *data, training_only=True)
    seconds = perf_counter() - start
    path = OUT / key
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(net.state_dict(), path.with_suffix('.pt'))
    record = dict(key=key, epochs=epochs, seconds=seconds)
    print(record, flush=True)
    path.with_suffix('.json').write_text(json.dumps(record))


if __name__ == '__main__':
    assert im.device == 'cpu'
    torch.set_num_threads(4)
    torch.optim.AdamW(im.cnn(2).parameters())  # Load optimizer dependencies once.
    for key in KEYS:
        measure(key)
