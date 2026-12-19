"""Run ordinary, trusted .syn files on independent newborns; no task-specific jobs."""
import argparse, hashlib, json, os, re, time
from pathlib import Path
from syn2lab import Syn2Lab
from unified_lab import Controller
from .batch import atomic
import shlex
ROOT=Path(__file__).resolve().parents[1]

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dependencies(path,seen=None):
    # Declared direct data/education dependencies; dynamic legacy paths may not be discoverable.
    from observations import education_path
    seen=set() if seen is None else seen;path=Path(path).resolve()
    if path in seen:return {}
    seen.add(path);out={str(path):sha(path)}
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip().startswith(':'):continue
        a=shlex.split(line)
        if len(a)<2:continue
        if a[0]==':educate' and len(a)==2:out.update(dependencies(education_path(a[1]),seen))
        elif a[0] in (':read',':test',':load',':restore',':merge'):
            p=Path(a[1]).resolve();out[str(p)]=sha(p)
    return out

def run(manifest,out):
    manifest=Path(manifest);jobs=json.loads(manifest.read_text(encoding='utf-8'))
    if not isinstance(jobs,list) or not jobs or any(not isinstance(j,dict) or set(j)!={'id','script'} or not isinstance(j['id'],str) or not re.fullmatch(r'[A-Za-z0-9_-]+',j['id']) or j['id'] in ('summary','manifest') or not isinstance(j['script'],str) or not j['script'].endswith('.syn') for j in jobs) or len({j['id'] for j in jobs})!=len(jobs):raise ValueError('Manifest must be a nonempty list of unique {id, script} entries')
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    atomic(out/'manifest.json',jobs);summary={'manifest_sha256':sha(manifest),'source_sha256':{p:sha(ROOT/p) for p in ('synpre/core.py','synpre/coupled.py','synpre/primitives.py','synpre/os.py','observations.py','unified_lab.py','syn2lab.py')},'cwd':str(Path.cwd()),'jobs':[]}
    for job in jobs:
        start=time.perf_counter();row={'id':job['id'],'script':job['script']};d=out/job['id'];d.mkdir();c=None
        try:
            p=Path(job['script']).resolve();row['inputs']=dependencies(p)
            c=Controller(Syn2Lab(d/'state.json'));r=c.control(':script '+shlex.quote(str(p)))['result'];atomic(d/'result.json',r)
            c.checkpoint();row['status']=r['status'];row['error']=r.get('error');row['result']=str(d.relative_to(out)/'result.json')
        except Exception as e:row.update(status='failed',error=str(e))
        finally:
            if c is not None:c.stop()
        row['seconds']=round(time.perf_counter()-start,6);summary['jobs'].append(row);atomic(out/'summary.json',summary);print(job['id'],row['status'],flush=True)
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest');p.add_argument('--output-dir',required=True);a=p.parse_args();r=run(a.manifest,a.output_dir);return int(any(x['status']!='completed' for x in r['jobs']))
if __name__=='__main__':raise SystemExit(main())
