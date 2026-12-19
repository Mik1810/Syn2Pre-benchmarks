"""Run independent, named School experiments from a declarative JSON manifest.
Never executes shell strings or arbitrary Python from a manifest.
"""
import argparse, csv, hashlib, json, os, re, sys, time
from pathlib import Path
from .bench import benchmark
from .custom import classifier_benchmark,sequence_benchmark,navigation_benchmark,regression_benchmark
from .clique_dual import benchmark as clique_benchmark, summarize as clique_summary

def atomic(path,data):
    p=path.with_suffix(path.suffix+'.tmp');p.write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf-8');p.replace(path)

def run_job(job):
    k=job['kind'];common={'id','kind'}
    spec={'builtin':{'task','seeds'},'classifier':{'train','validation','test'},'regression':{'train','validation','test'},'sequence':{'train','test'},'navigation':{'edges','queries'},'clique':{'seeds','rounds','historical','graph'}}
    if k not in spec or set(job)-common-spec[k]:raise ValueError('Unknown job type or field')
    if k=='builtin':
        seeds=job.get('seeds',3);task=job['task']
        if type(seeds) is not int or not 1<=seeds<=100 or task not in ('classifier','sequence','graph','planner'):raise ValueError('Invalid built-in task or seed count; use clique job for MaxClique')
        return benchmark(task,seeds)
    if k=='classifier':return classifier_benchmark(job['train'],job['validation'],job['test'])
    if k=='regression':return regression_benchmark(job['train'],job['validation'],job['test'])
    if k=='sequence':return sequence_benchmark(job['train'],job['test'])
    if k=='navigation':return navigation_benchmark(job['edges'],job['queries'])
    seeds=job.get('seeds',3);rounds=job.get('rounds',20);historical=job.get('historical',False)
    if type(seeds) is not int or not 1<=seeds<=100 or type(rounds) is not int or not 1<=rounds<=1000 or type(historical) is not bool:raise ValueError('Invalid clique options')
    custom=None
    if 'graph' in job:
        from .clique_education.clique import read_dimacs, graph as validate_graph
        p=Path(job['graph']);n,e=read_dimacs(p)
        if not 2<=n<=200:raise ValueError('Custom clique graph requires 2–200 vertices')
        validate_graph(n,e,'input');custom=(p.stem,n,e,None)
        if historical:raise ValueError('Use historical only with the bundled clique suite')
    report=clique_benchmark(seeds,rounds,historical,custom);return dict(task='clique',summary=clique_summary(report),report=report)

def run(manifest,out):
    manifest=Path(manifest);jobs=json.loads(manifest.read_text(encoding='utf-8'));out=Path(out)
    if not isinstance(jobs,list) or not jobs or any(not isinstance(j,dict) or not isinstance(j.get('id'),str) or not re.fullmatch(r'[A-Za-z0-9_-]+',j['id']) or j['id'] in ('summary','manifest') for j in jobs) or len({j['id'] for j in jobs})!=len(jobs):raise ValueError('Manifest must be a nonempty array of jobs with unique safe ids (not summary)')
    out.mkdir(parents=True,exist_ok=False)
    atomic(out/'manifest.json',jobs);root=Path(__file__).resolve().parents[1];hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'synpre'/'core.py',root/'synpre'/'primitives.py',root/'synpre'/'os.py')}
    import numpy as np
    summary=dict(python=sys.version,numpy=np.__version__,source_hashes=hashes,cwd=str(Path.cwd()),jobs=[])
    atomic(out/'summary.json',summary)
    for j in jobs:
        start=time.perf_counter();row=dict(id=j['id'],kind=j.get('kind'))
        try:
            row['input_sha256']={k:hashlib.sha256(Path(j[k]).read_bytes()).hexdigest() for k in ('train','validation','test','edges','queries','graph') if k in j}
            r=run_job(j);atomic(out/(j['id']+'.json'),r);row.update(status='passed',result=j['id']+'.json')
        except Exception as e:row.update(status='failed',error=f'{type(e).__name__}: {e}')
        row['seconds']=round(time.perf_counter()-start,6);summary['jobs'].append(row);atomic(out/'summary.json',summary);print(j['id'],row['status'],flush=True)
    with (out/'summary.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['id','kind','status','seconds','result','error']);w.writeheader();w.writerows({k:r[k] for k in w.fieldnames if k in r} for r in summary['jobs'])
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);p.add_argument('--output-dir',required=True,type=Path);a=p.parse_args();r=run(a.manifest,a.output_dir);return int(any(x['status']!='passed' for x in r['jobs']))
if __name__=='__main__':raise SystemExit(main())
