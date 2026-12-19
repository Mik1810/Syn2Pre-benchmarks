import sys,json,time,traceback,math
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import observations as obs
from synpre import BipolarOS
samples=json.load(open(sys.argv[1])); version=sys.argv[2]; out=Path(sys.argv[3]);out.mkdir(exist_ok=True,parents=True)
def ent(a):
 a=np.asarray(a,float);a=a[a>0];a=a/a.sum();return float(-sum(a*np.log2(a))) if len(a) else 0.
def snap(I,n):
 s=I.dyad_state; m=list(s['population'].values());b=len(I.symbols)
 return dict(n=n,B1=b,B2=len(m),mass1=float(I.mass.sum()),mass2=sum(m),H1=ent(I.mass),H2=ent(m),effective_B2=2**ent(m),psi1_logp_sd=float((-.5*s['contrast1']).std()),psi1_h_sd=float(s['contrast1'].std()))
def run(i):
 r=samples[i];p=out/f'{i:03d}.json'
 if p.exists():return
 try:
  x=np.array(r['frames']);n=384;d=x.shape[1];lab=SimpleNamespace(o=BipolarOS(),max_witnesses=0);cfg={'left':['r']*d,'right':['r']*d,'order':1};I=None;growth=[];t=time.monotonic()
  for j in range(1,n):
   obs.acquire(lab,'seq',cfg,I,[*x[j-1],*x[j]]);I=lab.o.instructions['seq']
   if j+1 in (24,48,96,192,384):growth.append(snap(I,j+1))
  core=lab.o.core;dest=I.plus;sym={str(z):k for k,z in enumerate(I.symbols)};pred=[]
  if version in ('3','LF2','LF3'):core.reset_actuality(I)
  for j in range(n+1,len(x)):
   if version in ('3','LF2','LF3'):
    o=core.observe(I,x[j-2].tolist(),x[j-1].tolist(),kind='sequence',hard=True)
    if o['result']['status']=='contradiction':core.reset_actuality(I)
    else:core.maintain_actuality(o)
   res={}
   for mode in ('hard','graded'):
    kw={'hard':mode=='hard'};rr={mode:core.execute(I,x[j-1].tolist(),None,**kw)}
    if version in ('3','LF2','LF3'):rr[mode+'_live']=core.maintain_actuality(core.observe(I,x[j-1].tolist(),None,kind='sequence',**kw),commit=False)
    for k,z in rr.items():
     if z['status']=='contradiction':res[k]={'covered':False,'hit':False,'top':False,'unique':False};continue
     masses={}
     for b,v in zip(z['support'],z['weights']):
      if v>0:
       k2=tuple(dest[sym[str(b)]]);masses[k2]=masses.get(k2,0.)+float(v)
     truth=tuple(x[j]);best=max(masses,key=masses.get);pr=masses.get(truth,0.);res[k]=dict(covered=True,hit=pr>0,top=best==truth,unique=len(masses)==1 and pr>0,prob=pr,H=ent(list(masses.values())),sqerr=float(np.mean((np.array(z['plus'])-x[j])**2)),used=z.get('actuality',{}).get('temporal_used',False))
   pred.append(res)
  summary={}
  for mode in pred[0]:
   a=[v[mode] for v in pred]; c=[v for v in a if v['covered']];summary[mode]={k:float(np.mean([v[k] for v in a])) for k in ('covered','hit','top','unique')};summary[mode].update(logloss=float(np.mean([-math.log(max(v.get('prob',0),1e-12)) for v in a])),H=float(np.mean([v['H'] for v in c])) if c else None,rmse=float(np.sqrt(np.mean([v['sqerr'] for v in c]))) if c else None,temporal_used=float(np.mean([v.get('used',False) for v in a])))
  state={'B1_rows':I.Y.tolist(),'B1_mass':I.mass.tolist(),'B2_population':I.dyad_state['population']}
  result={**{k:r[k] for k in ('kind','seed','shuffled','quantum')},'sample_index':i,'core':version,'growth':growth,'test':summary,'state':state,'seconds':time.monotonic()-t}
  p.write_text(json.dumps(result));print(version,i,r['kind'],r['seed'],r['shuffled'],growth[-1]['B1'],growth[-1]['B2'],round(result['seconds'],1),flush=True)
 except Exception:print('ERROR',version,i,traceback.format_exc(),flush=True)
if __name__=='__main__':
 keys={'binary iid','16-symbol iid','periodic','noisy periodic','Markov','lag XOR','Thue-Morse','switching process','Italian text','English text'}
 ix=[i for i,r in enumerate(samples) if r['seed']==0 and not r['shuffled']];ix += [i for i,r in enumerate(samples) if r['seed']==0 and r['shuffled']];ix += [i for i,r in enumerate(samples) if 1<=r['seed']<=2 and r['kind'] in keys and not r['shuffled']]
 if len(sys.argv)>4:ix=list(range(len(samples))) if sys.argv[4]=='all' else ix[:int(sys.argv[4])]
 with ProcessPoolExecutor(max_workers=4) as e:list(e.map(run,ix))
