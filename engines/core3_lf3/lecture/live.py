"""Lecture observer for School 04 and experimental coupled core. Local, frozen queries."""
import argparse, json, os, sys, tempfile, math, csv
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));os.chdir(ROOT)
from syn2lab import Syn2Lab
from unified_lab import Controller
import observations as obs
TMP=tempfile.TemporaryDirectory(prefix='syn2pre-lecture-'); controllers={}
def new(key):
 c=Controller(Syn2Lab(Path(TMP.name)/(key+'.json')));controllers[key]=c;return c
def cmd(c,line):
 r=c.control(line);return r['result']
def script(c,name):
 r=cmd(c,':script lecture/scripts/'+name+'.syn');assert r['status']=='completed',r;return r['results']
def examine(c,line):
 q=cmd(c,line);return {k:v for k,v in q.items() if k!='cases_detail'}
def field(c,line):
 name,cfg,I=obs.schema(c.lab);ty=cfg['left']+cfg['right'];row=[obs.value(x,t) for x,t in zip(obs.tokens(line),ty)];assert len(row)==len(ty)
 q=cmd(c,line);e=obs.encode(row,ty,I.provenance['vocabulary']);m=I.minus.shape[1]
 n=c.lab.o.execute(name,e[:m],e[m:],hard=cfg['hard'],temperature=cfg['temperature']);w=dict(zip(n['support'],n['weights'])); weights=[w.get(z,0.) for z in I.symbols]
 entropy=-sum(v*math.log2(v) for v in weights if v);eff=1/sum(v*v for v in weights) if any(weights) else 0
 # Decoded labels / numeric endpoints, witness index retained, not sorted.
 labels=[obs.decode(y,ty,I.provenance['vocabulary'])[0][-1] for y in I.Y]
 return dict(query=line,result=q,weights=weights,labels=labels,entropy=entropy,effective=eff,native_trace=n.get('trace'),top=[dict(witness=I.symbols[i],weight=weights[i],row=obs.decode(I.Y[i],ty,I.provenance['vocabulary'])[0]) for i in sorted(range(len(weights)),key=lambda i:-weights[i])[:4]])
def tune(c,rows,test,metric,detail=False):
 temps=[];t=None
 for r in rows:
  if r['command'].startswith(':inference temperature='):t=float(r['command'].split('=')[1])
  if r['command'].startswith(':test'):temps.append(dict(T=t,value=r['result'][metric]))
 best=(max if metric=='accuracy' else min)(temps,key=lambda x:x['value']);cmd(c,':inference temperature='+str(best['T']));I=obs.schema(c.lab)[2];active=I.dyad_state is not None and os.environ.get('SYNPRE_CORE','dyad')!='legacy' and not obs.schema(c.lab)[1]['hard'];return dict(validation=temps,selected=best,test=(cmd(c,test) if detail else examine(c,test)),temperature_source='acquired_psi' if active else 'legacy_temperature')
def run(part):
 if part==1:
  c=new('wine');r=script(c,'wine_select');out=tune(c,r,':test lecture/data/wine_test.csv header=true','accuracy');out['witnesses']=len(obs.schema(c.lab)[2].symbols);return out
 if part==2:
  c=new('mixed');script(c,'mixed');return mixed(5)
 if part==3:
  streams=[]
  for kind in ('iid','periodic','markov'):
   vals=[]
   for h in (1,2,4,8):
    c=new(f'{kind}{h}');cmd(c,':new');cmd(c,f':sequence {kind} {h} s');cmd(c,':learn');cmd(c,f':read lecture/data/{kind}_train.txt');cmd(c,':freeze');v=examine(c,f':test lecture/data/{kind}_validation.txt');vals.append(dict(h=h,accuracy=v['accuracy'],coverage=v['categorical_covered']/v['cases'],witnesses=len(obs.schema(c.lab)[2].symbols)))
   best=max(vals,key=lambda v:v['accuracy']);c=controllers[f'{kind}{best["h"]}'];test=examine(c,f':test lecture/data/{kind}_test.txt');streams.append(dict(name=kind,validation=vals,selected=best,test=test))
  c=new('real');r=script(c,'real');real=tune(c,r,':test lecture/data/real_test.txt','rmse_on_covered',detail=True)
  cmd(c,':context');real['query']=field(c,'0.1 0.2 0.3 ?');real['witnesses']=len(obs.schema(c.lab)[2].symbols)
  pc=controllers['periodic2'];cmd(pc,':context');p1=field(pc,'0 1 ?');cmd(pc,':context');p2=field(pc,'1 0 ?');return dict(streams=streams,real=real,periodic_queries=[p1,p2])
 if part==4:
  c=new('sine');r=script(c,'regression');reg=tune(c,r,':test school/experiments/data/sine_test.csv header=true','rmse_on_covered',detail=True)
  with open('school/experiments/data/sine_test.csv') as f: test_rows=list(csv.DictReader(f))
  with open('school/experiments/data/sine_train.csv') as f: train_rows=list(csv.DictReader(f))
  reg['train_points']=[[float(row['x']),float(row['target'])] for row in train_rows]
  reg['points']=[[float(row['x']),d['target'][0],d['prediction'][0]] for row,d in zip(test_rows,reg['test']['cases_detail'])]
  lo=min(x[0] for x in reg['train_points']);hi=max(x[0] for x in reg['train_points'])
  reg['regions']=[dict(name=name,n=len(points),rmse=math.sqrt(sum((p[1]-p[2])**2 for p in points)/len(points))) for name,points in [('Within train range',[p for p in reg['points'] if lo<=p[0]<=hi]),('Outside train range',[p for p in reg['points'] if not lo<=p[0]<=hi])]]
  reg['queries']=[field(c,q) for q in ('0.5 ?','? 0.5','3 ?')];c=new('branches');r=script(c,'branches');return dict(regression=reg,mean=field(c,'0 ?'),map=r[-3]['result'],reverse=r[-1]['result'])
def mixed(stage):
 c=controllers['mixed'];vals=['a','x','?','33','4.1','?','?','3','?'];order=[0,1,3,4,7];return field(c,' '.join(v if i in order[:stage] else '?' for i,v in enumerate(vals)))
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  try:
   p=urlparse(self.path);q=parse_qs(p.query)
   if p.path=='/':data=(ROOT/'lecture/live.html').read_bytes();ct='text/html; charset=utf-8'
   elif p.path=='/run':data=json.dumps(run(int(q['part'][0])),allow_nan=False).encode();ct='application/json'
   elif p.path=='/mixed':data=json.dumps(mixed(int(q['stage'][0])),allow_nan=False).encode();ct='application/json'
   else:self.send_error(404);return
   self.send_response(200);self.send_header('Content-Type',ct);self.end_headers();self.wfile.write(data)
  except Exception as e:self.send_error(500,str(e))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8790);a=p.parse_args();print(f'Lecture observer: http://127.0.0.1:{a.port}',flush=True);HTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
