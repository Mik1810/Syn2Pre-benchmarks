"""Bipolar construction pilot: native observations and regulated choice, external finite-set scheduler."""
import argparse,itertools,json,random,time
from pathlib import Path
from synpre import BipolarOS
from .clique_education.clique import load_education,solve,read_dimacs,verify,graph as bit_graph
ROOT=Path(__file__).parent
MODES=('independent','color_to_clique','clique_to_color','reciprocal')
def graph(n,edges):
    a=[set() for _ in range(n)]
    for u,v in edges:
        assert 0<=u<n and 0<=v<n and u!=v
        a[u].add(v);a[v].add(u)
    return a

def acquire(o,name,a):
    n=len(a);V=set(range(n));out=[]
    for side,rel in [('positive',a),('negative',[V-{i}-a[i] for i in range(n)])]:
        I=o.educate(name+'.'+side,[([u],[v,int(v in rel[u])]) for u in range(n) for v in range(n) if u!=v]);I.provenance.update(pole=side,meaning='complete pair observations: target, compatibility bit')
        rows=[]
        for u in range(n):
            q=o.core.execute(I,minus=[u],hard=True);ids=set(q['support']);rows.append({int(v) for s,(v,b) in zip(I.symbols,I.plus) if s in ids and b==1})
        assert rows==rel;out.append(rows)
    return out

def validate(a,C,P):
    V=set(range(len(a)));assert set(C)<=V and len(C)==len(set(C)) and all(v in a[u] for u,v in itertools.combinations(C,2))
    assert set().union(*map(set,P))==V and sum(map(len,P))==len(V) and all(not (set(g)&a[u]) for g in P for u in g)

def construct(o,rel,allowed,seedset,rank,groups=None):
    g=list(seedset);avail=set(allowed)-set(g);work=0
    for v in g:avail &= rel[v]
    while avail:
        cand=sorted(avail);work+=len(cand)
        score=[len(rel[v]&avail)+(0 if groups is None else 1/(1+len(groups[v]&avail)))+rank[v] for v in cand]
        v=o.core.choose(cand,[-s for s in score]);g.append(v);avail &= rel[v]
    return g,work

def local_proof(o,a,b,initial,recolor=False,budget=10000):
    # Explicit externally supplied split rule. Restrict a valid negative-pole
    # partition to each positive-pole residual; optionally rebuild it locally.
    # The proof tree is checked independently by the recovered certificate verifier.
    n=len(a);V=set(range(n));best=list(initial['clique']);stack=[([],V)];proof=[];work=0;nodes=0;start=o.core.ticks;t=time.perf_counter();rank=[0.0]*n
    mask=lambda g:sum(1<<v for v in g)
    while stack and nodes<budget:
        c,p=stack.pop();nodes+=1
        if len(c)>len(best):best=c
        if len(c)+len(p)<=len(best):proof.append(('card',mask(p)));continue
        groups=[set(g)&p for g in initial['coloring']];groups=[g for g in groups if g]
        if recolor and len(c)+len(groups)>len(best):
            remain=set(p);fresh=[]
            while remain:
                g,w=construct(o,b,remain,[],rank);work+=w;fresh.append(set(g));remain-=set(g)
            if len(fresh)<len(groups):groups=fresh
        if len(c)+len(groups)<=len(best):proof.append(('color',[mask(g) for g in groups]));continue
        cand=sorted(p);work+=len(cand);v=o.core.choose(cand,[-len(a[v]&p) for v in cand]);rest=p-{v}
        proof.append(('split',1<<v));stack.append((c,rest));stack.append((c+[v],rest&a[v]))
    rel,_=bit_graph(n,[(u,v) for u in V for v in a[u] if u<v],order='input')
    complete=not stack;assert verify(rel,mask(V),mask(best),proof,complete)
    return dict(mode='local_recolor' if recolor else 'restricted_partition',status='optimal' if complete else 'budget',size=len(best),clique=best,nodes=nodes,candidates=work,native_ticks=o.core.ticks-start,seconds=time.perf_counter()-t,certificate='optimality' if complete else 'feasibility',verified=True,proof=proof)

def trial(o,a,b,mode,seed,rounds):
    n=len(a);V=set(range(n));C=[];P=[[v] for v in range(n)];trace=[];work=0;start=o.core.ticks;t=time.perf_counter()
    def grow(rel,allowed,seedset,rank,groups=None):
        nonlocal work
        g,w=construct(o,rel,allowed,seedset,rank,groups);work+=w;return g
    for k in range(rounds):
        rng=random.Random(seed*100003+k*7+1);rank=[rng.random() for _ in range(n)]
        groups={v:set(g) for g in P for v in g} if mode in ('color_to_clique','reciprocal') else None
        c=grow(a,V,[rng.randrange(n)] if k else [],rank,groups)
        if len(c)>len(C):C=c
        rng=random.Random(seed*100003+k*7+2);rank=[rng.random() for _ in range(n)]
        seeds=list(C) if mode in ('clique_to_color','reciprocal') else []
        remain=V-set(seeds);p=[]
        for v in seeds:
            g=grow(b,remain|{v},[v],rank);p.append(g);remain-=set(g)
        while remain:
            g=grow(b,remain,[],rank);p.append(g);remain-=set(g)
        if len(p)<len(P):P=p
        validate(a,C,P);trace.append([len(C),len(P),work,o.core.ticks-start])
    return dict(mode=mode,L=len(C),U=len(P),gap=len(P)-len(C),certified=len(P)==len(C),clique=C,coloring=P,trace=trace,candidates=work,native_ticks=o.core.ticks-start,seconds=time.perf_counter()-t)

