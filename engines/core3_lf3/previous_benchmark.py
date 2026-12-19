"""Run: python synpre_development_benchmark.py /path/to/Release04 --reps 6
Requires Linguistic Assimilation 01 add-on; uses native Lab.step and Core operations.
"""
import argparse,copy,json,os,random,re,tempfile,zipfile,hashlib,sys
from pathlib import Path
import numpy as np
K=8; N=256; TEST=128; H=(32,128,256); E=np.eye(K).tolist()
F=['constant','period2','period8','lag2_cycle','noise10','noise30','noise60','iid','debruijn3','thue_morse','fibonacci','nested','nested_shuffled','english','english_shuffled']
def debruijn(k,n):
 a=[0]*(k*n);s=[]
 def db(t,p):
  if t>n:
   if n%p==0:s.extend(a[1:p+1])
  else:
   a[t]=a[t-p];db(t+1,p)
   for j in range(a[t-p]+1,k):a[t]=j;db(t+1,t)
 db(1,1);return s
DB=debruijn(K,3)
def lag2(r,p,n,noise=0):
 s=[r.randrange(K),r.randrange(K)]
 for _ in range(n-2):s.append(r.randrange(K) if r.random()<noise else p[s[-2]])
 return s
def text_source(root):
 with zipfile.ZipFile(root/'resources/ita-eng.zip') as z:
  with z.open('ita.txt') as f:
   lines=[]
   for i,line in enumerate(f):
    if i<100000:continue
    if i>=102000:break
    lines.append(line.decode('utf8').split('\t')[0].lower())
 txt=re.sub(' +',' ',re.sub(r'[^a-z ]','',' '.join(lines)))
 return [' etaoin'.index(c) if c in ' etaoin' else 7 for c in txt]
def seq(name,j,text):
 r=random.Random(3100+j);n=N+TEST;phase=r.randrange(512)
 if name=='constant':return [j%K]*n
 if name=='period2':return [(i+j)%2 for i in range(n)]
 if name=='period8':return [(i+j)%K for i in range(n)]
 if name=='lag2_cycle' or name.startswith('noise'):return lag2(r,[(i+1)%K for i in range(K)],n,0 if name=='lag2_cycle' else int(name[5:])/100)
 if name=='iid':return [r.randrange(K) for _ in range(n)]
 if name=='debruijn3':return [DB[(phase+i)%len(DB)] for i in range(n)]
 if name in ('thue_morse','fibonacci'):
  if name=='thue_morse':bits=[i.bit_count()%2 for i in range(n+phase+5)]
  else:
   st='0'
   while len(st)<n+phase+5:st=''.join('01' if c=='0' else '0' for c in st)
   bits=list(map(int,st))
  return [4*bits[i]+2*bits[i+1]+bits[i+2] for i in range(phase,phase+n)]
 if name.startswith('nested'):
  def tree(d):
   if d==0:return [r.choice([4,5,6,7])]
   a=r.randrange(2);return [a]+tree(d-1)+tree(d-1)+[a+2]
  s=[]
  while len(s)<n:s.extend(tree(r.choice([1,2,3])))
  s=s[:n]
 elif name.startswith('english'):
  start=phase+j*900;s=text[start:start+n]
 else:raise ValueError(name)
 if name.endswith('shuffled'):
  a,b=s[:N],s[N:];r.shuffle(a);r.shuffle(b);s=a+b
 return s
def adult(root):
 from experiment import new
 from assimilation import Assimilator
 o,m=new();a=Assimilator(m)
 for e in json.loads((root/'curricula/multi/acquisition_frames.json').read_text()):a.observe(e['language'],e['text'],e['kind'],e['predicate'],e['spans'])
 return o
def digest(o,exclude=()):return hashlib.sha256(json.dumps({k:v.dump() for k,v in o.instructions.items() if k not in exclude},sort_keys=True).encode()).hexdigest()
def episode(lab,s,checks=()):
 lab.start(dict(mode='temporal',policy='learn',name='seed',schema=['onehot8']));snap={}
 for i,x in enumerate(s,1):
  lab.step(dict(position=i-1,a=E[x]),publish=False)
  if i in checks:snap[i]=copy.deepcopy(lab.o.instructions['seed'])
 return lab.o.instructions['seed'],snap
def matrix(c,I):
 p=[]
 for x in E:
  r=c.execute(I,minus=x,hard=True);p.append(r['plus'] if r['plus'] is not None else [0]*K)
 return np.array(p)
def score(p,s):
 x=np.array(s[:-2]);y=np.array(s[2:]);r=p[x];covered=r.sum(1)>0;r=r.copy();r[~covered]=1/K;r=.99*r+.01/K;v=r[np.arange(len(y)),y];ties=np.isclose(r,r.max(axis=1,keepdims=True),rtol=0,atol=1e-12)
 return dict(bpc=float(-np.log2(v).mean()),acc=float((ties[np.arange(len(y)),y]/ties.sum(1)).mean()),coverage=float(covered.mean()))
