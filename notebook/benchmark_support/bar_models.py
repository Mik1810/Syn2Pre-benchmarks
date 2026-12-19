"""Experiment 03. Original CNN, SmallViT and validation rule from the vision benchmarks."""
from pathlib import Path
import numpy as np
import torch
from torch import nn

VALIDATION_PATIENCE = 25
LOSS_MIN_DELTA = .001

def global_cnn(classes):
    return nn.Sequential(
        nn.Conv2d(3, 12, 3, padding=1),
        nn.ReLU(),
        nn.Conv2d(12, 16, 3, padding=1),
        nn.ReLU(),
        nn.AdaptiveMaxPool2d(1),
        nn.Flatten(),
        nn.Linear(16, classes),
    )


class SmallViT(nn.Module):
    def __init__(self, classes):
        super().__init__()
        self.patch = nn.Conv2d(3, 48, 4, stride=4)
        self.cls = nn.Parameter(torch.zeros(1, 1, 48))
        self.pos = nn.Parameter(torch.randn(1, 65, 48) * 0.02)
        self.stack = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(
                48, 4, 96, dropout=0, batch_first=True, norm_first=True
            ),
            2,
            enable_nested_tensor=False,
        )
        self.head = nn.Sequential(nn.LayerNorm(48), nn.Linear(48, classes))

    def forward(self, x):
        tokens = self.patch(x).flatten(2).transpose(1, 2)
        tokens = torch.cat((self.cls.expand(len(x), -1, -1), tokens), dim=1)
        return self.head(self.stack(tokens + self.pos)[:, 0])


def pixels(x):
    return (
        torch.tensor(x, dtype=torch.float32).permute(0, 3, 1, 2).contiguous().div_(255)
    )


def neural_validated(factory, train, val, classes, seed):
    torch.manual_seed(seed)
    x, y = pixels(train[0]), torch.tensor(train[1])
    val_x, val_y = pixels(val[0]), torch.tensor(val[1])
    net = factory(classes)
    opt = torch.optim.AdamW(net.parameters(), lr=0.002, weight_decay=0)
    schedule = torch.optim.lr_scheduler.ReduceLROnPlateau(
        opt,
        factor=0.5,
        patience=8,
        threshold=LOSS_MIN_DELTA,
        threshold_mode="abs",
        min_lr=1e-5,
    )
    rng = torch.Generator().manual_seed(seed)
    best_accuracy, best_loss, best_epoch = -1, float("inf"), 0
    best_state = None
    steps = 0
    history = []
    while len(history) - best_epoch < VALIDATION_PATIENCE:
        epoch = len(history) + 1
        net.train()
        train_loss = 0.0
        lr = opt.param_groups[0]["lr"]
        for ids in torch.randperm(len(x), generator=rng).split(64):
            opt.zero_grad(set_to_none=True)
            loss = nn.functional.cross_entropy(net(x[ids]), y[ids])
            loss.backward()
            opt.step()
            train_loss += loss.item() * len(ids)
            steps += 1

        net.eval()
        with torch.inference_mode():
            logits = torch.cat([net(batch) for batch in val_x.split(128)])
            accuracy = int((logits.argmax(dim=1) == val_y).sum())
            loss = nn.functional.cross_entropy(logits, val_y).item()
        if accuracy > best_accuracy or (
            accuracy == best_accuracy and loss < best_loss - LOSS_MIN_DELTA
        ):
            best_accuracy, best_loss, best_epoch = accuracy, loss, epoch
            best_state = {k: v.detach().clone() for k, v in net.state_dict().items()}
        schedule.step(loss)
        history.append(
            dict(
                epoch=epoch,
                learning_rate=lr,
                training_loss=train_loss / len(x),
                validation_loss=loss,
                validation_accuracy=accuracy / len(val_y),
                selected_epoch=best_epoch,
            )
        )

    net.load_state_dict(best_state)
    return net.eval(), best_epoch


def load_networks(folder, train, val, retrain=False):
    """Use CPU weights by default. Local refits can use a separate folder."""
    for name, factory in [('CNN', global_cnn), ('ViT', SmallViT)]:
        for seed in [42,43,44]:
            path = Path(folder) / f'{name}_{seed}.pt'
            if retrain or not path.is_file():
                path.parent.mkdir(parents=True,exist_ok=True)
                net, epoch = neural_validated(factory, train, val, 2, seed)
                torch.save(dict(weights=net.state_dict(), epoch=epoch, seed=seed), path)
            checkpoint = torch.load(path, map_location='cpu', weights_only=True)
            assert checkpoint['seed'] == seed
            model = factory(2)
            model.load_state_dict(checkpoint['weights'])
            yield name, seed, model.eval()


@torch.inference_mode()
def logits(model, batch):
    return torch.cat([model(x) for x in pixels(batch).split(128)]).numpy()