def instances(seed):
    rng=random.Random(seed)
    yield 'C5',5,[(i,(i+1)%5) for i in range(5)],2
    yield 'multipartite',24,[(i,j) for i in range(24) for j in range(i+1,24) if i%4!=j%4],4
    yield 'bipartite',24,[(i,j) for i in range(12) for j in range(12,24) if rng.random()<.6],2
    for n,p in [(24,.3),(24,.7),(50,.5),(80,.5)]:
        yield f'ER{n}_{p}',n,[(i,j) for i in range(n) for j in range(i+1,n) if rng.random()<p],None
    n=50;yield 'planted8',n,[(i,j) for i in range(n) for j in range(i+1,n) if (i<8 and j<8) or rng.random()<.35],None

def benchmark(seeds=3,rounds=20,historical=False,custom=None):
    if not 1<=seeds<=100 or not 1<=rounds<=1000:raise ValueError("Seeds 1–100; rounds 1–1000")
    rows=[]
    for s in range(seeds):
        cases=list(instances(s)) if custom is None else [custom]
        if historical and s==0 and custom is None:
            n,e=read_dimacs(ROOT/'clique_education/examples/historical150.clq');cases.append(('historical150',n,e,None))
        for name,n,e,known in cases:
            o=BipolarOS();a,b=acquire(o,'school.clique',graph(n,e));before=o.core.ticks
            results=[trial(o,a,b,m,s,rounds) for m in MODES]
            exact=BipolarOS();load_education(exact,'color');ref=solve(exact,n,e,'color',budget=1200000)
            if ref['status']=='optimal':
                if known is not None:assert known==ref['size']
                known=ref['size']
            if known is not None:assert all(r['L']<=known<=r['U'] for r in results)
            local=[local_proof(o,a,b,results[-1],recolor=r) for r in (False,True)]
            if known is not None:assert all(x['size']<=known and (x['status']!='optimal' or x['size']==known) for x in local)
            rows.append(dict(graph=name,seed=s,n=n,edges=len(e),optimum=known,education_ticks=before,educated=ref,regimes=results,local=local))
            print(name,s,known,[(x['mode'],x['L'],x['U']) for x in results],flush=True)
    return dict(seeds=seeds,rounds=rounds,rows=rows)

def get_case(kind):
    cases={name:(n,e) for name,n,e,_ in instances(0)}
    cases['historical150']=read_dimacs(ROOT/'clique_education/examples/historical150.clq')
    if kind not in cases:raise ValueError('Choose '+', '.join(cases))
    return cases[kind]

def summarize(report):
    from statistics import mean
    rows=report['rows']; n=len(rows)
    return dict(instances=n,seeds=report['seeds'],rounds=report['rounds'],regimes=[dict(mode=m,L=mean(x['regimes'][i]['L'] for x in rows),U=mean(x['regimes'][i]['U'] for x in rows),gap=mean(x['regimes'][i]['gap'] for x in rows),certified=sum(x['regimes'][i]['certified'] for x in rows),candidates=sum(x['regimes'][i]['candidates'] for x in rows),native_ticks=sum(x['regimes'][i]['native_ticks'] for x in rows)) for i,m in enumerate(MODES)],local=[dict(mode=rows[0]['local'][i]['mode'],certified=sum(x['local'][i]['status']=='optimal' for x in rows),nodes=sum(x['local'][i]['nodes'] for x in rows),candidates=sum(x['local'][i]['candidates'] for x in rows),seconds=sum(x['local'][i]['seconds'] for x in rows)) for i in range(2)],educated=dict(certified=sum(x['educated']['status']=='optimal' for x in rows),nodes=sum(x['educated']['nodes'] for x in rows),seconds=sum(x['educated']['seconds'] for x in rows)))

def demo(lab,kind='C5',rounds=20):
    from .bench import install_demo
    n,e=get_case(kind)
    if not 1<=rounds<=100:raise ValueError('Rounds must be 1–100')
    o=BipolarOS();a,b=acquire(o,'school.clique.'+kind,graph(n,e));r=[trial(o,a,b,m,0,rounds) for m in MODES];install_demo(lab,o);lab.probe=None;lab.probe_name=None
    local=[local_proof(o,a,b,r[-1],recolor=x) for x in (False,True)]
    exact=BipolarOS();load_education(exact,'color');ref=solve(exact,n,e,'color',budget=1200000)
    for x in local:
        if len(x['proof'])>100: x['proof']=x['proof'][:100];x['proof_truncated']=True
    return dict(graph=kind,n=n,edges=e,regimes=r,local=local,educated=ref,objects=list(o.instructions),note='Native observations and regulated choice; externally scheduled construction.')

def main():
    p=argparse.ArgumentParser();p.add_argument('--seeds',type=int,default=3);p.add_argument('--rounds',type=int,default=20);p.add_argument('--historical',action='store_true');p.add_argument('--graph',type=Path,help='Optional custom DIMACS graph, 2–200 vertices');p.add_argument('--output',type=Path,default=ROOT/'results/clique_dual.json');a=p.parse_args();custom=None
    if a.graph:
        n,e=read_dimacs(a.graph)
        if not 2<=n<=200:raise ValueError('Custom graph requires 2–200 vertices')
        bit_graph(n,e,'input') # validate before expensive acquisition
        custom=(a.graph.stem,n,e,None)
    r=benchmark(a.seeds,a.rounds,a.historical,custom);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2));print(json.dumps(summarize(r),indent=2))
if __name__=='__main__':main()
