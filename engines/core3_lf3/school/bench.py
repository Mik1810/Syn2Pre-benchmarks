"""Reproducible experiments. The only dyad inference is dyad.Probe.
Python supplies sensory episodes, metrics, and path readout (not search).
BFS, nearest neighbor and n-gram are independent reference algorithms.
"""
import argparse, json, time, hashlib, shlex, re, zipfile, itertools, math
from collections import defaultdict, deque, Counter
from pathlib import Path
import numpy as np
from synpre import BipolarOS
from control_language import vec
from dyad import ADAPTER, append, names, tables, Probe
ROOT=Path(__file__).resolve().parent
TASKS=('classifier','sequence','graph','planner','clique')

def teach(o,name,episodes,mode='temporal'):
    n1,n2=names(name); meta=dict(adapter=ADAPTER,name=name,mode=mode,schema=['school/vector'] if mode=='temporal' else ['school/features','school/label'],quantum=0.)
    for episode in episodes:
        prev=None
        pairs=zip(episode,episode[1:]) if mode=='temporal' else episode
        for a,b in pairs:
            I,J=tables(o,name)
            w,_=append(o,n1,I,list(a),list(b),0,dict(meta,field='B1'))
            if prev is not None:append(o,n2,J,[prev],[w],0,dict(meta,field='B2',addresses=n1))
            prev=w
    return tables(o,name)

def probe(o,name,clamps,rounds=0):
    I,J=tables(o,name);p=Probe.observe(o.core,I,J,clamps)
    if rounds is not None:p.run(rounds)
    return p

def chain(o,name,values,rounds=0):return probe(o,name,list(zip(values,values[1:])),rounds)
def counts(o,name):return {f'B{i+1}':len(t.symbols) if t else 0 for i,t in enumerate(tables(o,name))}
def digest(o):return hashlib.sha256(json.dumps([i.dump() for i in o.instructions.values()],sort_keys=True).encode()).hexdigest()
def single(v):return (int(v),)
def score_support(s,y):return len(s)==1 and y in s, y in s, len(s)==0

def soft_class(o,I,x,T,posterior=False):
    r=o.core.execute(I,minus=np.asarray(x).tolist(),temperature=T)
    p=np.bincount(I.plus[:,0].astype(int),weights=r['weights'],minlength=3)
    return p.tolist() if posterior else int(np.argmax(p))

def iris_education(o,seed,name):
    """Teacher encodes features; train-only scaling/binning, validation-only T."""
    rng=np.random.default_rng(seed)
    data=np.loadtxt(ROOT/'data/iris.csv',delimiter=',',skiprows=1); X=data[:,:4];y=data[:,4].astype(int)
    splits=[[],[],[]]
    for c in range(3):
        ix=rng.permutation(np.flatnonzero(y==c))
        for s,block in zip(splits,np.split(ix,[30,40])):s.extend(block)
    tr,va,te=map(np.asarray,splits); mu=X[tr].mean(0);sd=X[tr].std(0);Z=(X-mu)/sd
    I=o.educate(name+'.soft',[(Z[i].tolist(),[int(y[i])]) for i in tr])
    temps=[.03,.1,.3,1.,3.]; T=max(temps,key=lambda t:sum(soft_class(o,I,Z[i],t)==y[i] for i in va))
    bins=np.quantile(X[tr],[.25,.5,.75],axis=0); Q=np.stack([np.searchsorted(bins[:,j],X[:,j],side='right') for j in range(4)],1)
    teach(o,name,[[((j,int(Q[i,j])),(int(y[i]),)) for j in range(4)] for i in tr],'paired')
    I.provenance.update(dict(mean=mu.tolist(),std=sd.tolist(),bins=bins.tolist(),temperature=T,seed=seed,train_indices=tr.tolist(),validation_indices=va.tolist(),test_indices=te.tolist()))
    return tr,va,te,Z,Q,y,I,T

