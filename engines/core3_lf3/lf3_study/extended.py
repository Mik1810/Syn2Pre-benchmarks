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
 s=I.dyad_state
 if version in ('LF2','LF3'):m=list(s['population'].values());b=len(I.symbols);return dict(n=n,B1=b,B2=len(m),mass1=float(I.mass.sum()),mass2=sum(m),H1=ent(I.mass),H2=ent(m))
 m=s['mass2'];edges=s.get('actuality3',{}).get('edges',{});return dict(n=n,B1=len(I.symbols),B2=len(m)+len(edges),B2_boundary=len(m),B2_temporal=len(edges),mass1=float(I.mass.sum()),mass2=float(m.sum())+sum(edges.values()),H1=ent(I.mass),H2=ent(list(m)+list(edges.values())))
def run(i):
 r=samples[i];p=out/f'{i:03d}.json'
 if p.exists():return
 try:
  x=np.array(r['frames'],str);n=384;d=x.shape[1];lab=SimpleNamespace(o=BipolarOS(),max_witnesses=0);cfg={'left':['s']*d,'right':['s']*d,'order':1};I=None;growth=[];t=time.monotonic()
  for j in range(1,n):
   obs.acquire(lab,'seq',cfg,I,[*x[j-1],*x[j]]);I=lab.o.instructions['seq']
   if j+1 in (24,48,96,192,384):growth.append(snap(I,j+1))
  core=lab.o.core;voc=I.provenance['vocabulary'];ty=cfg['left']+cfg['right'];m=I.minus.shape[1];dest=[obs.decode(y,ty,voc)[0][d:] for y in I.Y];sym={str(z):k for k,z in enumerate(I.symbols)};pred=[]
  if version in ('3','LF2','LF3'):core.reset_actuality(I)
  for j in range(n+1,len(x)):
   if version in ('3','LF2','LF3'):
    try:e=obs.encode([*x[j-2],*x[j-1]],ty,voc)
    except KeyError:core.reset_actuality(I);e=None
    if e is not None:o=core.observe(I,e[:m],e[m:],kind='sequence',hard=True)
    else:o={'result':{'status':'contradiction'}}
    if o['result']['status']=='contradiction':core.reset_actuality(I)
    else:core.maintain_actuality(o)
   res={}
   for mode in ('hard','graded'):
    kw={'hard':mode=='hard'}
    try:e=obs.encode([*x[j-1],*([None]*d)],ty,voc)
    except KeyError:e=None
    rr={mode:core.execute(I,e[:m],None,**kw) if e is not None else {'status':'contradiction'}}
    if version in ('3','LF2','LF3'):rr[mode+'_live']=core.maintain_actuality(core.observe(I,e[:m],None,kind='sequence',**kw),commit=False) if e is not None else {'status':'contradiction'}
    for k,z in rr.items():
     if z['status']=='contradiction':res[k]={'covered':False,'hit':False,'top':False,'unique':False};continue
     masses={}
     for b,v in zip(z['support'],z['weights']):
      if v>0:
       k2=tuple(dest[sym[str(b)]]);masses[k2]=masses.get(k2,0.)+float(v)
     truth=tuple(x[j]);best=max(masses,key=masses.get);pr=masses.get(truth,0.);res[k]=dict(covered=True,hit=pr>0,top=best==truth,unique=len(masses)==1 and pr>0,prob=pr,H=ent(list(masses.values())),sqerr=float(best!=truth),used=z.get('actuality',{}).get('temporal_used',False))
   pred.append(res)
  summary={}
  for mode in pred[0]:
   a=[v[mode] for v in pred]; c=[v for v in a if v['covered']];summary[mode]={k:float(np.mean([v[k] for v in a])) for k in ('covered','hit','top','unique')};summary[mode].update(logloss=float(np.mean([-math.log(max(v.get('prob',0),1e-12)) for v in a])),H=float(np.mean([v['H'] for v in c])) if c else None,rmse=float(np.sqrt(np.mean([v['sqerr'] for v in c]))) if c else None,temporal_used=float(np.mean([v.get('used',False) for v in a])))
  state={'B1_rows':I.Y.tolist(),'vocabulary':voc,'B1_mass':I.mass.tolist(),'B2_population':I.dyad_state['population']} if version in ('LF2','LF3') else {'B1_rows':I.Y.tolist(),'vocabulary':voc,'B1_mass':I.mass.tolist(),'B2_boundary_mass':I.dyad_state['mass2'].tolist(),'B2_temporal_edges':I.dyad_state.get('actuality3',{}).get('edges',{})}
  result={**{k:r[k] for k in ('kind','seed','shuffled','quantum')},'sample_index':i,'core':version,'growth':growth,'test':summary,'state':state,'seconds':time.monotonic()-t}
  p.write_text(json.dumps(result));print(version,i,r['kind'],r['seed'],r['shuffled'],growth[-1]['B1'],growth[-1]['B2'],round(result['seconds'],1),flush=True)
 except Exception:print('ERROR',version,i,traceback.format_exc(),flush=True)
if __name__=='__main__':
 ix=list(range(len(samples)))
 with ProcessPoolExecutor(max_workers=3) as e:list(e.map(run,ix))
