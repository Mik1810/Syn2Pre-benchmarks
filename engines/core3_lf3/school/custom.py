"""Student-defined supervised classification and finite categorical sequence experiments.
All inference uses the shipped Core or dyad.Probe. File parsing, scaling and
label readouts are explicit host-side protocols, not acquired kernel primitives.
"""
import csv, json, math, shlex
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from synpre import BipolarOS
from dyad import tables, valid_name
from control_language import vec
from .bench import teach, chain, digest, install_demo, counts, walks, bfs, solve

TEMPS=(.01,.03,.1,.3,1.,3.)

def separate(*paths):
    p=[Path(x).resolve() for x in paths]
    if len(set(p))!=len(p): raise ValueError('Use distinct train, validation and test files')
    return p

def load_csv(path, missing=False, target_name="label"):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        reader=csv.reader(f); head=next(reader,None)
        if not head or len(head)<2 or head[-1]!=target_name or len(set(head))!=len(head):
            raise ValueError('CSV requires distinct feature headers and final column '+target_name)
        x=[];y=[]
        for n,row in enumerate(reader,2):
            if len(row)!=len(head) or not row[-1].strip(): raise ValueError(f'Bad CSV row {n}')
            v=[np.nan if missing and s.strip() in ('','?') else float(s) for s in row[:-1]]
            if any(not math.isfinite(a) and not (missing and math.isnan(a) and row[j].strip() in ('','?')) for j,a in enumerate(v)):
                raise ValueError(f'Nonfinite feature at row {n}')
            x.append(v);y.append(row[-1])
    if not x or len(head)>513:raise ValueError('Need nonempty CSV with 1–512 features')
    return head[:-1],np.asarray(x,float),y

def posterior(o,I,x,T=None):
    m=I.provenance
    if m.get('protocol')!='school.csv_classifier.v1':raise ValueError('Not a School CSV classifier')
    if x is None:x=[None]*len(m['features'])
    if len(x)!=len(m['features']):raise ValueError('Feature dimension mismatch')
    obs=[None if v is None or np.isnan(v) else (float(v)-mu)/sd for v,mu,sd in zip(x,m['mean'],m['scale'])]
    r=o.core.execute(I,minus=obs,temperature=m['temperature'] if T is None else T)
    p=np.bincount(I.plus[:,0].astype(int),weights=r['weights'],minlength=len(m['labels']))
    return p,obs,r

def fit_classifier(o,name,train,validation):
    valid_name(name);train,validation=separate(train,validation)
    h,X,y=load_csv(train);hv,V,z=load_csv(validation,True)
    labels=sorted(set(y));ix={s:i for i,s in enumerate(labels)}
    if h!=hv or len(labels)<2 or set(z)-set(labels):raise ValueError('Validation must match feature order and closed training label set')
    mu=X.mean(0);sd=X.std(0);sd[sd==0]=1
    Z=(X-mu)/sd;I=o.educate(name,[(a.tolist(),[ix[b]]) for a,b in zip(Z,y)])
    I.provenance.update(protocol='school.csv_classifier.v1',features=h,labels=labels,mean=mu.tolist(),scale=sd.tolist(),temperature=.1,train_rows=len(X),validation_rows=len(V))
    scores=[sum(int(posterior(o,I,a,t)[0].argmax())==ix[b] for a,b in zip(V,z)) for t in TEMPS]
    I.provenance.update(temperature=TEMPS[int(np.argmax(scores))],validation_correct=dict(zip(map(str,TEMPS),map(int,scores))))
    return I

def classify(o,name,x):
    I=o.instructions[name];p,obs,r=posterior(o,I,x);labels=I.provenance['labels'];return dict(label=labels[int(p.argmax())],class_weights=dict(zip(labels,p.tolist())),observed=sum(v is not None for v in obs),work=r['work'])

