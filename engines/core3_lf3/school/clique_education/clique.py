"""Graph I/O, problem education linker, and independent certificate verifier.
The host does not implement search or coloring. Both are in .cyc files.
"""
import argparse, json, time, hashlib, sys
from pathlib import Path
from synpre import BipolarOS
from .relations import compile_rows, Invocation
from .state_io import load_state,save_state
ROOT=Path(__file__).resolve().parent
MODES={'plain':('seed_empty','bound_cardinality'),'greedy':('seed_greedy','bound_cardinality'),'color':('seed_greedy','bound_coloring'),'multi':('seed_multistart','bound_coloring')}

def load_education(o,mode):
    seed,bound=MODES[mode]; name='clique.'+mode
    if name not in o.instructions:compile_rows(o,name,[ROOT/'curricula'/f'{x}.cyc' for x in ('search',seed,bound,'domain')])
    return name

def graph(n,edges,order='degree'):
    adj=[set() for _ in range(n)]
    for u,v in edges:
        if not (0<=u<n and 0<=v<n) or u==v or v in adj[u]:raise ValueError('invalid edge')
        adj[u].add(v);adj[v].add(u)
    vertices=sorted(range(n),key=lambda v:(-len(adj[v]),v)) if order=='degree' else list(range(n))
    idx={v:i for i,v in enumerate(vertices)}
    relation={1<<i:sum(1<<idx[w] for w in adj[v]) for i,v in enumerate(vertices)}
    return relation,vertices

def bititems(x):
    while x:
        v=x&-x;yield v;x^=v

def verify(relation,universe,best,proof,complete):
    # Independent verifier, no learned policy calls. Checks feasibility and each cut.
    if best&~universe or any((best^v)&~relation[v] for v in bititems(best)):return False
    if not complete:return True  # feasible incumbent only
    stack=[(0,universe)];k=best.bit_count()
    for kind,w in proof:
        if not stack:return False
        c,p=stack.pop()
        if kind=='split':
            if w<=0 or w&(w-1) or not p&w:return False
            rest=p^w;stack.append((c,rest));stack.append((c|w,rest&relation[w]))
        elif kind=='card':
            if w!=p or c.bit_count()+p.bit_count()>k:return False
        elif kind=='color':
            seen=0
            for group in w:
                if not group or group&seen or group&~p or any(group&relation[v] for v in bititems(group)):return False
                seen|=group
            if seen!=p or c.bit_count()+len(w)>k:return False
        else:return False
    return not stack

def solve(o,n,edges,mode='color',budget=2_000_000,cache=True,order='degree',keep_proof=False):
    t=time.perf_counter();relation,vertices=graph(n,edges,order);universe=(1<<n)-1;name='clique.'+mode
    if name not in o.instructions:return {'status':'uneducated','size':None}
    prep=time.perf_counter()-t;before=o.core.ticks;t=time.perf_counter();m=Invocation(o,name,dict(empty=0,universe=universe,relation=relation,split_kind='split',card_kind='card',color_kind='color'),cache=cache);r=m.run(budget);elapsed=time.perf_counter()-t;t=time.perf_counter();best=m.r.get('best',0);proof=m.r.get('proof',[]);done=m.done;ok=verify(relation,universe,best,proof,done);ver=time.perf_counter()-t
    if not ok:raise AssertionError('invalid certificate')
    out=dict(status='optimal' if done else 'budget',size=best.bit_count(),clique=[vertices[v.bit_length()-1] for v in bititems(best)],nodes=len(proof),steps=r['steps'],native_ticks=o.core.ticks-before,seconds=elapsed,prepare_seconds=prep,verify_seconds=ver,verified=ok,certificate='optimality' if done else 'feasibility',counts=r['counts'],control_rows=len(o.instructions[name].symbols),order=order,cache=cache)
    if keep_proof:out.update(proof=proof,vertex_order=vertices)
    return out

def read_dimacs(path):
    n=None;m=None;e=[]
    for line in Path(path).read_text().splitlines():
        f=line.split()
        if not f or f[0]=='c':continue
        if f[0]=='p' and len(f)==4 and f[1] in ('edge','edges','col'):n,m=map(int,f[2:])
        elif f[0]=='e' and len(f)==3:e.append(tuple(int(x)-1 for x in f[1:]))
        else:raise ValueError('invalid DIMACS row')
    if n is None or n<0 or len(e)!=m:raise ValueError('bad header/count')
    return n,e

def main():
    p=argparse.ArgumentParser();p.add_argument('graph');p.add_argument('--adult-state');p.add_argument('--save');p.add_argument('--mode',choices=MODES,default='color');p.add_argument('--budget',type=int,default=2_000_000);p.add_argument('--native',action='store_true');p.add_argument('--order',choices=['input','degree'],default='degree');p.add_argument('--certificate');a=p.parse_args();o,envelope=load_state(a.adult_state);n,e=read_dimacs(a.graph);load_education(o,a.mode);r=solve(o,n,e,a.mode,a.budget,not a.native,order=a.order,keep_proof=bool(a.certificate));print(json.dumps({k:v for k,v in r.items() if k not in ('proof','vertex_order')},indent=2));
    if a.certificate:Path(a.certificate).write_text(json.dumps(r))
    if a.save:save_state(o,a.save,envelope)
if __name__=='__main__':main()
