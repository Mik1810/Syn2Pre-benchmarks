"""Experiment 11. Transformer and greedy decoding from Homework 3."""
import math, copy, csv
from collections import Counter
import torch
from torch import nn
import torch.nn.functional as F
from torch.nn.utils.rnn import pad_sequence
from torch.utils.data import DataLoader
from .fitted import ROOT, weights

SEED, BATCH_SIZE, MAX_TOKENS = 42, 64, 18
WIDTH, HEADS, LAYERS = 128, 4, 2
PAD, UNK, BOS, EOS = range(4)
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

def read_pairs(name):
    with (ROOT / "data/11_translation" / name).open(encoding="utf-8") as file:
        return [(tuple(row["italian"].split()), tuple(row["english"].split()))
                for row in csv.DictReader(file)]

train_pairs = read_pairs("train.csv")
specials = ["<pad>", "<unk>", "<bos>", "<eos>"]

def vocabulary(sentences):
    counts = Counter(token for sentence in sentences for token in sentence)
    words = specials + sorted(token for token, count in counts.items() if count >= 2)
    return words, {word: i for i, word in enumerate(words)}


src_words, src_ids = vocabulary(src for src, _ in train_pairs)
tgt_words, tgt_ids = vocabulary(tgt for _, tgt in train_pairs)

def encode(words, vocab, target=False):
    return ([BOS] if target else []) + [vocab.get(word, UNK) for word in words] + [EOS]

def collate(pairs):
    sources, targets = zip(*pairs)
    src = [torch.tensor(encode(s, src_ids)) for s in sources]
    tgt = [torch.tensor(encode(t, tgt_ids, target=True)) for t in targets]
    lengths = torch.tensor([len(s) for s in src])
    return pad_sequence(src, batch_first=True), pad_sequence(tgt, batch_first=True), lengths