def classifier_benchmark(train,validation,test):
    train,validation,test=separate(train,validation,test);o=BipolarOS();I=fit_classifier(o,'custom.classifier',train,validation);m=I.provenance
    h,X,y=load_csv(test,True);labels=m['labels'];ix={s:i for i,s in enumerate(labels)}
    if h!=m['features'] or set(y)-set(labels):raise ValueError('Test schema or closed label set differs from education')
    before=digest(o);correct=nn=0;bits=0.;work=0;conf=np.zeros((len(labels),len(labels)),int);rows=[]
    for x,s in zip(X,y):
        p,obs,r=posterior(o,I,x);i=ix[s];j=int(p.argmax());mask=np.array([v is not None for v in obs]);v=np.array([a for a in obs if a is not None]);dist=((I.minus[:,mask]-v)**2).sum(1);nearest=int(I.plus[int(dist.argmin()),0]);correct+=i==j;nn+=i==nearest;conf[i,j]+=1;bits-=math.log2(max(1e-300,float(p[i])));work+=r['work'];rows.append(dict(truth=s,predicted=labels[j],nearest=labels[nearest],weights=p.tolist(),observed=int(mask.sum())))
    assert before==digest(o)
    return dict(task='custom_classifier',train=m['train_rows'],validation=m['validation_rows'],test=len(y),labels=labels,temperature=m['temperature'],validation_correct=m['validation_correct'],accuracy=correct/len(y),nearest_accuracy=nn/len(y),bits=bits/len(y),confusion=conf.tolist(),work=work,frozen=True,examples=rows)

def regression_read(o,I,x,T=None):
    m=I.provenance
    if m.get('protocol')!='school.csv_regression.v1':raise ValueError('Not a School scalar regression object')
    if x is None:x=[None]*len(m['features'])
    if len(x)!=len(m['features']):raise ValueError('Feature dimension mismatch')
    obs=[None if v is None or np.isnan(v) else (float(v)-mu)/sd for v,mu,sd in zip(x,m['mean'],m['scale'])]
    r=o.core.execute(I,minus=obs,temperature=m['temperature'] if T is None else T)
    return float(r['plus'][0]),obs,r

def real_targets(y):
    v=np.asarray(y,dtype=float)
    if not np.isfinite(v).all():raise ValueError('Regression targets must be finite numbers')
    return v

def fit_regression(o,name,train,validation):
    valid_name(name);train,validation=separate(train,validation)
    h,X,y=load_csv(train,target_name='target');hv,V,z=load_csv(validation,True,'target');y,z=real_targets(y),real_targets(z)
    if h!=hv:raise ValueError('Validation feature order differs from training')
    mu=X.mean(0);sd=X.std(0);sd[sd==0]=1
    I=o.educate(name,[(a.tolist(),[float(b)]) for a,b in zip((X-mu)/sd,y)])
    I.provenance.update(protocol='school.csv_regression.v1',features=h,mean=mu.tolist(),scale=sd.tolist(),temperature=.1,train_rows=len(X),validation_rows=len(V))
    errors=[float(np.mean([(regression_read(o,I,a,t)[0]-b)**2 for a,b in zip(V,z)])) for t in TEMPS]
    I.provenance.update(temperature=TEMPS[int(np.argmin(errors))],validation_mse=dict(zip(map(str,TEMPS),errors)))
    return I

def regress(o,name,x):
    pred,obs,r=regression_read(o,o.instructions[name],x);return dict(prediction=pred,observed=sum(v is not None for v in obs),work=r['work'])

def regression_benchmark(train,validation,test):
    train,validation,test=separate(train,validation,test);o=BipolarOS();I=fit_regression(o,'custom.regression',train,validation);m=I.provenance
    h,X,y=load_csv(test,True,'target');y=real_targets(y)
    if h!=m['features']:raise ValueError('Test schema differs from training')
    before=digest(o);rows=[];mean=float(I.plus[:,0].mean());work=0
    for x,s in zip(X,y):
        p,obs,r=regression_read(o,I,x);mask=np.asarray([v is not None for v in obs]);v=np.array([a for a in obs if a is not None]);dist=((I.minus[:,mask]-v)**2).sum(1);near=float(I.plus[int(dist.argmin()),0]);work+=r['work'];rows.append(dict(truth=float(s),prediction=p,nearest=near,training_mean=mean,observed=int(mask.sum())))
    metrics={}
    for k in ('prediction','nearest','training_mean'):
        d=np.array([r[k]-r['truth'] for r in rows]);metrics[k]=dict(rmse=float(np.sqrt(np.mean(d*d))),mae=float(np.mean(abs(d))))
    assert before==digest(o)
    return dict(task='custom_regression',train=m['train_rows'],validation=m['validation_rows'],test=len(y),temperature=m['temperature'],validation_mse=m['validation_mse'],metrics=metrics,work=work,frozen=True,examples=rows)