def closure(c,I):
 Q=c.quotient(I,'quot');p=matrix(c,Q);rows=p.sum(1)>0;entropy=float(-np.sum(p*np.log2(np.maximum(p,1e-300)))/max(1,rows.sum()));supports=set();maps=set();exact=set();cur=Q
 for d in range(1,9):
  for J in [cur,c.reverse(cur,'rev')]:
   a=matrix(c,J);supports.add(tuple((a>1e-12).ravel()));mx=a.max(1);unique=(np.isclose(a,mx[:,None],rtol=0,atol=1e-12).sum(1)==1)
   if np.all((mx>0)&unique):
    key=tuple(a.argmax(1));maps.add(key)
    if np.all(mx>1-1e-12):exact.add(key)
  if d<8:
   try:cur=c.quotient(c.compose(cur,Q,'join'),'power')
   except ValueError as e:
    if 'empty composition' not in str(e):raise
    break
 return dict(witnesses=len(I.symbols),alphabet_coverage=float(rows.mean()),entropy=entropy,support_closure=len(supports),graded_maps=len(maps),exact_maps=len(exact))
def main():
 p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('--reps',type=int,default=6);p.add_argument('--out',default=str(Path(__file__).with_name('synpre_development_results.json')));args=p.parse_args();root=Path(args.root).resolve();sys.path.insert(0,str(root));os.chdir(root)
 from lab import Lab
 from synpre import BipolarOS
 base=adult(root);ah=digest(base);text=text_source(root);results=[];controls=[];curr=json.loads((root/'curricula/student_01_all.json').read_text())
 with tempfile.TemporaryDirectory() as td:
  path=Path(td)/'unused.json';print('adult objects',len(base.instructions),'witnesses',sum(len(i.symbols) for i in base.instructions.values()),flush=True)
  for j in range(args.reps):
   r=random.Random(9100+j);perm=list(range(K));r.shuffle(perm);target=[0]*K
   for a,b in zip(perm,perm[1:]+perm[:1]):target[a]=b
   if target==[(i+1)%K for i in range(K)]:target=[(i-1)%K for i in range(K)]
   probe=lag2(random.Random(15000+j),target,H[-1]+TEST,0);learn,exam=probe[:H[-1]],probe[H[-1]:]
   l=Lab(path);_,ss=episode(l,learn,H);controls.append({str(h):score(matrix(l.o.core,ss[h]),exam) for h in H})
   for name in F:
    s=seq(name,j,text);pair=[]
    for age in ['newborn','adult']:
     l=Lab(path);l.o=copy.deepcopy(base) if age=='adult' else BipolarOS();before=l.o.core.ticks
     I,_=episode(l,s[:N]);init_ticks=l.o.core.ticks-before;initial_digest=digest(l.o,exclude=tuple(k for k in l.o.instructions if k!='seed'))
     initial=score(matrix(l.o.core,I),s[N:]);initial.update(closure(l.o.core,I));initial['native_ticks_learning']=init_ticks
     _,ss=episode(l,learn,H);transfer={str(h):score(matrix(l.o.core,ss[h]),exam) for h in H};final_digest=digest(l.o,exclude=tuple(k for k in l.o.instructions if k!='seed'))
     retained=(digest(l.o,exclude=('seed',))==ah) if age=='adult' else True
     if age=='newborn':
      l.o.curriculum(curr);math_equal=all(l.o.instructions[k].dump()==base.instructions[k].dump() for k in l.o.instructions if k!='seed')
     else:math_equal=retained
     row=dict(family=name,seed=j,age=age,initial=initial,transfer=transfer,initial_digest=initial_digest,final_digest=final_digest,prior_education_retained=retained,math_curriculum_equal=math_equal);results.append(row);pair.append(row)
    assert pair[0]['initial']==pair[1]['initial'] and pair[0]['transfer']==pair[1]['transfer'] and pair[0]['initial_digest']==pair[1]['initial_digest'] and pair[0]['final_digest']==pair[1]['final_digest']
   print('completed seed',j,flush=True)
 summary={}
 for name in F:
  v=[r for r in results if r['family']==name and r['age']=='newborn'];summary[name]={k:float(np.mean([r['initial'][k] for r in v])) for k in v[0]['initial']};summary[name]['transfer']={str(h):{k:float(np.mean([r['transfer'][str(h)][k] for r in v])) for k in v[0]['transfer'][str(h)]} for h in H}
 out=dict(config=dict(K=K,initial=N,test=TEST,transfer_checkpoints=H,reps=args.reps,adult_objects=len(base.instructions),adult_witnesses=sum(len(i.symbols) for i in base.instructions.values()),smoothing=.01,adult_hash=ah),summary=summary,raw=results,fresh_controls=controls)
 Path(args.out).write_text(json.dumps(out,indent=2));print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
