"""Resumable native image queries. Checkpoints contain labels, never model weights."""
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
from threadpoolctl import threadpool_limits
from tqdm.auto import tqdm

from .setup import MANIFEST, checksum


def fingerprint(name, inputs, threads):
    digest = hashlib.sha256(str((name, checksum(MANIFEST), np.__version__, threads)).encode())
    for item in inputs:
        array = np.asarray(item)
        digest.update(str((array.shape, array.dtype)).encode())
        # Hash large arrays in slices to avoid a second full copy.
        for part in np.array_split(array.reshape(1) if not array.ndim else array, 32):
            digest.update(np.ascontiguousarray(part))
    return digest.hexdigest()


def save(path, values):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as stream:
        json.dump(values, stream)
    Path(stream.name).replace(path)


def predict_series(name, total, predict, inputs, *, folder, threads, resume, classes):
    """Return labels and how many came from disk. Save every 16 queries and on interrupt."""
    path = folder / (fingerprint(name, inputs, threads) + ".json")
    values = []
    if resume and path.exists():
        try:
            stored = json.loads(path.read_bytes())
            if isinstance(stored, list) and len(stored) <= total and all(
                type(x) is int and 0 <= x < classes for x in stored
            ):
                values = stored
        except (ValueError, OSError):
            pass
    restored = len(values)
    with threadpool_limits(limits=threads, user_api="blas"), tqdm(
        total=total, initial=restored, desc=name, unit="img", mininterval=0.5
    ) as bar:
        bar.set_postfix(restored=restored)
        try:
            for index in range(restored, total):
                values.append(int(predict(index)))
                bar.update()
                if len(values) % 16 == 0:
                    save(path, values)
        finally:
            if len(values) > restored:
                save(path, values)
    return np.asarray(values), restored