def load_sequences(path):
    episodes=[]
    with Path(path).open(encoding='utf-8') as f:
        for i,line in enumerate(f,1):
            if not line.strip():continue
            a=json.loads(line)
            if not isinstance(a,list) or not 3<=len(a)<=1000 or any(type(v) is not int or abs(v)>10**12 for v in a):raise ValueError(f'Line {i}: expected 3–1000 integer tokens')
            episodes.append(a)
    if not episodes:raise ValueError('No episodes')
    return episodes

def fit_sequence(o,name,path):
    valid_name(name);ep=load_sequences(path)
    if tables(o,name)!=(None,None):raise ValueError('Choose a fresh sequence name')
    teach(o,name,[[ (v,) for v in a ] for a in ep]);I,J=tables(o,name)
    I.provenance.update(protocol='school.integer_sequence.v1',episodes=len(ep))
    return I,J

def next_counts(o,name,a,b):
    if any(type(x) is not int or abs(x)>10**12 for x in (a,b)):raise ValueError('Context requires integer tokens of magnitude <= 10^12')
    I,J=tables(o,name)
    if I is None or J is None or I.provenance.get('protocol')!='school.integer_sequence.v1':raise ValueError('Fit a School integer sequence first')
    p=chain(o,name,[(a,),(b,),None],None);one=Counter()
    for j in p.D[-1]:one[int(I.plus[j,0])]+=float(I.mass[j])
    p.run();two=Counter()
    for j in p.Z[0]:two[int(I.plus[p.edges[j][1],0])]+=float(J.mass[j])
    return one,two,p

def predict_next(o,name,a,b):
    one,two,p=next_counts(o,name,a,b)
    def out(c):
        n=sum(c.values());return dict(status='empty' if not n else 'unique' if len(c)==1 else 'ambiguous',weights={str(k):v/n for k,v in sorted(c.items())} if n else {},top1=min(c,key=lambda k:(-c[k],k)) if n else None)
    return dict(B1=out(one),B2=out(two),cycles=p.cycles,work=p.work,trace=p.trace)

def sequence_benchmark(train,test):
    train,test=separate(train,test);o=BipolarOS();fit_sequence(o,'custom.sequence',train);before=digest(o);flat=defaultdict(Counter)
    for a in load_sequences(train):
        for x,y,z in zip(a,a[1:],a[2:]):flat[x,y][z]+=1
    metrics={k:Counter() for k in ('B1','B2','flat_second_order')};work=cycles=n=0
    for a in load_sequences(test):
        for x,y,z in zip(a,a[1:],a[2:]):
            one,two,p=next_counts(o,'custom.sequence',x,y);ref=flat[x,y];assert two==ref
            for k,c in zip(metrics,(one,two,ref)):
                m=metrics[k];m['unique_correct']+=len(c)==1 and z in c;m['truth_retained']+=z in c;m['empty']+=not c;m['ambiguous']+=len(c)>1;m['top1_correct']+=bool(c) and min(c,key=lambda k:(-c[k],k))==z
            n+=1;work+=p.work;cycles+=p.cycles
    assert before==digest(o)
    return dict(task='custom_sequence',queries=n,metrics={k:dict(v) for k,v in metrics.items()},mean_cycles=cycles/n,mean_work=work/n,**counts(o,'custom.sequence'),frozen=True)

def state_vector(v,dimension=None,partial=False):
    if not isinstance(v,list) or not 1<=len(v)<=512 or dimension is not None and len(v)!=dimension:
        raise ValueError('State vector dimension mismatch')
    if any(not (partial and a is None) and (type(a) is not int or abs(a)>10**12) for a in v):
        raise ValueError('State vectors require integer coordinates (null only in a goal)')
    return tuple(v)

def load_edges(path):
    raw=json.loads(Path(path).read_text(encoding='utf-8'));edges=set();dim=None
    if not isinstance(raw,list) or not raw:raise ValueError('Expected nonempty JSON edge array')
    for e in raw:
        if not isinstance(e,list) or len(e)!=2:raise ValueError('Edge must be [source_vector, target_vector]')
        a=state_vector(e[0],dim);dim=len(a);b=state_vector(e[1],dim);edges.add((a,b))
    if not ({a for a,b in edges}&{b for a,b in edges}):raise ValueError('Current navigation adapter requires at least one two-edge walk')
    return sorted(edges),dim

