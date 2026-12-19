"""Recreate the bundled CSV and recurrence examples from deterministic inputs.
Writes only the eight generated files in a designated output directory.
"""
import argparse, csv, json, math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]

def generate(out,overwrite=False):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    files=[f'{p}_{s}.csv' for p in ('iris','sine') for s in ('train','validation','test')]+['recurrence_train.jsonl','recurrence_test.jsonl']
    if not overwrite and any((out/f).exists() for f in files):raise FileExistsError('Examples already exist; use a new directory or --overwrite deliberately')
    data=np.loadtxt(ROOT/'data/iris.csv',delimiter=',',skiprows=1);rng=np.random.default_rng(42);splits=[[],[],[]]
    for c in range(3):
        ix=rng.permutation(np.flatnonzero(data[:,4]==c))
        for l,a in zip(splits,np.split(ix,[30,40])):l.extend(a)
    for name,ids in zip(('train','validation','test'),splits):
        with (out/f'iris_{name}.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f);w.writerow(['sepal_length','sepal_width','petal_length','petal_width','label']);w.writerows([*data[i,:4],['setosa','versicolor','virginica'][int(data[i,4])]] for i in ids)
    for name,xs in [('train',[i*.2 for i in range(-10,11)]),('validation',[i*.2+.05 for i in range(-10,10)]),('test',[i*.2+.12 for i in range(-10,10)]+[-3,3])]:
        with (out/f'sine_{name}.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f);w.writerow(['x','target']);w.writerows([round(x,6),math.sin(x)] for x in xs)
    def seq(a,b,n):
        s=[a,b]
        while len(s)<n:s.append((s[-1]+s[-2])%5)
        return s
    for name,n in [('train',8),('test',12)]:
        (out/f'recurrence_{name}.jsonl').write_text(''.join(json.dumps(seq(a,b,n))+'\n' for a in range(5) for b in range(5)),encoding='utf-8')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',required=True,type=Path);p.add_argument('--overwrite',action='store_true');a=p.parse_args();generate(a.output_dir,a.overwrite)
if __name__=='__main__':main()
