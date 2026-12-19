"""Student lab: host frontier, native SynPre policy and finite resolvents.
Run from release root. Never modifies the dashboard state.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product, combinations
from collections import Counter
import argparse, json, random
from lab import Lab

ROOT=Path(__file__).resolve().parent

def load(m, path):
    return m.control(':load '+str(ROOT/path))

def priority(o, pressure, promising, aged):
    r=o.execute('search.priority',[int(pressure),int(promising),int(aged)],hard=True)
    assert r['status']=='compatible' and r['plus']==r['map_plus']
    return int(r['map_plus'][0])

class Frontier:
    def __init__(self, o, policy, threshold=5, age=12):
        self.o=o; self.policy=policy; self.threshold=threshold; self.age=age
        self.items=[]; self.tick=0; self.peak=0; self.serial=0; self.pressure_steps=0; self.evaluations=0
    def add(self, item, promising):
        self.items.append((self.tick,self.serial,item,bool(promising))); self.serial+=1
        self.peak=max(self.peak,len(self.items))
    def pop(self):
        pressure=len(self.items)>=self.threshold; self.pressure_steps+=pressure
        if self.policy=='fifo': idx=0
        else:
            memo={}; ranks=[]
            for born,serial,item,promising in self.items:
                x=(pressure,promising,self.tick-born>=self.age)
                if x not in memo: memo[x]=priority(self.o,*x); self.evaluations+=1
                ranks.append(memo[x])
            # FIFO ties; choose over the best-ranked, oldest candidate(s).
            best=min(ranks); shortlist=[i for i,k in enumerate(ranks) if k==best]
            # core.choose tie policy may vary; encode age/order explicitly.
            idx=self.o.core.choose(shortlist,[float(self.items[i][1]) for i in shortlist])
        self.tick+=1; return self.items.pop(idx)[2]
    def metrics(self):return dict(expanded=self.tick,peak_frontier=self.peak,generated=self.serial,pressure_steps=self.pressure_steps,policy_queries=self.evaluations)

def clause(xs):return frozenset(xs)
def taut(c):return any(-x in c for x in c)
def vector(c):return [int(x in c) for x in (1,-1,2,-2,3,-3)]
def decode(v):return clause(x for x,b in zip((1,-1,2,-2,3,-3),v) if b==1)
def truth(c,a):return any(a[abs(x)-1]==(x>0) for x in c)
def models(prem,goal):return [a for a in product((False,True),repeat=3) if all(truth(c,a) for c in prem) and not truth(goal,a)]

def prove(o,prem,goal,policy='regulated',budget=100,threshold=5,age=12):
    if taut(goal) or any(taut(c) for c in prem):raise ValueError('Lab expects nontautological clauses')
    initial=list(dict.fromkeys([*prem,*[clause([-x]) for x in sorted(goal)]]))
    known=[]; index={}; proof=[]; f=Frontier(o,policy,threshold,age)
    def add(c,parents=None,pivot=None):
        if c in index or taut(c):return
        j=len(known);index[c]=j
        for i,L in enumerate(known):
            for x in sorted(L):
                if -x in c:
                    # Estimate output size from premise sizes; no native resolution until selected.
                    f.add((i,j,x),len(L)+len(c)<=4)
        known.append(c);proof.append(dict(clause=sorted(c),parents=parents,pivot=pivot))
    for c in initial:add(c)
    while clause([]) not in index and f.items and f.tick<budget:
        i,j,x=f.pop();L,R=known[i],known[j];P=clause([x,-x])
        r=o.execute('fol.resolve3',vector(L)+vector(R)+vector(P),hard=True)
        assert r['status']=='compatible' and r['plus']==r['map_plus'],r
        add(decode(r['map_plus']),[i,j],x)
    status='Theorem' if clause([]) in index else 'Unknown'
    result=dict(status=status,proof=proof,**f.metrics())
    assert replay(prem,goal,result)
    return result

def replay(prem,goal,result):
    """Independent exact resolution replay, with no call to SynPre or scheduler."""
    initial=set(prem)|{clause([-x]) for x in goal}; seen=[]
    for row in result['proof']:
        c=clause(row['clause']); p=row['parents']; x=row['pivot']
        if p is None:
            if c not in initial:return False
        else:
            i,j=p
            if not (0<=i<j<len(seen)):return False
            L,R=seen[i],seen[j]
            if x not in L or -x not in R or c!=(L-{x})|(R-{-x}):return False
        seen.append(c)
    return result['status']!='Theorem' or clause([]) in seen

def fixtures(seed,n):
    rng=random.Random(seed); allc=[clause(x for x in s if x) for s in product((0,1,-1), (0,2,-2),(0,3,-3)) if any(s)]
    for i in range(n):
        p=rng.sample(allc,rng.randint(2,8));g=rng.choice(allc)
        yield p,g

def maze(o,seed,policy,budget=150,threshold=5,age=12):
    """Transfer of the same policy to grid reachability, not shortest path."""
    rng=random.Random(seed);N=10; start=(0,0);goal=(9,9)
    walls={(i,j) for i in range(N) for j in range(N) if rng.random()<.25}-{start,goal}
    dist=lambda x:abs(x[0]-goal[0])+abs(x[1]-goal[1]); f=Frontier(o,policy,threshold,age);f.add(start,False); parents={start:None};found=False
    while f.items and f.tick<budget:
        p=f.pop()
        if p==goal:found=True;break
        for d in ((1,0),(0,1),(-1,0),(0,-1)):
            q=(p[0]+d[0],p[1]+d[1])
            if all(0<=v<N for v in q) and q not in walls and q not in parents:parents[q]=p;f.add(q,dist(q)<dist(p))
    path=[]
    if found:
        p=goal
        while p is not None:path.append(p);p=parents[p]
        path.reverse();assert path[0]==start and path[-1]==goal and all(x not in walls for x in path) and all(abs(x[0]-y[0])+abs(x[1]-y[1])==1 for x,y in zip(path,path[1:]))
    return dict(found=found,path_length=len(path)-1 if found else None,**f.metrics())

def summary(rows,success):
    return dict(cases=len(rows),solved=sum(success(r) for r in rows),expanded=sum(r['expanded'] for r in rows),generated=sum(r['generated'] for r in rows),peak_frontier=max(r['peak_frontier'] for r in rows),policy_queries=sum(r['policy_queries'] for r in rows))

def main():
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=20261127);p.add_argument('--cases',type=int,default=60);p.add_argument('--budget',type=int,default=40);p.add_argument('--maze-budget',type=int,default=75);p.add_argument('--threshold',type=int,default=5);p.add_argument('--age',type=int,default=12);p.add_argument('--checkpoint',type=Path);p.add_argument('--problem',type=Path,help='custom signed-clause JSON problem');p.add_argument('--out',type=Path,default=Path('student/search_results.json'));a=p.parse_args()
    if min(a.cases,a.budget,a.maze_budget,a.threshold,a.age)<1:p.error('positive cases, budget, threshold, age required')
    with TemporaryDirectory() as td:
        m=Lab(Path(td)/'fresh.json')
        if a.checkpoint:m.restore(a.checkpoint)
        else:load(m,'curricula/fol/00_all.json');load(m,'curricula/search/01_frontier.json')
        o=m.o
        if a.problem:
            raw=json.loads(a.problem.read_text())
            def checked(xs):
                if not isinstance(xs,list) or any(type(x) is not int or x not in (-3,-2,-1,1,2,3) for x in xs):raise ValueError('clause must contain signed atoms 1..3')
                c=clause(xs)
                if taut(c):raise ValueError('tautological clauses excluded in this lab')
                return c
            prem=[checked(x) for x in raw['premises']];goal=checked(raw['goal']);counter=models(prem,goal)
            result=dict(premises=[sorted(c) for c in prem],goal=sorted(goal),truth_table_countermodels=counter,results={k:prove(o,prem,goal,k,a.budget,a.threshold,a.age) for k in ('fifo','regulated')})
            assert all(r['status']!='Theorem' or not counter for r in result['results'].values())
            a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return
        data=list(fixtures(a.seed,a.cases));results={};cases=[]
        for prem,goal in data:cases.append(dict(premises=[sorted(c) for c in prem],goal=sorted(goal),entailed=not models(prem,goal)))
        for policy in ('fifo','regulated'):
            rows=[prove(o,p,g,policy,a.budget,a.threshold,a.age) for p,g in data]
            assert all(r['status']!='Theorem' or c['entailed'] for r,c in zip(rows,cases))
            mazes=[maze(o,a.seed+i,policy,a.maze_budget,a.threshold,a.age) for i in range(a.cases)]
            results[policy]=dict(proofs=summary(rows,lambda r:r['status']=='Theorem'),mazes=summary(mazes,lambda r:r['found']),proof_cases=rows,maze_cases=mazes)
        report=dict(seed=a.seed,budget=a.budget,maze_budget=a.maze_budget,threshold=a.threshold,age=a.age,entailed=sum(c['entailed'] for c in cases),cases=cases,results=results)
        a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2));print(json.dumps({k:{'proofs':v['proofs'],'mazes':v['mazes']} for k,v in results.items()},indent=2))
if __name__=='__main__':main()