def fit_navigation(o,name,path):
    valid_name(name);edges,dim=load_edges(path)
    if tables(o,name)!=(None,None):raise ValueError('Choose a fresh navigation name')
    I,J=teach(o,name,walks(edges));I.provenance.update(protocol='school.navigation.v1',edge_count=len(edges));return I,J

def navigation_benchmark(edge_file,query_file):
    edge_file,query_file=separate(edge_file,query_file);edges,dim=load_edges(edge_file);E=set(edges);states={v for e in E for v in e}
    q=json.loads(query_file.read_text(encoding='utf-8'))
    if not isinstance(q,list) or not q:raise ValueError('Expected nonempty JSON query array')
    o=BipolarOS();fit_navigation(o,'custom.navigation',edge_file);before=digest(o);records=[]
    for item in q:
        if not isinstance(item,dict) or set(item)!={'start','goal','max_depth'}:raise ValueError('Query fields: start, goal, max_depth')
        start=state_vector(item['start'],dim);goal=state_vector(item['goal'],dim,True);d=item['max_depth']
        if start not in states or type(d) is not int or not 1<=d<=63:raise ValueError('Start must be an acquired state; horizon 1–63')
        match=lambda v:all(b is None or a==b for a,b in zip(v,goal));ref,bwork=bfs(edges,start,match)
        path,work,cycles,trace=solve(o,'custom.navigation',start,goal,d)
        length=None if path is None else len(path)-1;ref_length=None if ref is None else len(ref)-1
        expected=ref_length if ref_length is not None and ref_length<=d else None
        valid=path is None or path[0]==start and match(path[-1]) and all((a,b) in E for a,b in zip(path,path[1:]))
        assert valid and length==expected
        records.append(dict(start=start,goal=goal,max_depth=d,path=path,length=length,bfs_length=ref_length,status='found' if path is not None else 'unreachable_in_supplied_graph' if ref is None else 'beyond_horizon',dyad_work=work,bfs_edge_scans=bwork,cycles=cycles,horizons=trace))
    assert before==digest(o)
    return dict(task='custom_navigation',edges=len(edges),states=len(states),queries=len(records),bounded_agreement=len(records),frozen=True,**counts(o,'custom.navigation'),examples=records)

HELP='''\nCustom data experiments (School 03):
:school-fit NAME TRAIN.csv VALID.csv     fit graded classifier, train-only scaling
:school-predict NAME V                   class weights; ? is missing feature
:school-fit-regression NAME TRAIN.csv VALID.csv  fit scalar numerical target
:school-regress NAME V                   weighted real completion
:school-fit-sequence NAME TRAIN.jsonl    learn integer episodes, reset at each line
:school-next NAME A B                    one-step next-token supports and probabilities
:school-fit-graph NAME EDGES.json        teach supplied state transitions and legal walks
'''

def dispatch(lab,line):
    cmd,*a=shlex.split(line)
    if cmd==':school-fit' and len(a)==3:
        o=BipolarOS();I=fit_classifier(o,*a);install_demo(lab,o);lab.probe=None;lab.probe_name=None;return dict(object=I.name,**I.provenance)
    if cmd==':school-fit-regression' and len(a)==3:
        o=BipolarOS();I=fit_regression(o,*a);install_demo(lab,o);lab.probe=None;lab.probe_name=None;return dict(object=I.name,**I.provenance)
    if cmd==':school-regress' and len(a)==2:
        lab.probe=None;lab.probe_name=None;return regress(lab.o,a[0],vec(a[1]))
    if cmd==':school-predict' and len(a)==2:
        lab.probe=None;lab.probe_name=None;return classify(lab.o,a[0],vec(a[1]))
    if cmd==':school-fit-sequence' and len(a)==2:
        o=BipolarOS();fit_sequence(o,*a);install_demo(lab,o);lab.probe=None;lab.probe_name=None;return dict(name=a[0],**counts(o,a[0]))
    if cmd==':school-fit-graph' and len(a)==2:
        o=BipolarOS();fit_navigation(o,*a);install_demo(lab,o);lab.probe=None;lab.probe_name=None;return dict(name=a[0],**counts(o,a[0]))
    if cmd==':school-next' and len(a)==3:
        lab.probe=None;lab.probe_name=None;return predict_next(lab.o,a[0],int(a[1]),int(a[2]))
    raise ValueError('Use :school-help for custom experiment syntax')
