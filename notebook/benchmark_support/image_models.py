"""CNN replicas for experiments 04 and 05. Run from the notebook directory."""
from pathlib import Path
import copy, json, runpy, hashlib
from time import perf_counter
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
from .augmentation import variants

ROOT = Path(__file__).resolve().parents[1]
COUNT = ROOT/'data/04_object_counting'
PETS = ROOT/'data/05_cats_and_dogs'
MODELS = ROOT/'models'
device = 'cuda' if torch.cuda.is_available() else 'cpu'
LOSS_MIN_DELTA = .001
VALIDATION_PATIENCE = 25

def cnn(classes):
    layers = []
    sizes = (3, 16, 32, 48, 64)
    for i, (a, b) in enumerate(zip(sizes, sizes[1:])):
        layers.extend((nn.Conv2d(a, b, 3, padding=1), nn.BatchNorm2d(b), nn.ReLU()))
        if i < 3:
            layers.append(nn.MaxPool2d(2))
    layers.extend((nn.AdaptiveAvgPool2d((2, 2)), nn.Flatten(), nn.Linear(256, classes)))
    return nn.Sequential(*layers)


def pixels(x):
    return (
        torch.tensor(x, dtype=torch.float32).permute(0, 3, 1, 2).contiguous().div_(255)
    )


def inputs(data):
    x, y = data
    x = pixels(x).to(device, memory_format=torch.channels_last)
    return x, torch.tensor(y, dtype=torch.long, device=device)

@torch.inference_mode()
def evaluate(net, data):
    net.eval()
    x, y = data
    scores = torch.cat([net(batch) for batch in x.split(128)])
    pred = scores.argmax(1)
    return pred.cpu().numpy(), int((pred==y).sum()), nn.functional.cross_entropy(scores,y).item()

def fit(classes, seed, train, val, *, training_only=False):
    # Same validation criterion and optimizer as vision_benchmark.neural_validated.
    torch.manual_seed(seed)
    net = cnn(classes).to(device)
    net.to(memory_format=torch.channels_last)
    opt = torch.optim.AdamW(net.parameters(),lr=.002,weight_decay=0,fused=device=="cuda")
    schedule = torch.optim.lr_scheduler.ReduceLROnPlateau(
        opt, factor=.5, patience=8, threshold=LOSS_MIN_DELTA,
        threshold_mode="abs", min_lr=1e-5)
    rng = torch.Generator().manual_seed(seed)
    x,y = train
    history = []
    best, best_loss, selected = -1, float("inf"), 0
    start = perf_counter()
    while len(history)-selected < VALIDATION_PATIENCE:
        epoch = len(history)+1
        net.train()
        order = torch.randperm(len(x),generator=rng).to(device)
        for ids in order.split(64):
            opt.zero_grad(set_to_none=True)
            loss = nn.functional.cross_entropy(net(x[ids]),y[ids])
            loss.backward()
            opt.step()
        _,correct,val_loss = evaluate(net,val)
        assert np.isfinite(val_loss)
        if correct>best or (correct==best and val_loss<best_loss-LOSS_MIN_DELTA):
            best,best_loss,selected = correct,val_loss,epoch
            checkpoint = {k:t.detach().clone() for k,t in net.state_dict().items()}
        history.append(dict(epoch=epoch,validation=correct/len(val[1]),loss=val_loss,
                            lr=opt.param_groups[0]["lr"]))
        schedule.step(val_loss)
    net.load_state_dict(checkpoint)
    if training_only:
        return net, len(history)
    return net,dict(seed=seed,params=sum(p.numel() for p in net.parameters()),
                    seconds=perf_counter()-start,epoch=selected,validation=best/len(val[1]),
                    train=evaluate(net,train)[1]/len(y),history=history)

def network(target=device):
    model=cnn(2)

    model=nn.Sequential(*list(model.children())[:-3], nn.Dropout2d(.3),
                            nn.AdaptiveAvgPool2d(1),nn.Flatten(),nn.Linear(64,2))
    return model.to(target)

