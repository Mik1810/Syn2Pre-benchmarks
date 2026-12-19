"""Persistent developmental controller for unmodified SynPre 2.0.
Chronological evidence -> candidate regulation -> native reification -> reuse.
Bounded, typed symbolic observer language; host implements enumeration and counts.
"""
import json, math, os, copy
from pathlib import Path
import numpy as np
from synpre import BipolarOS, Instruction
K=8; ALPHA=.25; E=np.eye(K)

def lag(s,d):
 a=np.full(len(s),-1,dtype=np.int64)
 if d<len(s):a[d:]=s[:-d]
 return a

def pair(a,b):
 # Injective Cantor address, unlike radix-8 for arbitrary class indices.
 valid=(a>=0)&(b>=0);a=np.where(valid,a,0);b=np.where(valid,b,0)
 if np.any(a+b>100000000):raise ValueError('address budget exceeded')
 return np.where(valid,(a+b)*(a+b+1)//2+b,-1)

def freeze(x):return tuple(freeze(v) for v in x) if isinstance(x,list) else x

def logic_library(o):
 # Discover all binary Boolean truth functions by minterm composition from taught objects.
 # No target-specific formula or data is consulted; unary/constant functions excluded.
 if not all(n in o.instructions for n in ('fol.and','fol.or','fol.not')):return {}
 def call(n,v):return int(round(o.execute('fol.'+n,minus=v,hard=True)['plus'][0]))
 truth={}
 for mask in range(16):
  bits=[]
  for a in range(2):
   for b in range(2):
    z=0
    for i in range(4):
     if mask>>i&1:
      x= a if i//2 else call('not',[a]);y=b if i%2 else call('not',[b]);z=call('or',[z,call('and',[x,y])])
    bits.append(z)
  if bits[0]==bits[1] and bits[2]==bits[3] or bits[0]==bits[2] and bits[1]==bits[3]:continue
  tab=np.array([[sum(bits[2*(a>>i&1)+(b>>i&1)]<<i for i in range(3)) for b in range(K)] for a in range(K)])
  truth[mask]=tab
  name=f'dev.logic.{mask}'
  o.install(Instruction(name,[[a,b] for a in range(K) for b in range(K)],[[int(tab[a,b])] for a in range(K) for b in range(K)],[str(i) for i in range(K*K)],provenance={'constructed_from':['fol.and','fol.or','fol.not'],'truth_mask':mask,'interface':'bitwise 3-bit lift'}))
 return truth

def fit(f,s,idx):
 x=f[idx];y=s[idx];u,inv=np.unique(x[x>=0],return_inverse=True);c=np.bincount(inv*K+y[x>=0],minlength=len(u)*K).reshape(-1,K)
 p=np.bincount(y,minlength=K)+ALPHA;p=p/p.sum()
 return u,c,p

def partition(c):
 if not len(c):return np.array([],int),c
 g=np.gcd.reduce(c,axis=1);_,lut=np.unique(c//g[:,None],axis=0,return_inverse=True);group=np.zeros((lut.max()+1,K),int);np.add.at(group,lut,c)
 return lut,group

def index(u,x):
 if not len(u):return np.full(len(x),-1,int)
 i=np.searchsorted(u,x);i=np.minimum(i,len(u)-1);return np.where(u[i]==x,i,-1)

def probs(u,c,p,x):
 a=np.tile(p,(len(x),1));i=index(u,x);v=i>=0
 if v.any():a[v]=(c[i[v]]+ALPHA)/(c[i[v]].sum(1,keepdims=True)+K*ALPHA)
 return a

def metrics(p,y):
 ties=np.isclose(p,p.max(1,keepdims=True),rtol=0,atol=1e-12);return {'bps':float(-np.log2(p[np.arange(len(y)),y]).mean()),'acc':float((ties[np.arange(len(y)),y]/ties.sum(1)).mean())}

class Developmental:
 def __init__(self,o=None,*,horizon=8,bank_limit=12,logic=True,feedback=True,persist=True,mode='adaptive'):
  self.o=o if o is not None else BipolarOS();self.horizon=horizon;self.bank_limit=bank_limit;self.feedback=feedback;self.persist=persist;self.mode=mode;self.tables=logic_library(self.o) if logic else {};self.bank=[];self.records={};self.serial=0;self.trace=[];self.s=[];self.targets=[];self.active=None;self.scope=None;self.local=[];self.cost=0
 def begin(self,scope='stream'):
  self.s=[];self.targets=[];self.active=None;self.scope=scope;self.local=[]
 def observe(self,x,target=True):
  if not 0<=int(x)<K:raise ValueError('expected symbol 0..7')
  if target:self.targets.append(len(self.s))
  self.s.append(int(x))
 def feature(self,s,spec,cache):
  if spec in cache:return cache[spec]
  tag=spec[0]
  if tag=='lag':v=lag(s,spec[1])
  elif tag=='pair':v=pair(self.feature(s,spec[1],cache),self.feature(s,spec[2],cache))
  elif tag=='op':
   a=self.feature(s,spec[2],cache);b=self.feature(s,spec[3],cache);ok=(a>=0)&(a<K)&(b>=0)&(b<K);v=np.where(ok,self.tables[spec[1]][np.where(ok,a,0),np.where(ok,b,0)],-1)
  elif tag=='ref':
   r=self.records[spec[1]];x=self.feature(s,r['spec'],cache);i=index(r['keys'],x);v=np.where(i>=0,r['classes'][np.maximum(i,0)],-1)
  else:raise ValueError(tag)
  cache[spec]=v;return v
 def candidates(self):
  raw=[('lag',i) for i in range(1,self.horizon+1)];
  if self.mode=='fixed':return [('lag',2)]
  refs=[('ref',x) for x in (self.bank+self.local) if self.records[x]['scope']==self.scope] if self.feedback else []
  p=[('pair',a,b) for i,a in enumerate(raw) for b in raw[i+1:]]
  # Raw triple branch: an equal opportunity to use longer contexts.
  p += [('pair',('pair',raw[i],raw[j]),raw[k]) for i in range(min(4,len(raw))) for j in range(i+1,min(4,len(raw))) for k in range(j+1,min(4,len(raw)))]
  ops=[]
  if self.tables:
   # Framed 3-input experiments use exactly the same generic interface for every task.
   # On streams allow pairs up to lag 4; recursive ternary expressions for recent lags.
   rr=raw[:min(4,len(raw))];ops=[('op',m,a,b) for m in self.tables for a in rr for b in rr if a!=b]
   # Compose commutative and directional truth functions, bounded depth two.
   if len(rr)>=3:
    for i,j,k in [(0,1,2),(0,2,1),(1,2,0)]:
     for m in self.tables:
      for n in self.tables:ops.append(('op',m,('op',n,rr[i],rr[j]),rr[k]))
  combos=[('pair',a,b) for a in refs for b in raw[:4]]
  return list(dict.fromkeys(raw+p+refs+combos+ops))
 def depth(self,s):
  if s[0]=='lag':return 1
  if s[0]=='ref':return 1 # reusable object is an atomic invocation; storage cost tracked separately
  if s[0]=='pair':return 1+self.depth(s[1])+self.depth(s[2])
  return 1+self.depth(s[2])+self.depth(s[3])
 def materialize(self,spec,f,s,idx,scope):
  u,c,p=fit(f,s,idx);lut,g=partition(c);self.serial+=1;n=f'dev.r{self.serial:05d}'
  if not len(u):raise ValueError('empty observer')
  O=Instruction(n+'.observe',[[int(x)] for x in u],[[int(x)] for x in lut],[str(i) for i in range(len(u))],provenance={'spec':spec,'scope':scope})
  P=Instruction(n+'.complete',[[i] for i in range(len(g)) for _ in range(K)],[E[j] for i in range(len(g)) for j in range(K)],[f'{i}:{j}' for i in range(len(g)) for j in range(K)],(g+ALPHA).ravel(),provenance={'observer':O.name})
  self.o.install(O);self.o.install(P);J=self.o.quotient(self.o.compose(O.name,P.name,n+'.join').name,n+'.relation');del self.o.instructions[n+'.join']
  # Compile native observer execution into a verified finite cache.
  native_lut=np.array([round(self.o.execute(O.name,minus=[int(x)],hard=True)['plus'][0]) for x in u],int);assert np.array_equal(native_lut,lut)
  self.records[n]={'spec':spec,'keys':u,'classes':native_lut,'prior':p,'scope':scope,'groups':len(g),'examples':len(idx)}
  return n
 def cycle(self):
  s=np.asarray(self.s,dtype=int);idx=np.asarray([i for i in self.targets if i>=self.horizon],int)
  if len(idx)<6:raise ValueError('need >=6 targets beyond initial horizon')
  split=max(4,int(.75*len(idx)));tr,va=idx[:split],idx[split:];cache={};scores=[];specs=[];details=[]
  marginal=fit(np.full(len(s),-1),s,tr)[2];null=metrics(np.tile(marginal,(len(va),1)),s[va])['bps']
  for spec in self.candidates():
   f=self.feature(s,spec,cache);u,c,p=fit(f,s,tr)
   if not len(u):continue
   lut,g=partition(c);ii=index(u,f[va]);pp=probs(np.arange(len(g)),g,p,np.where(ii>=0,lut[np.maximum(ii,0)],-1));loss=metrics(pp,s[va])['bps']
   # Cost proportional to description and observed table size, not future labels.
   cost=.012*self.depth(spec)+.008*math.log2(1+len(u)+len(g));specs.append(spec);scores.append(loss+cost);details.append((loss,len(u),len(g)))
  self.cost+=len(scores);k=self.o.core.choose(list(range(len(scores))),scores);spec=specs[k];loss,nc,ng=details[k]
  n=self.materialize(spec,self.feature(s,spec,cache),s,idx,self.scope);self.active=n
  accepted=loss+.05<null and ng>1
  if self.feedback and accepted:self.local=(self.local+[n])[-2:]
  r=dict(n=len(idx),selected=spec,observer=n,validation_bps=loss,null_bps=null,objective=scores[k],contexts=nc,classes=ng,candidates=len(scores),accepted=accepted)
  self.trace.append(r);return r
 def predict(self,s,idx,observer=None):
  n=observer or self.active;r=self.records[n];f=self.feature(np.asarray(s,dtype=int),r['spec'],{})[idx];p=[]
  # Actual frozen predictions use native composed relation. Cache duplicate queries only.
  cached={}
  for v in f:
   v=int(v)
   if v not in cached:
    q=self.o.execute(n+'.relation',minus=[v],hard=True)['plus'];cached[v]=r['prior'] if q is None else np.asarray(q)
   p.append(cached[v])
  return np.asarray(p)
 def end(self):
  if self.persist and self.feedback and self.active and self.trace[-1]['accepted']:
   self.bank=([x for x in self.bank if x!=self.active]+[self.active])[-self.bank_limit:]
  return self.active
 def save(self,path):
  path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
  d=dict(version=1,os=dict(instructions=[i.dump() for i in self.o.instructions.values()],history=self.o.history,stats=self.o.stats,pending=self.o.pending,ticks=self.o.core.ticks,audit=self.o.core.audit),config=dict(horizon=self.horizon,bank_limit=self.bank_limit,feedback=self.feedback,persist=self.persist,mode=self.mode),tables={str(k):v.tolist() for k,v in self.tables.items()},bank=self.bank,records={n:{k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in r.items()} for n,r in self.records.items()},serial=self.serial,trace=self.trace,s=self.s,targets=self.targets,active=self.active,scope=self.scope,local=self.local,cost=self.cost)
  tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(d,allow_nan=False));os.replace(tmp,path)
 @classmethod
 def load(cls,path):
  d=json.loads(Path(path).read_text());o=BipolarOS();od=d['os'];[o.install(Instruction.load(i)) for i in od['instructions']];o.history=od['history'];o.stats=od['stats'];o.pending=od['pending'];o.core.ticks=od['ticks'];o.core.audit=od['audit'];m=cls(o,logic=False,**d['config']);m.tables={int(k):np.asarray(v) for k,v in d['tables'].items()}
  for k in ('bank','records','serial','trace','s','targets','active','scope','local','cost'):setattr(m,k,d[k])
  for r in m.records.values():
   r['spec']=freeze(r['spec'])
   for k in ('keys','classes','prior'):r[k]=np.asarray(r[k])
  return m
