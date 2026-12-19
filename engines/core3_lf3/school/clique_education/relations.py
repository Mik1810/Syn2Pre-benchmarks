"""Generic finite-data invocation interface. No graph/search-specific opcode.
Control is native bipolar completion of (address,evidence) to (op,a,b,c,next).
An optional validated frozen cache avoids repeated identical native completions.
"""
import shlex, json
from pathlib import Path
OPS='copy empty_list push pop pack first second size add union intersect difference pick lookup le nonempty halt nop'.split()

def compile_rows(machine,name,paths):
    rows=[shlex.split(line,comments=True) for p in paths for line in Path(p).read_text().splitlines()]; rows=[r for r in rows if r]
    assert all(len(r)==7 for r in rows)
    labels=list(dict.fromkeys(r[0] for r in rows));regs=list(dict.fromkeys(x for r in rows for x in r[3:6] if x!='-')); table={}
    for label,guard,op,a,b,c,nxt in rows:
        val=[OPS.index(op),*[regs.index(x) if x!='-' else -1 for x in (a,b,c)],labels.index(nxt)]
        for bit in (0,1) if guard=='*' else (int(guard),):
            k=(labels.index(label),bit);assert k not in table;table[k]=val
    I=machine.educate(name,[(list(k),v) for k,v in table.items()]);I.provenance.update(labels=labels,registers=regs,opcodes=OPS,modules=[Path(p).name for p in paths]);return I

class Invocation:
    def __init__(self,machine,control,registers,cache=True):
        self.m=machine;self.control=control;self.r=dict(registers);self.pc=0;self.bit=0;self.steps=0;self.done=False;self.counts={};self.visits={};self.cache={} if cache else None
        self.I=machine.instructions[control];self.labels=self.I.provenance['labels'];self.regs=self.I.provenance['registers'];self.ops=self.I.provenance['opcodes']
    def decode(self,key):
        if self.cache is not None and key in self.cache:return self.cache[key]
        q=self.m.execute(self.control,minus=list(key),hard=True)
        if q['status']!='compatible' or len(q['support'])!=1:raise RuntimeError(f'non-deterministic control: {key}')
        v=q['plus']; assert all(abs(x-round(x))<1e-8 for x in v)
        op,a,b,c,nxt=map(round,v);out=(self.ops[op],*[None if x==-1 else self.regs[x] for x in (a,b,c)],nxt)
        if self.cache is not None:self.cache[key]=out
        return out
    def run(self,budget=2_000_000):
        r=self.r; decode=self.decode;pc=self.pc;bit=self.bit;counts=self.counts;visits=self.visits
        while self.steps<budget and not self.done:
            op,a,b,c,nxt=decode((pc,bit));self.steps+=1;counts[op]=counts.get(op,0)+1;visits[pc]=visits.get(pc,0)+1;bit=0
            if op=='copy':r[c]=r[a]
            elif op=='empty_list':r[c]=[]
            elif op=='push':r[a].append(r[b])
            elif op=='pop':
                bit=int(bool(r[a]));r[c]=r[a].pop() if bit else None
            elif op=='pack':r[c]=(r[a],r[b])
            elif op=='first':r[c]=r[a][0]
            elif op=='second':r[c]=r[a][1]
            elif op=='size':r[c]=r[a].bit_count() if isinstance(r[a],int) else len(r[a])
            elif op=='add':r[c]=r[a]+r[b]
            elif op=='union':r[c]=r[a]|r[b]
            elif op=='intersect':r[c]=r[a]&r[b]
            elif op=='difference':r[c]=r[a]&~r[b]
            elif op=='pick':r[c]=r[a]&-r[a];bit=int(bool(r[c]))
            elif op=='lookup':r[c]=r[a][r[b]]
            elif op=='le':bit=int(r[a]<=r[b])
            elif op=='nonempty':bit=int(bool(r[a]))
            elif op=='halt':self.done=True
            elif op=='nop':pass
            else:raise ValueError(op)
            pc=nxt
        self.pc=pc;self.bit=bit
        return {'status':'halt' if self.done else 'budget','steps':self.steps,'counts':counts,'visits':{self.labels[k]:v for k,v in visits.items()},'native_distinct_transitions':len(self.cache) if self.cache is not None else None}