def train(x,y,clean,labels,seed, *, training_only=False):
    torch.manual_seed(seed)
    model=network()
    opt=torch.optim.AdamW(model.parameters(),lr=.002,weight_decay=.01)
    scheduler=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,factor=.5,patience=8,
                    threshold=.001,threshold_mode="abs",min_lr=1e-5)
    gen=torch.Generator().manual_seed(seed)
    w=1/y.bincount().float()
    weights=w/w.mean()
    n=len(clean)-608
    hist=[]
    best,loss_min,epoch=-1,float("inf"),0
    @torch.no_grad()
    def evaluate(inputs,truth):
        logits=torch.cat([model(z) for z in inputs.split(128)])
        pred=logits.argmax(1)
        return F.cross_entropy(logits,truth).item(),(pred==truth).float().mean().item(),pred
    while len(hist)-epoch<25:
        model.train()
        # Sample one view of each original per epoch.
        ids=torch.randperm(n,generator=gen)
        if len(x)>n:
            ids+=n*torch.randint(5,(n,),generator=gen)
        for i in ids.to(device).split(64):
            opt.zero_grad(set_to_none=True)
            loss=F.cross_entropy(model(x[i]),y[i],weight=weights,label_smoothing=.05)
            loss.backward()
            opt.step()
        model.eval()
        # Select the checkpoint using original validation photos.
        tl,ta,_=evaluate(clean[:n],labels[:n])
        vl,va,_=evaluate(clean[n:n+128],labels[n:n+128])
        hist.append(dict(epoch=len(hist)+1,train_loss=tl,train_acc=ta,val_loss=vl,val_acc=va))
        if va>best or (va==best and vl<loss_min-.001):
            best,loss_min,epoch=va,vl,len(hist)
            state=copy.deepcopy(model.state_dict())
        scheduler.step(vl)
    model.load_state_dict(state)
    if training_only:
        return model, len(hist)
    _,_,p=evaluate(clean[-480:],labels[-480:])
    return model, dict(pred=p.tolist(),epoch=epoch,history=hist,
                bytes=sum(t.numel()*t.element_size() for t in state.values()))


def cases():
    for seed in range(42,45):
        yield f'04/base_{seed}', dict(seed=seed,red=5,base=True)
        yield f'05/base_{seed}', dict(seed=seed,n=400,side=32,base=True)
    for key,n,side in [('D',400,32),('E',800,32),('F',1600,32),('I',1600,64)]:
        for seed in range(42,45):
            yield f'05/{key}_{seed}', dict(seed=seed,n=n,side=side)
    for count,red in [(10,5),(20,5),(50,5),(64,5),(50,25)]:
        for seed in range(42,45):
            yield f'04/{count}_{red}_{seed}', dict(seed=seed,count=count,red=red)

def datasets(config, training):
    seed = config['seed']
    if 'red' in config:
        if config.get('base'):
            with np.load(COUNT/'scene_A.npz') as first, np.load(COUNT/'scene_B.npz') as second:
                test = tuple(np.concatenate((first[k],second[k])) for k in ('x','y'))
            if training:
                with np.load(COUNT/'train.npz') as tr, np.load(COUNT/'validation.npz') as val:
                    return test, (inputs((tr['x'],tr['y'])),inputs((val['x'],val['y'])))
            return test, None
        scenes = runpy.run_path(str(COUNT/'generate.py'))['scenes']
        args = config['count'],config['red']
        split = 400+10*(seed-42)
        test = scenes(*args,split+2,128,paired=True)
        if training:
            return test, (inputs(scenes(*args,split,1200)),inputs(scenes(*args,split+1,200)))
        return test, None
    n = config['n']
    with np.load(PETS/'photos.npz') as data:
        raw = data['x'+str(config['side'])]
    labels = np.load(PETS/'labels.npy')
    test = raw[-480:],labels[-480:]
    if training:
        ids = np.r_[0:n,2752:3360]
        x = pixels(raw[ids]).to(device)
        y = torch.tensor(labels[ids],dtype=torch.long,device=device)
        if config.get('base'):
            return test, ((x[:n],y[:n]),(x[n:n+128],y[n:n+128]))
        return test, (variants(x[:n],seed),y[:n].repeat(5),x,y)
    return test, None

@torch.inference_mode()
def predict(net, test):
    net.eval()
    x = pixels(test[0]).to(next(net.parameters()).device)
    return torch.cat([net(batch).argmax(1) for batch in x.split(128)]).cpu().numpy()

def load_model(path, config):
    net = cnn(config.get('red',2)) if 'red' in config or config.get('base') else network('cpu')
    net.load_state_dict(torch.load(path, map_location='cpu',weights_only=True))
    return net.eval()