class Attention(nn.Module):
    def __init__(self):
        super().__init__()
        self.q = nn.Linear(WIDTH, WIDTH)
        self.k = nn.Linear(WIDTH, WIDTH)
        self.v = nn.Linear(WIDTH, WIDTH)
        self.out = nn.Linear(WIDTH, WIDTH)
        self.register_buffer("gate", torch.ones(HEADS), persistent=False)
        self.weights = None
        self.capture = False

    def forward(self, query, memory, padding, causal=False):
        def heads(x):
            return x.reshape(x.size(0), x.size(1), HEADS, WIDTH // HEADS).transpose(1, 2)

        q, k, v = heads(self.q(query)), heads(self.k(memory)), heads(self.v(memory))
        scores = q @ k.transpose(-1, -2) / math.sqrt(q.size(-1))
        blocked = padding[:, None, None, :]
        if causal:
            future = torch.ones(scores.shape[-2:], dtype=torch.bool, device=q.device).triu(1)
            blocked = blocked | future
        weights = scores.masked_fill(blocked, -torch.inf).softmax(dim=-1)
        if self.capture:
            self.weights = weights.detach()
        mixed = (weights @ v) * self.gate[None, :, None, None]
        return self.out(mixed.transpose(1, 2).reshape(query.shape))

class Block(nn.Module):
    def __init__(self, decoder=False):
        super().__init__()
        self.self_attn = Attention()
        self.cross = Attention() if decoder else None
        self.self_norm = nn.LayerNorm(WIDTH)
        self.cross_norm = nn.LayerNorm(WIDTH) if decoder else None
        self.ff_norm = nn.LayerNorm(WIDTH)
        self.ff = nn.Sequential(nn.Linear(WIDTH, 4 * WIDTH), nn.GELU(), nn.Linear(4 * WIDTH, WIDTH))
        self.drop = nn.Dropout(0.1)

    def forward(self, x, pad, memory=None, src_pad=None):
        z = self.self_norm(x)
        x = x + self.drop(self.self_attn(z, z, pad, causal=self.cross is not None))
        if self.cross is not None:
            x = x + self.drop(self.cross(self.cross_norm(x), memory, src_pad))
        return x + self.drop(self.ff(self.ff_norm(x)))

class Transformer(nn.Module):
    def __init__(self):
        super().__init__()
        self.src = nn.Embedding(len(src_words), WIDTH, padding_idx=PAD)
        self.tgt = nn.Embedding(len(tgt_words), WIDTH, padding_idx=PAD)
        self.position = nn.Embedding(MAX_TOKENS + 3, WIDTH)
        self.encoder = nn.ModuleList(Block() for _ in range(LAYERS))
        self.decoder = nn.ModuleList(Block(decoder=True) for _ in range(LAYERS))
        self.encoder_norm = nn.LayerNorm(WIDTH)
        self.decoder_norm = nn.LayerNorm(WIDTH)
        self.output = nn.Linear(WIDTH, len(tgt_words))

    def embed(self, tokens, embedding):
        positions = torch.arange(tokens.size(1), device=tokens.device)
        return embedding(tokens) + self.position(positions)

    def encode_source(self, src, lengths):
        pad = src.eq(PAD)
        x = self.embed(src, self.src)
        for layer in self.encoder:
            x = layer(x, pad)
        return self.encoder_norm(x), pad

    def decode(self, prefix, encoded):
        memory, src_pad = encoded
        x = self.embed(prefix, self.tgt)
        for layer in self.decoder:
            x = layer(x, prefix.eq(PAD), memory, src_pad)
        return self.output(self.decoder_norm(x))

    def forward(self, src, prefix, lengths):
        return self.decode(prefix, self.encode_source(src, lengths))


@torch.inference_mode()
def generate(model, src, lengths, trace=None):
    encoded = model.encode_source(src, lengths)
    prefix = torch.full((src.size(0), 1), BOS, device=src.device)
    finished = torch.zeros(src.size(0), dtype=torch.bool, device=src.device)
    for _ in range(MAX_TOKENS + 1):
        logits = model.decode(prefix, encoded)[:, -1, :]
        logits[:, [PAD, BOS]] = -torch.inf
        token = logits.argmax(dim=-1).masked_fill(finished, EOS)
        if trace is not None:
            trace.append(torch.stack([layer.cross.weights[0, :, -1].cpu() for layer in model.decoder]))
        prefix = torch.cat((prefix, token[:, None]), dim=1)
        finished |= token.eq(EOS)
        if finished.all():
            break
    return prefix[:, 1:].cpu().tolist()

def decoded(ids):
    return tuple(tgt_words[i] for i in ids[:ids.index(EOS)] if i != PAD) if EOS in ids else tuple(tgt_words[i] for i in ids)


def run_epoch(model, batches, optimizer=None):
    training = optimizer is not None
    model.train(training)
    losses = torch.zeros((), device=DEVICE)
    tokens = 0
    with torch.set_grad_enabled(training):
        for src, tgt, lengths in batches:
            src, tgt = src.to(DEVICE), tgt.to(DEVICE)
            labels = tgt[:, 1:]
            logits = model(src, tgt[:, :-1], lengths)
            total = F.cross_entropy(logits.flatten(0, 1), labels.reshape(-1), ignore_index=PAD, reduction="sum")
            count = (labels != PAD).sum()
            if training:
                optimizer.zero_grad(set_to_none=True)
                (total / count).backward()
                nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
            losses += total.detach()
            tokens += int(count)
    return losses.item() / tokens, tokens


def source_batch(sources):
    items = [torch.tensor(encode(s, src_ids)) for s in sources]
    return pad_sequence(items, batch_first=True).to(DEVICE), torch.tensor([len(s) for s in items])

def predict(model, sources):
    results = {}
    for start in range(0, len(sources), BATCH_SIZE):
        batch = sources[start:start + BATCH_SIZE]
        results.update(zip(batch, map(decoded, generate(model, *source_batch(batch)))))
    return results


def train(model):
    def loader(dataset, shuffle):
        return DataLoader(dataset, batch_size=BATCH_SIZE, collate_fn=collate, shuffle=shuffle,
                          generator=torch.Generator().manual_seed(SEED))
    batches = loader(train_pairs, True)
    validation = loader(read_pairs("validation.csv"), False)
    optimizer = torch.optim.Adam(model.parameters(), lr=3e-4)
    best_loss = math.inf
    for epoch in range(24):
        run_epoch(model, batches, optimizer)
        loss, _ = run_epoch(model, validation)
        print(f"Homework 3 epoch {epoch+1}/24, validation loss {loss:.3f}")
        if loss < best_loss:
            best_loss, best = loss, copy.deepcopy(model.state_dict())
    model.load_state_dict(best)

def translate(sentences):
    torch.manual_seed(SEED)
    model = weights("11/Transformer", Transformer().to(DEVICE), train,
                    (train_pairs, read_pairs("validation.csv")), ROOT/"models/11/Transformer.pt")
    sources = [tuple(s.split()) for s in sentences]
    out = predict(model, sources)
    return [" ".join(out[s]) for s in sources]
