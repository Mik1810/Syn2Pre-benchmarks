"""Optional frozen Pythia sensory adapter. Never imports torch or transformers."""
from pathlib import Path
from functools import lru_cache

MODEL='EleutherAI/pythia-70m'; REVISION='step143000'
@lru_cache(maxsize=1)
def tokenizer():
    try:
        from tokenizers import Tokenizer
        from huggingface_hub import hf_hub_download
    except ImportError as e:raise RuntimeError('Install optional dependencies: .venv/bin/pip install -r requirements_pythia.txt') from e
    return Tokenizer.from_file(hf_hub_download(MODEL,'tokenizer.json',revision=REVISION))
@lru_cache(maxsize=1)
def embeddings():
    from huggingface_hub import hf_hub_download
    from safetensors import safe_open
    import numpy as np
    with safe_open(hf_hub_download(MODEL,'model.safetensors',revision=REVISION),framework='numpy') as f:
        E=f.get_tensor('gpt_neox.embed_in.weight').astype(np.float32)
    if E.ndim!=2 or E.shape[1]!=512:raise ValueError('Unexpected Pythia embedding shape')
    return E

def frames(path,fmt):
    p=Path(path)
    if p.stat().st_size>8*1024*1024:raise ValueError('Pythia file sensor limit is 8 MiB per presentation')
    ids=tokenizer().encode(p.read_bytes().decode('utf-8'),add_special_tokens=False).ids
    E=embeddings() if fmt=='pythia-embedding' else None
    for a in ids:yield [a] if E is None else E[a].astype(float).tolist()
