"""Human-facing colon grammar. No JSON or eval; the existing OS remains unchanged."""
import shlex, math

HELP = '''Human control (outside the sensory stream)
:new                         empty machine
:status                      machine summary
:objects                     object names and dimensions
:inspect NAME                stored object, including witness rows
:save PATH                   save checkpoint
:restore PATH                restore checkpoint
:load PATH                   run trusted curriculum file
:complete NAME [minus=V] [plus=V] [hard=true|false] [temperature=0.1] [mode=exact|local|direct] [sweeps=1] [tolerance=1e-8]
:execute NAME ...             alias for :complete
:compose A B NAME
:quotient A NAME
:reverse A NAME
:educate NAME X->Y X->Y ...
:assimilate A NAME [eta=0.2] [epochs=100]
:grid NAME X->Y X->Y ... [bits=5] [pairs=false] [seed=0] [eta=0.05] [epochs=1]
:study NAME primitives=A,B train=X->Y;X->Y validation=X->Y;X->Y [depth=4] [budget=512] [patience=2] [penalty=0.00001]
:regulate NAME [minus=V] [plus=V] [weight=0.05] [explore=true]
:feedback minus=V plus=V
:help
V is a comma-separated numeric vector; ? is an unknown coordinate, * is an absent boundary.
Examples:
  :educate identity 0->0 1->1
  :complete identity minus=1
  :educate xor 0,0->0 0,1->1 1,0->1 1,1->0
  :complete xor minus=1,?
  :complete text_stream minus=97 hard=true
  :compose identity identity twice
Use quotes for names or paths with spaces. :complete defaults to hard=true (exact support). For graded numeric completion use hard=false. Output is a human-readable report. The API transport and checkpoint files remain JSON internally.'''

def num(s):
    v=float(s)
    if not math.isfinite(v) or abs(v)>1e12: raise ValueError('Expected finite number, magnitude <= 1e12')
    return v

def boolean(s):
    if s.lower() not in ('true','false'): raise ValueError('Expected true or false')
    return s.lower()=='true'

def vec(s, unknown=True):
    if unknown and s=='*': return None
    if s.startswith('[') and s.endswith(']'): s=s[1:-1]
    parts=s.split(',')
    if not 1<=len(parts)<=512: raise ValueError('Vector dimension must be 1–512')
    return [None if unknown and x=='?' else num(x) for x in parts]

def examples(items):
    result=[]
    for item in items:
        if item.count('->')!=1: raise ValueError('Example syntax: 0,1->1')
        a,b=item.split('->'); result.append([vec(a,False),vec(b,False)])
    if not result: raise ValueError('Supply at least one paired example')
    if any(len(x)!=len(result[0][0]) or len(y)!=len(result[0][1]) for x,y in result):raise ValueError('Example dimensions must agree')
    return result

def parse(line):
    cmd,*tokens=shlex.split(line)
    if cmd==':execute':cmd=':complete'
    pos=[];opt={}
    for s in tokens:
        if '=' in s and cmd not in (':save',':restore',':load',':inspect'):
            k,v=s.split('=',1)
            if k in opt:raise ValueError('Repeated option '+k)
            opt[k]=v
        else:pos.append(s)
    def fixed(n):
        if len(pos)!=n: raise ValueError(f'{cmd} expects {n} positional argument(s); see :help')
    def options(spec):
        bad=opt.keys()-spec.keys()
        if bad:raise ValueError('Unknown option(s): '+', '.join(sorted(bad)))
        return {k:spec[k](v) for k,v in opt.items()}
    if cmd in (':new',':status',':objects',':help'):
        fixed(0);options({});return cmd,{}
    if cmd in (':save',':restore',':load',':inspect'):
        fixed(1);options({});return cmd,{'path' if cmd!=':inspect' else 'name':pos[0]}
    if cmd==':complete':
        fixed(1);kw=options(dict(minus=vec,plus=vec,hard=boolean,temperature=num,mode=str,sweeps=int,tolerance=num));kw.setdefault('hard',True)
        if kw.get('mode','exact') not in ('exact','local','direct'):raise ValueError('Invalid completion mode')
        if kw.get('sweeps',1)<0:raise ValueError('sweeps must be nonnegative')
        return cmd,dict(name=pos[0],**kw)
    if cmd==':compose':fixed(3);options({});return cmd,dict(a=pos[0],b=pos[1],name=pos[2])
    if cmd in (':quotient',':reverse',':assimilate'):
        fixed(2);kw=options(dict(eta=num,epochs=int) if cmd==':assimilate' else {});return cmd,dict(a=pos[0],name=pos[1],**kw)
    if cmd in (':educate',':grid'):
        if len(pos)<2:raise ValueError('Supply NAME and paired examples; see :help')
        ex=examples(pos[1:]);kw=options(dict(bits=int,pairs=boolean,seed=int,eta=num,epochs=int) if cmd==':grid' else {})
        if cmd==':grid':
            kw['n_minus']=len(ex[0][0]);ex=[x+y for x,y in ex]
        return cmd,dict(name=pos[0],examples=ex,**kw)
    if cmd==':study':
        fixed(1);kw=options(dict(primitives=lambda v:v.split(','),train=lambda v:examples(v.split(';')),validation=lambda v:examples(v.split(';')),depth=int,budget=int,patience=int,penalty=num))
        if not {'primitives','train','validation'}<=kw.keys():raise ValueError('study needs primitives, train and validation')
        return cmd,dict(name=pos[0],**kw)
    if cmd==':regulate':
        fixed(1);kw=options(dict(minus=vec,plus=vec,weight=num,explore=boolean));kw.setdefault('minus',None);kw.setdefault('plus',None);return cmd,dict(name=pos[0],**kw)
    if cmd==':feedback':
        fixed(0);kw=options(dict(minus=lambda v:vec(v,False),plus=lambda v:vec(v,False)))
        if set(kw)!= {'minus','plus'}:raise ValueError('feedback needs both full boundaries')
        return cmd,kw
    raise ValueError('Unknown control command; use :help')

def report(v,indent=0):
    """Plain report, not a JSON command or JSON serialization."""
    pad=' '*indent
    if isinstance(v,dict):
        return '\n'.join(pad+str(k)+': '+(('\n'+report(x,indent+2)) if isinstance(x,(dict,list)) and (isinstance(x,dict) or any(isinstance(i,(dict,list)) for i in x)) else report(x)) for k,x in v.items()) or pad+'(empty)'
    if isinstance(v,list):
        if any(isinstance(x,(list,dict)) for x in v):return '\n'.join(pad+f'{i+1}. '+report(x,indent+3).lstrip() for i,x in enumerate(v))
        return '['+', '.join(report(x) for x in v)+']'
    if v is None:return '∅'
    if isinstance(v,bool):return str(v).lower()
    return str(v)