def digit_data():
    with np.load(ROOT/'data/digits.npz',allow_pickle=False) as d:return d['x'].astype(float)/16.,d['y'].astype(int)

def digit_education(o,seed,name):
    X,y=digit_data();rng=np.random.default_rng(seed);splits=[[],[],[]]
    for c in range(10):
        ix=rng.permutation(np.flatnonzero(y==c))
        for a,b in zip(splits,(ix[:60],ix[60:80],ix[80:110])):a.extend(b)
    tr,va,te=map(np.asarray,splits);I=o.educate(name,[(X[i].tolist(),[int(y[i])]) for i in tr]);I.provenance.update(dict(seed=seed,train_indices=tr.tolist(),validation_indices=va.tolist(),test_indices=te.tolist()))
    def weights(x,T,mask):
        r=o.core.execute(I,minus=[float(v) if m else None for v,m in zip(x,mask)],temperature=T)
        return np.bincount(I.plus[:,0].astype(int),weights=r['weights'],minlength=10)
    masks={'full':np.ones(64,bool),'checkerboard':np.array([(i//8+i%8)%2==0 for i in range(64)])}
    temperatures={k:max([.02,.05,.1,.2,.5],key=lambda t:sum(np.argmax(weights(X[i],t,m))==y[i] for i in va)) for k,m in masks.items()}
    I.provenance['temperatures']=temperatures
    return X,y,tr,va,te,I,masks,weights

def digits(seed):
    o=BipolarOS();X,y,tr,va,te,I,masks,weights=digit_education(o,seed,'digits');before=digest(o);r={}
    for k,m in masks.items():
        T=I.provenance['temperatures'][k];correct=nn=0;loss=0.;conf=np.zeros((10,10),int)
        for i in te:
            p=weights(X[i],T,m);pred=int(p.argmax());correct+=pred==y[i];conf[y[i],pred]+=1;loss-=math.log2(max(1e-300,float(p[y[i]])));nn+=y[tr[np.argmin(np.sum((X[tr][:,m]-X[i,m])**2,axis=1))]]==y[i]
        r[k]=dict(correct=int(correct),nn_correct=int(nn),bits=loss/len(te),temperature=T,observed_pixels=int(m.sum()),confusion=conf.tolist())
    assert before==digest(o)
    return dict(train=len(tr),validation=len(va),test=len(te),witnesses=len(I.symbols),metrics=r)

def classifier(seed):
    o=BipolarOS(); rng=np.random.default_rng(seed)
    # Four independently presented XOR episodes, paired observations (position, bit)->label.
    xor=[ [((0,a),(a^b,)),((1,b),(a^b,))] for a in range(2) for b in range(2)]
    teach(o,'xor',xor,'paired'); before=digest(o); zero=full=0
    for a in range(2):
        for b in range(2):
            p=probe(o,'xor',[((0,a),None),((1,b),None)],None);zero+=score_support(p.values(-1,'plus'),(a^b,))[0];p.run();full+=score_support(p.values(-1,'plus'),(a^b,))[0]
    assert before==digest(o)
    tr,va,te,Z,Q,y,I,T=iris_education(o,seed,'iris')
    labels=I.plus[:,0].astype(int)
    def soft(i,T):return soft_class(o,I,Z[i],T)
    before=digest(o); out=Counter(); work=cycles=0; confusion=np.zeros((3,4),int)
    for i in te:
        clamps=[((j,int(Q[i,j])),None) for j in range(4)];p=probe(o,'iris',clamps,None)
        flat=set.intersection(*(p.values(j,'plus') for j in range(4)))
        out['flat_unique']+=score_support(flat,(int(y[i]),))[0];p.run();s=p.values(-1,'plus'); hit,covered,empty=score_support(s,(int(y[i]),))
        out['dyad_unique']+=hit;out['dyad_truth_retained']+=covered;out['dyad_empty']+=empty;out['dyad_ambiguous']+=len(s)>1;out['dyad_wrong_unique']+=len(s)==1 and not hit
        confusion[y[i],int(next(iter(s))[0]) if len(s)==1 else 3]+=1
        out['soft_correct']+=soft(i,T)==y[i];out['1nn_correct']+=y[tr[np.argmin(np.sum((Z[tr]-Z[i])**2,axis=1))]]==y[i];work+=p.work;cycles+=p.cycles
    assert before==digest(o)
    return dict(seed=seed,xor=dict(tests=4,B1_unique=zero,dyad_unique=full,**counts(o,'xor')),iris=dict(test=len(te),train=len(tr),validation=len(va),temperature=T,**{k:int(v) for k,v in out.items()},mean_cycles=cycles/len(te),mean_dyad_work=work/len(te),confusion=confusion.tolist(),**counts(o,'iris'),soft_witnesses=len(I.symbols),majority_correct=10),digits=digits(seed))

def seq(a,b,n=12):
    s=[a,b]
    while len(s)<n:s.append((s[-1]+s[-2])%5)
    return [single(x) for x in s]

def sequence(seed):
    rng=np.random.default_rng(seed);result={}
    for kind in ('structured','random'):
        o=BipolarOS(); episodes=[seq(a,b,10) for a in range(5) for b in range(5)] if kind=='structured' else [[single(x) for x in rng.integers(0,5,12)] for _ in range(250)]
        teach(o,kind,episodes);before=digest(o);ng=defaultdict(set)
        for s in episodes:
            for a,b,c in zip(s,s[1:],s[2:]):ng[a,b].add(c)
        out=Counter();work=cycles=0
        for _ in range(100):
            s=seq(*map(int,rng.integers(0,5,2))) if kind=='structured' else [single(x) for x in rng.integers(0,5,12)]
            # two observed prefix tokens, nine withheld tokens, final prediction; no target supplied.
            q=s[:2]+[None]*10;p=chain(o,kind,q,None)
            for r in (0,1,3):
                if r:p.run(r-p.cycles)
                out[f'cycle{r}_unique']+=score_support(p.values(-1,'plus'),s[-1])[0]
            p.run();v=p.values(-1,'plus');hit,keep,empty=score_support(v,s[-1]);out['unique']+=hit;out['truth_retained']+=keep;out['contradiction']+=empty;cycles+=p.cycles;work+=p.work
            # Independent exact flat second-order reachability on pairs, not used by dyad.
            states={(s[0],s[1])}
            for _ in range(10):states={(b,c) for a,b in states for c in ng[a,b]}
            out['flat_unique']+=score_support({b for a,b in states},s[-1])[0]
        assert before==digest(o)
        result[kind]=dict(test=100,**{k:int(v) for k,v in out.items()},mean_cycles=cycles/100,mean_work=work/100,**counts(o,kind))
    return dict(seed=seed,**result,natural_text=natural_text(seed))

def natural_text(seed):
    rng=np.random.default_rng(seed)
    # Deterministic bounded corpus slice; normalize and deduplicate whole sentences
    # before split. Exclude short strings; train and test sentences never overlap.
    with zipfile.ZipFile(ROOT.parent/'resources/ita-eng.zip') as z:
        with z.open('ita.txt') as f:
            pool=sorted({re.sub(r'[^a-z ]+','',line.decode('utf-8').split('\t')[0].lower()).strip() for line in itertools.islice(f,18000,24000)})
    pool=[x for x in pool if len(x)>=8]; ix=rng.permutation(len(pool)); train=[pool[i] for i in ix[:500]];test=[pool[i] for i in ix[500:650]]
    code=lambda text:[(ord(c),) for c in text]
    o=BipolarOS();teach(o,'text',map(code,train));I,J=tables(o,'text');before=digest(o)
    # Independent reference counts, same teacher episodes. Readout from native
    # support uses witness mass; 5% fixed unigram mixture for finite log loss.
    uni=Counter();bi=defaultdict(Counter);tri=defaultdict(Counter)
    for text in train:
        v=list(map(ord,text));uni.update(v)
        for a,b in zip(v,v[1:]):bi[a][b]+=1
        for a,b,c in zip(v,v[1:],v[2:]):tri[a,b][c]+=1
    alphabet=list(range(97,123))+[32];prior=np.array([uni[a]+1 for a in alphabet],float);prior/=prior.sum();loc={a:i for i,a in enumerate(alphabet)}
    tests=[(a,b,c) for text in test for a,b,c in zip(map(ord,text),map(ord,text[1:]),map(ord,text[2:]))];tests=[tests[i] for i in rng.permutation(len(tests))[:300]]
    metrics={k:dict(bits=0.,correct=0,truth_retained=0,empty=0) for k in ('B1','dyad','flat_trigram')};work=0;cycles=0
    def record(k,c,dist):
        m=metrics[k];p=np.array([dist[a] for a in alphabet],float);m['truth_retained']+=bool(p[loc[c]]);m['empty']+=not p.sum();p=.95*p/p.sum()+.05*prior if p.sum() else prior.copy();m['bits']-=math.log2(p[loc[c]]);m['correct']+=alphabet[int(p.argmax())]==c
    for a,b,c in tests:
        p=chain(o,'text',[(a,),(b,),None],None);d=Counter()
        for j in p.D[-1]:d[int(I.plus[j,0])]+=I.mass[j]
        record('B1',c,d);p.run();d=Counter()
        for j in p.Z[0]:d[int(I.plus[p.edges[j][1],0])]+=J.mass[j]
        record('dyad',c,d);record('flat_trigram',c,tri[a,b]);work+=p.work;cycles+=p.cycles
        assert d==tri[a,b]
    assert before==digest(o)
    for m in metrics.values():m['bits']/=len(tests);m['correct']=int(m['correct']);m['truth_retained']=int(m['truth_retained']);m['empty']=int(m['empty'])
    return dict(train_sentences=len(train),test_sentences=len(test),test=len(tests),metrics=metrics,mean_work=work/len(tests),mean_cycles=cycles/len(tests),**counts(o,'text'))

def adjacency(edges):
    adj=defaultdict(set)
    for a,b in edges:adj[a].add(b)
    return adj

def walks(edges):
    adj=adjacency(edges)
    # Every edge and legal adjacent edge pair is a separate observed episode.
    return [[a,b] for a,b in edges]+[[a,b,c] for a,b in edges for c in sorted(adj[b])]

def bfs(edges,start,goal):
    adj=adjacency(edges);q=deque([(start,)]);seen={start};work=0
    while q:
        p=q.popleft();a=p[-1]
        if goal(a):return list(p),work
        for b in sorted(adj[a]):
            work+=1
            if b not in seen:seen.add(b);q.append(p+(b,))
    return None,work

def path_readout(p):
    """After exact chain convergence, select a supported witness and compatible
    successor at each position. No backtracking or external graph traversal.
    On an arc-consistent chain every such supported prefix extends to a path.
    """
    if not p.converged:raise ValueError('Converge first')
    if p.contradiction:return None
    a=min(p.D[0]); ids=[a]
    for z in p.Z:
        successors=[p.edges[j][1] for j in z if p.edges[j][0]==a]
        if not successors:raise AssertionError('No support successor')
        a=min(successors);ids.append(a)
    if len(ids)!=len(p.D):raise AssertionError('Missing B2 coupling')
    return [tuple(map(float,p.I.minus[ids[0]]))]+[tuple(map(float,p.I.plus[j])) for j in ids]

def solve(o,name,start,goal,max_depth=12):
    """External iterative horizon schedule; dyad solves each fixed-length query."""
    if all(b is None or a==b for a,b in zip(start,goal)):return [start],0,0,[]
    work=cycles=0;trace=[]
    for depth in range(1,max_depth+1):
        p=chain(o,name,[start]+[None]*(depth-1)+[goal]);work+=p.work;cycles+=p.cycles
        trace.append(dict(depth=depth,compatible=not p.contradiction,cycles=p.cycles,work=p.work))
        if not p.contradiction:return path_readout(p),work,cycles,trace
    return None,work,cycles,trace

def graph_world(seed):
    rng=np.random.default_rng(seed);n=18
    edges={(single(a),single(b)) for a in range(n) for b in range(n) if a!=b and rng.random()<.13}
    # Two disconnected components, intentional unreachable queries.
    edges={(a,b) for a,b in edges if (a[0]<14)==(b[0]<14)}
    edges|={(single(a),single(a+1)) for a in range(13)}
    return sorted(edges),[single(a) for a in range(n)]

def grid_world():
    # 5x5 world; wall at x=2 except locked door (2,2). Key at (0,4).
    cells={(x,y) for x in range(5) for y in range(5) if x!=2 or y==2};key=(0,4);door=(2,2)
    states=[(x,y,k) for x,y in sorted(cells) for k in (0,1) if not (k==0 and (x,y) in (key,door))]
    edges=[]
    for x,y,k in states:
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            c=(x+dx,y+dy)
            if c not in cells or c==door and not k:continue
            b=(*c,int(k or c==key));edges.append(((x,y,k),b))
    return sorted(edges),states

def navigation(seed,kind):
    rng=np.random.default_rng(seed);edges,states=graph_world(seed) if kind=='graph' else grid_world();o=BipolarOS();teach(o,kind,walks(edges));before=digest(o)
    pairs=[(states[int(rng.integers(len(states)))],states[int(rng.integers(len(states)))]) for _ in range(24)] if kind=='graph' else [((0,int(rng.integers(4)),0),(4,int(rng.integers(5)),None)) for _ in range(16)]
    if kind=='planner':pairs+= [((0,0,0),(4,0,0)),((0,0,0),(4,4,None))] # impossible without retaining key; explicit control
    else:pairs+= [(single(0),single(17)),(single(0),single(13))]
    out=Counter();records=[];E=set(edges)
    for start,goal in pairs:
        pred=lambda s:all(b is None or a==b for a,b in zip(s,goal))
        ref,bwork=bfs(edges,start,pred);path,work,cycles,trace=solve(o,kind,start,goal,17 if kind=='graph' else 24)
        valid=path is None or (path[0]==start and pred(path[-1]) and all((a,b) in E for a,b in zip(path,path[1:])))
        agree=(path is None)==(ref is None); optimal=agree and (path is None or len(path)==len(ref));assert valid and optimal,(kind,start,goal,path,ref)
        out['agreement']+=agree;out['reachable']+=ref is not None;out['optimal_reachable']+=path is not None and optimal;out['dyad_work']+=work;out['bfs_work']+=bwork;out['cycles']+=cycles
        records.append(dict(start=start,goal=goal,path=path,bfs_length=None if ref is None else len(ref)-1,dyad_work=work,bfs_edge_scans=bwork,internal_cycles=cycles,horizons=trace))
    assert before==digest(o)
    result=dict(seed=seed,test=len(pairs),edges=len(edges),states=len(states),**{k:int(v) for k,v in out.items()},**counts(o,kind),examples=records)
    if kind=='planner':
        # Observe positions only: same physical examples, but conceal inventory.
        projected=[(a[:2],b[:2]) for a,b in edges];episodes=[[s[:2] for s in ep] for ep in walks(edges)]
        teach(o,'position_only',episodes);path,w,c,_=solve(o,'position_only',(0,0),(4,4),24)
        k=0;lift=[(0,0,0)];legal=True
        for a in path[1:]:
            v=(*a,int(k or a==(0,4)))
            if (lift[-1],v) not in E:legal=False
            lift.append(v);k=v[-1]
        result['inventory_ablation']=dict(path=path,steps=len(path)-1,physically_legal=legal,full_state_steps=records[-1]['bfs_length'],**counts(o,'position_only'))
    return result

def benchmark(task,seeds=3):
    if task=='clique':
        from .clique_dual import benchmark as cb,summarize
        return dict(task=task,**summarize(cb(seeds,20,True)))
    start=time.perf_counter();fn={'classifier':classifier,'sequence':sequence,'graph':lambda s:navigation(s,'graph'),'planner':lambda s:navigation(s,'planner')}[task]
    rows=[fn(s) for s in range(seeds)];return dict(task=task,seeds=seeds,seconds=round(time.perf_counter()-start,3),runs=rows)

def compact(report):
    def strip(x):return {k:strip(v) for k,v in x.items() if k!='examples'} if isinstance(x,dict) else [strip(v) for v in x] if isinstance(x,list) else x
    return strip(report)

def install_demo(lab,o):
    for n,I in o.instructions.items():
        if n in lab.o.instructions and I.dump()!=lab.o.instructions[n].dump():raise ValueError('Conflicting school demo name '+n)
    for n,I in o.instructions.items():
        if n not in lab.o.instructions:lab.o.install(I)
    lab.architecture='syn2pre';lab.episode=None;lab.activity=None

def demo(lab,task):
    """Install isolated, inspectable demo memories into the live console."""
    if task=='clique':
        from .clique_dual import demo as cd
        return cd(lab)
    name='school.'+task;o=BipolarOS()
    if task=='classifier':
        teach(o,name,[[((0,a),(a^b,)),((1,b),(a^b,))] for a in range(2) for b in range(2)],'paired');clamps=[((0,1),None),((1,0),None)];temporal=False
    elif task=='sequence':
        teach(o,name,[seq(a,b,10) for a in range(5) for b in range(5)]);v=[(1,),(2,)]+[None]*10;clamps=list(zip(v,v[1:]));temporal=True
    elif task=='graph':
        edges=[(single(a),single(b)) for a,b in [(0,1),(0,2),(1,3),(2,4),(3,5),(4,5),(5,6),(6,2)]];teach(o,name,walks(edges));v=[(0,),None,None,None,(6,)];clamps=list(zip(v,v[1:]));temporal=True
    elif task=='planner':
        edges,_=grid_world();teach(o,name,walks(edges));v=[(0,0,0)]+[None]*11+[(4,4,None)];clamps=list(zip(v,v[1:]));temporal=True
    else:raise ValueError('Unknown task')
    install_demo(lab,o)
    return dict(task=task,objects=list(o.instructions),**lab.manual(name,clamps,temporal),next=':cycle 1, :converge, then :school-path for graph/planner')

SCHOOL_HELP="""Student experimentation tree
:school-help                         show this reference
:school-demo TASK                    live probe with acquired native tables
:school-iris                         educate the Iris models, fixed split seed 0
:school-digits                       educate a native image-vector classifier
:school-digit INDEX [full|checkerboard]  inspect a held-out 8x8 digit
:school-classify V                   4 real measurements; soft and Boolean readout
:school-episode NAME temporal V V ...     separate numeric experience
:school-episode NAME paired X->Y X->Y ... separate paired experience
:school-bench TASK [SEEDS]            independent frozen benchmark, no live acquisition
:school-search NAME START GOAL [MAX]   iterative horizon completion (bounded)
:school-path                          read a compatible path after :converge
:school-clique GRAPH [ROUNDS]        bipolar MaxClique demo (C5, multipartite, bipartite, ER24_0.3, ER24_0.7, ER50_0.5, ER80_0.5, planted8, historical150)
:school-clique-educate [MODE]        install old cyclic search curriculum (plain, greedy, color, multi)
:school-clique-solve GRAPH [MODE]    execute installed educated search
TASK: classifier, sequence, graph, planner, clique. Use :inspect, :cycle, :converge.
"""
def action_readout(path,name):
    if name!='school.planner' or path is None:return {}
    moves={(1.,0.):'east',(-1.,0.):'west',(0.,1.):'north',(0.,-1.):'south'}
    return dict(world='key-door',actions=[moves[(b[0]-a[0],b[1]-a[1])]+(' (acquire key)' if a[2]==0 and b[2]==1 else '') for a,b in zip(path,path[1:])])

def dispatch(lab,line):
    cmd,*a=shlex.split(line)
    if cmd==':school-help' and not a:return SCHOOL_HELP+__import__('school.custom',fromlist=['HELP']).HELP
    if cmd in (':school-fit',':school-predict',':school-fit-sequence',':school-next',':school-fit-graph',':school-fit-regression',':school-regress'):
        from .custom import dispatch as custom_dispatch
        return custom_dispatch(lab,line)
    if cmd==':school-clique' and len(a) in (1,2):
        from .clique_dual import demo as cd
        return cd(lab,a[0],int(a[1]) if len(a)==2 else 20)
    if cmd==':school-clique-educate' and len(a)<=1:
        from .clique_education.clique import load_education,MODES
        mode=a[0] if a else 'color'
        if mode not in MODES:raise ValueError('Unknown search curriculum')
        o=BipolarOS();name=load_education(o,mode);install_demo(lab,o);lab.probe=None;lab.probe_name=None
        return dict(object=name,rows=len(o.instructions[name].symbols),next=':school-clique-solve C5 '+mode)
    if cmd==':school-clique-solve' and len(a) in (1,2):
        from .clique_dual import get_case
        from .clique_education.clique import solve as clique_solve,MODES
        mode=a[1] if len(a)==2 else 'color'
        if mode not in MODES:raise ValueError('Unknown search curriculum')
        n,e=get_case(a[0]);return clique_solve(lab.o,n,e,mode,budget=1200000)
    if cmd==':school-episode' and len(a)>=4 and a[1] in ('temporal','paired'):
        name,mode,*args=a
        from dyad import valid_name
        valid_name(name)
        def full(v):return vec(v,False)
        if mode=='temporal':ep=[full(v) for v in args];dims={(len(v),len(v)) for v in ep}
        else:
            ep=[tuple(full(v) for v in p.split('->')) for p in args]
            if any(len(p)!=2 for p in ep):raise ValueError('Paired episode expects X->Y')
            dims={(len(x),len(y)) for x,y in ep}
        if len(dims)!=1:raise ValueError('Inconsistent dimensions')
        I,J=tables(lab.o,name);schema=['school/vector'] if mode=='temporal' else ['school/features','school/label']
        if I is not None and (I.provenance['mode']!=mode or I.provenance['schema']!=schema or I.provenance['quantum']!=0. or next(iter(dims))!=(I.minus.shape[1],I.plus.shape[1])):raise ValueError('Incompatible memory')
        if len(ep)>1000:raise ValueError('Limit 1000 frames per episode')
        teach(lab.o,name,[ep],mode);lab.probe=None;lab.probe_name=None;lab.architecture='syn2pre';lab.episode=None;lab.activity=None
        return dict(name=name,**counts(lab.o,name),note='Independent episode, no cross-boundary adjacency')
    if cmd==':school-iris' and not a:
        o=BipolarOS();iris_education(o,0,'school.iris');install_demo(lab,o);lab.probe=None;lab.probe_name=None
        return dict(objects=list(o.instructions),next=':school-classify 5.1,3.5,1.4,0.2',split='90 train / 30 validation / 30 test; seed 0')
    if cmd==':school-digits' and not a:
        o=BipolarOS();digit_education(o,0,'school.digits');install_demo(lab,o);lab.probe=None;lab.probe_name=None
        return dict(objects=list(o.instructions),next=':school-digit 0 checkerboard',split='600 train / 200 validation / 300 test; seed 0')
    if cmd==':school-digit' and len(a) in (1,2):
        I=lab.o.instructions['school.digits'];idx=int(a[0]);mode=a[1] if len(a)==2 else 'full';indices=I.provenance['test_indices']
        if not 0<=idx<len(indices) or mode not in ('full','checkerboard'):raise ValueError('Index 0–299; full or checkerboard')
        X,y=digit_data();i=indices[idx];mask=[mode=='full' or (j//8+j%8)%2==0 for j in range(64)];obs=[float(v) if m else None for v,m in zip(X[i],mask)]
        r=lab.o.core.execute(I,minus=obs,temperature=I.provenance['temperatures'][mode]);p=np.bincount(I.plus[:,0].astype(int),weights=r['weights'],minlength=10)
        lab.probe=None;lab.probe_name=None
        return dict(predicted=int(p.argmax()),class_weights=p.tolist(),observed=[[None if obs[j] is None else int(round(obs[j]*16)) for j in range(k,k+8)] for k in range(0,64,8)],truth=int(y[i]),test_index=idx,mode=mode,work=r['work'])
    if cmd==':school-classify' and len(a)==1:
        I=lab.o.instructions['school.iris.soft'];m=I.provenance;v=np.array(vec(a[0],False))
        if v.shape!=(4,):raise ValueError('Supply four Iris measurements')
        x=(v-np.array(m['mean']))/np.array(m['std']);q=[int(np.searchsorted(np.array(m['bins'])[:,j],v[j],side='right')) for j in range(4)]
        lab.manual('school.iris',[((j,b),None) for j,b in enumerate(q)],False);lab.probe.run();p=soft_class(lab.o,I,x,m['temperature'],True)
        return dict(classes=['setosa','versicolor','virginica'],soft_posterior=p,soft_class=int(np.argmax(p)),bins=q,**lab.probe.summary(False))
    if cmd==':school-search' and len(a) in (3,4):
        name,start,goal,*d=a;start=tuple(vec(start,False));goal=tuple(vec(goal));depth=int(d[0]) if d else 12;I,J=tables(lab.o,name)
        if I is None or I.provenance['mode']!='temporal' or J is None or I.provenance['quantum']!=0.:raise ValueError('Educate an exact temporal dyad with adjacency first')
        if len(start)!=I.minus.shape[1] or len(goal)!=I.plus.shape[1] or I.minus.shape[1]!=I.plus.shape[1] or not 1<=depth<=63:raise ValueError('Invalid boundaries or horizon (1–63)')
        path,w,c,trace=solve(lab.o,name,start,goal,depth)
        return dict(path=path,status='path found' if path is not None else 'no path within bound in acquired relation',steps=None if path is None else len(path)-1,work=w,cycles=c,horizons=trace,**action_readout(path,name))

    if cmd==':school-demo' and len(a)==1 and a[0] in TASKS:return demo(lab,a[0])
    if cmd==':school-bench' and len(a) in (1,2) and a[0] in TASKS:
        seeds=int(a[1]) if len(a)==2 else 1
        if not 1<=seeds<=10:raise ValueError('Seeds must be 1–10')
        return compact(benchmark(a[0],seeds))
    if cmd==':school-path' and not a:
        if lab.probe is None or not lab.probe_temporal:raise ValueError('Open temporal graph or planner probe')
        path=path_readout(lab.probe);return dict(path=path,work=lab.probe.work,cycles=lab.probe.cycles,**action_readout(path,lab.probe_name))
    raise ValueError('Use :school-help')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('task',choices=(*TASKS,'all'),default='all',nargs='?');p.add_argument('--seeds',type=int,default=3);p.add_argument('--output',type=Path);a=p.parse_args()
    if not 1<=a.seeds<=100:raise ValueError('Seeds must be 1–100')
    r=[benchmark(t,a.seeds) for t in (TASKS if a.task=='all' else [a.task])]
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2))
    print(json.dumps(compact(r),indent=2))
if __name__=='__main__':main()
