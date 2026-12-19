"""Original photo transformations from benchmarks/pet_experiment.py."""
import numpy as np
import torch
import torch.nn.functional as F

def variants(x,seed):
    # Quattro copie fisse per foto, identiche per tutti i modelli.
    # Componiamo le trasformazioni in una sola interpolazione bilineare.
    rng=np.random.default_rng(seed)
    parts=[x]
    for _ in range(4):
        n=len(x)
        angle=np.deg2rad(rng.uniform(-15,15,n))
        zoom=rng.uniform(.9,1.1,n)
        flip=rng.choice([-1,1],n)
        c,s=np.cos(angle)/zoom,np.sin(angle)/zoom
        dx,dy=rng.integers(-4,5,(2,n))*2/32
        mat=np.stack([flip*c,-s,dx,flip*s,c,dy],axis=1).reshape(n,2,3)
        grid=F.affine_grid(x.new_tensor(mat),x.shape,align_corners=False)
        z=F.grid_sample(x,grid,padding_mode="reflection",align_corners=False)
        brightness,contrast=x.new_tensor(rng.uniform(.8,1.2,(2,n,1,1,1)))
        mean=z.mean((1,2,3),keepdim=True)
        z=((z-mean)*contrast+mean)*brightness
        parts.append(z.clamp(0,1).mul(255).round().div(255))
    return torch.cat(parts)

