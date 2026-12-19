from pathlib import Path
import csv, numpy as np
P=Path(__file__).parent/'data'; P.mkdir(exist_ok=True)
def write(name,header,rows):
 with (P/name).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(header);w.writerows(rows)
# Wine: fit scaling only on training split
splits={}
for split in ('train','validation','test'):
 with (P/f'wine_{split}_raw.csv').open() as f:
  h,*r=list(csv.reader(f));splits[split]=(np.array([a[:-1] for a in r],float),[a[-1] for a in r])
x=splits['train'][0];mu=x.mean(0);sd=x.std(0);sd[sd==0]=1
for split,(x,y) in splits.items():write(f'wine_{split}.csv',h,[list(row)+[v] for row,v in zip((x-mu)/sd,y)])
write('wine_scaling.csv',['feature','mean','scale'],zip(h[:-1],mu,sd))
# mixed synthetic: correlated latent classes, repeated observations with jitter.
rng=np.random.default_rng(42)
rows=[]
for j,(a,x,b,n,k,v,z,m,c) in enumerate([('a','x','b',33,4.1,8.2,'z',3,'C'),('a','y','d',32,5.5,2.1,'w',1,'D'),('b','x','e',38,2.5,6.1,'v',2,'E')]):
 for i in range(24):rows.append([a,x,b,round(n+rng.normal(0,.35),3),round(k+rng.normal(0,.12),3),round(v+rng.normal(0,.22),3),z,m,c])
write('mixed_train.csv',['s1','s2','s3','r1','r2','r3','s4','r4','label'],rows)
# same x, two branches; balanced mass, no interpolation samples around zero y
write('branches_train.csv',['x','y'],[ [round(x,3),y] for x in np.linspace(-1,1,21) for y in (-2,2)])
# independent symbolic sequences, 3 streams, independent RNG splits
for kind in ('iid','periodic','markov'):
 for split,n in [('train',300),('validation',160),('test',160)]:
  if kind=='iid': seq=rng.integers(0,4,n)
  elif kind=='periodic': seq=np.resize([0,1,0,2],n)
  else:
   seq=[int(rng.integers(4))]
   for _ in range(n-1): seq.append((seq[-1]+1)%4 if rng.random()<.85 else int(rng.integers(4)))
  (P/f'{kind}_{split}.txt').write_text(' '.join(map(str,seq))+'\n')
# real time series: distinct contiguous chronological segments
v=np.sin(np.arange(600)*.13)+.25*np.sin(np.arange(600)*.37)
for split,seq in [('train',v[:300]),('validation',v[300:450]),('test',v[450:])]: (P/f'real_{split}.txt').write_text(' '.join(f'{a:.7f}' for a in seq)+'\n')