def build(key, config, folder):
    path = (folder/key).with_suffix('.pt')
    path.parent.mkdir(parents=True,exist_ok=True)
    torch.set_float32_matmul_precision('high' if 'red' in config else 'highest')
    test,data = datasets(config, True)
    if 'red' in config or config.get('base'):
        net, stats = fit(config.get('red',2),config['seed'],*data)
    else:
        net, stats = train(*data,config['seed'])
    net = net.cpu().to(memory_format=torch.contiguous_format)
    before = predict(net,test)
    torch.save(net.state_dict(),path)
    after = predict(load_model(path,config),test)
    np.testing.assert_array_equal(before,after)
    meta = dict(config=config,epoch=stats['epoch'],torch=str(torch.__version__),device=device,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),predictions=after.tolist())
    path.with_suffix('.json').write_text(json.dumps(meta,indent=2))
    print(key,stats['epoch'],float(np.mean(after==test[1])),flush=True)

def replay(experiment, folder=MODELS, outputs=None):
    """Run real CPU inference. Saved labels are checked only after prediction."""
    import pandas as pd

    results = []
    for key, config in cases():
        if not key.startswith(experiment + '/'):
            continue
        path = (folder/key).with_suffix('.pt')
        if not path.is_file():
            build(key, config, folder)
        meta = json.loads(path.with_suffix('.json').read_bytes())
        if config != meta['config'] or hashlib.sha256(path.read_bytes()).hexdigest() != meta['sha256']:
            raise ValueError(f'Checkpoint or settings changed: {path}')
        test, _ = datasets(config, False)
        # Reconstruct the architecture, then load only tensors.
        net = load_model(path, config)
        prediction = predict(net, test)
        if outputs is not None:
            outputs[key] = (test[1].copy(), prediction.copy())
        expected = np.asarray(meta['predictions'])
        if prediction.shape != expected.shape:
            raise ValueError(f'Test set length changed: {key}')
        if experiment == '05':
            groups = [('seen breeds', slice(0,240)), ('unseen breeds', slice(240,480))]
            task = f"{config['n']} photos, {config['side']} px"
            task += ' (base)' if config.get('base') else ' (augmented)'
        elif config.get('base'):
            groups = [('original', slice(0,256)), ('new colors', slice(256,512))]
            task = '10 objects, 32 px'
        else:
            groups = [(f"{config['red']} red circles", slice(None))]
            task = f"{config['count']} objects, 64 px"
        for group, part in groups:
            results.append({
                'Training': task, 'Test': group, 'Seed': config['seed'],
                'Correct': int(np.sum(prediction[part] == test[1][part])),
                'Images': len(prediction[part]),
                'Changed after reload': int(np.sum(prediction[part] != expected[part]))
            })
    if not results:
        raise ValueError('Expected experiment 04 or 05')
    table = pd.DataFrame(results)
    table['Accuracy (%)'] = 100 * table.Correct / table.Images
    return table


def summary(table):
    groups = table.groupby(['Training','Test'],sort=False)
    if any(sorted(part.Seed) != [42,43,44] for _,part in groups):
        raise ValueError('Each condition must contain exactly three distinct seeds.')
    return groups.agg(
        Runs=('Seed','size'), Images=('Images','sum'),
        Accuracy=('Accuracy (%)','mean'), SD=('Accuracy (%)','std'),
        Changed=('Changed after reload','sum')).round(2)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Test the saved CNNs on CPU or train new replicas.')
    parser.add_argument('--experiment', choices=['04','05','both'], default='both')
    parser.add_argument('--train', action='store_true', help='Train missing weights in a separate directory.')
    parser.add_argument('--folder', type=Path, help='Alternative checkpoint directory')
    parser.add_argument('--details', action='store_true', help='Print each seed separately')
    args = parser.parse_args()
    folder = args.folder or (ROOT/'models/refits' if args.train else MODELS)
    if args.train and folder.resolve() == MODELS.resolve():
        parser.error('Choose a different directory to preserve the distributed checkpoints.')
    torch.set_num_threads(4)
    for exp in (['04','05'] if args.experiment == 'both' else [args.experiment]):
        if args.train:
            for key, config in cases():
                if key.startswith(exp+'/') and not (folder/key).with_suffix('.json').exists():
                    build(key, config, folder)
        table = replay(exp, folder)
        print(f'Experiment {exp} · CNN replicas')
        print((table if args.details else summary(table)).to_string())
        if table['Changed after reload'].sum():
            print('Some predictions differ from the reference CPU run. Check versions and hardware.')
