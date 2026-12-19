"""A typed, task-independent front end for native finite instruction-relations.
No classifier, regressor, or predictor is implemented here. Complete records
supply witnesses; partial records clamp the same native relation in either direction.
The temporal adapter only constructs successive fixed-order observation windows.
"""
import copy, csv, json, math, re, shlex
from pathlib import Path
import numpy as np
from synpre.core import Instruction
from synpre.plasticity import phi
from control_language import boolean, num

ROOT=Path(__file__).resolve().parent
ADAPTER='typed-observation-v1'
COMMANDS={':relation',':sequence',':use',':learn',':freeze',':context',':inference',':read',':test',':observation'}
HELP='''\nUniform observations (School 04):
:educate classifier|regression|sequence|xor|transition|PATH    run a trusted .syn education; one argument only
:relation NAME LEFT RIGHT [hard=true|false] [temperature=0.1] [readout=mean|map]
    LEFT/RIGHT are r (real) or s (symbol) types, e.g. r,r,r,r s or r*4 s.
    LEFT may be r* or s*: first complete labelled row establishes its dimension.
:sequence NAME ORDER [r|s] [hard=true|false] [temperature=0.1] [readout=mean|map]
    learn a window of ORDER observed tokens -> next token; default s, hard=true.
:use NAME               activate a typed relation already declared or restored
:observation            active relation, schema, policy, context and vocabulary
:learn                  enable acquisition (default); complete rows add witnesses
:freeze                 disable acquisition; full records report held-out right-side prediction
:context                clear temporal context; no change to relations
:inference [hard=true|false] [temperature=T] [readout=mean|map]
:read PATH [header=true|false] [episodes=true|false]
    UTF-8 data only, same semantics as interactive input; episodes resets context at each line.
:test PATH [header=true|false] [episodes=true|false] [mask=plus|minus]
    independent frozen examination, masks chosen boundary; sequence masks next token.
    Reports target accuracy or RMSE; target cells must be known, evidence may be missing.
    Does not change relation or live context/policy.
Data: whitespace or comma-separated values, quoted symbols, ? or NaN = missing.
A complete record in learn mode supplies a witness. Any incomplete record queries,
never learns an imputed value. Left-only records imply an entirely unknown right side.
Sequence tokens arrive in time order; a final ? asks for next-token completion.
A window of ORDER+1 tokens may contain masks anywhere; queries never change context.
Use :context between independent sequences. Predictions never feed themselves back.
:script PATH runs the same control and data lines; :help lists legacy commands too.
:quit leaves the terminal (not a browser command).
'''

def fresh():return {'active':None,'schemas':{},'policy':'learn','history':[]}
def get(lab):
    if not hasattr(lab,'observation'):lab.observation=fresh()
    return lab.observation

def opts(tokens,allowed):
    a=[];o={}
    for t in tokens:
        if '=' not in t:a.append(t);continue
        k,v=t.split('=',1)
        if k not in allowed or k in o:raise ValueError('Unknown or repeated option '+k)
        o[k]=allowed[k](v)
    return a,o

def enum(*values):
    def parse(v):
        if v not in values:raise ValueError('Expected '+ '|'.join(values))
        return v
    return parse

def temperature(v):
    x=num(v)
    if x<=0:raise ValueError('Temperature must be positive')
    return x

INFERENCE={'hard':boolean,'temperature':temperature,'readout':enum('mean','map')}

def valid_name(n):
    if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}',n):raise ValueError('Use a name of at most 100 letters, digits, dot, underscore or hyphen')
    return n

def types(s):
    a=[]
    for t in s.split(','):
        m=re.fullmatch(r'([rs])(?:\*([1-9][0-9]*))?',t)
        if m is None:raise ValueError('Use comma-separated r/s types or r*N, s*N')
        a.extend([m[1]]*int(m[2] or 1))
    if not a:raise ValueError('Boundary schema must not be empty')
    return a

def tokens(line):
    # CSV is allowed, but empty cells must be represented explicitly as ? or NaN.
    # A quoted label is one token; shlex also handles ordinary whitespace records.
    if ',' in line:
        try:
            vals=next(csv.reader([line],skipinitialspace=True,strict=True))
        except csv.Error as e:raise ValueError('Invalid comma-separated record: '+str(e))
        if len(vals)>1 and all(v.strip() for v in vals):return [v.strip() for v in vals]
        if len(vals)>1:raise ValueError('Empty CSV cell; write ? or NaN explicitly')
    return shlex.split(line,comments=False)

def value(v,t):
    if v=='?' or v.lower()=='nan':return None
    if t=='r':return num(v)
    if not v or len(v)>256:raise ValueError('Symbol must have 1–256 characters')
    return v

def stored(lab,name):
    I=lab.o.instructions.get(name)
    if I is not None and I.provenance.get('adapter')!=ADAPTER:raise ValueError('Name belongs to a different native object; choose another name')
    return I

def schema(lab):
    st=get(lab);n=st['active']
    if n is None:raise ValueError('No active observation relation; use :educate classifier or :relation NAME LEFT RIGHT')
    cfg=st['schemas'][n]
    I=stored(lab,n)
    if I is not None:
        saved=I.provenance['schema']
        if any(saved[k]!=cfg[k] for k in ('left','right','order')):raise ValueError('Active schema conflicts with native object')
        # Vocabulary resides in the instruction's provenance, including on :merge.
    return n,cfg,I

def widths(ty,vocab):return [1 if t=='r' else len(v) for t,v in zip(ty,vocab)]
def encode(row,ty,vocab):
    out=[]
    for v,t,labels in zip(row,ty,vocab):
        if t=='r':out.append(v)
        elif v is None:out.extend([None]*len(labels))
        elif v not in labels:raise KeyError(v)
        else:out.extend([float(v==z) for z in labels])
    return out

def expand(Y,ty,old,new):
    parts=[];start=0
    for t,a,b in zip(ty,old,new):
        w=1 if t=='r' else len(a);part=Y[:,start:start+w];start+=w
        if t=='s' and len(b)>len(a):part=np.pad(part,((0,0),(0,len(b)-len(a))))
        parts.append(part)
    return np.concatenate(parts,axis=1)

def acquire(lab,name,cfg,I,row):
    ty=cfg['left']+cfg['right'];split=len(cfg['left']);vocab=copy.deepcopy(I.provenance['vocabulary']) if I is not None else [[] for _ in ty]
    old=copy.deepcopy(vocab)
    for j,(v,t) in enumerate(zip(row,ty)):
        if t=='s' and v not in vocab[j]:
            vocab[j].append(v)
    encoded=np.array(encode(row,ty,vocab),float);m=sum(widths(cfg['left'],vocab[:split]));n=0 if I is None else len(I.symbols)
    if I is not None and old==vocab:
        matches=np.flatnonzero(np.all(I.minus==encoded[:m],axis=1)&np.all(I.plus==encoded[m:],axis=1))
        if len(matches):
            I.mass[int(matches[0])]=phi(I.mass[int(matches[0])]);lab.o.core.acquire_observation(I,I,encoded);return 'reinforced'
    if lab.max_witnesses and n>=lab.max_witnesses:raise ValueError('Witness capacity reached; no observation acquired')
    Y=encoded[None,:] if I is None else np.vstack((expand(I.Y,ty,old,vocab),encoded))
    provenance={'adapter':ADAPTER,'schema':{k:copy.deepcopy(cfg[k]) for k in ('left','right','order')},'vocabulary':vocab,'encoding':'r scalar; s one-hot per coordinate; repeated record increases mass'}
    J=Instruction(name,Y[:,:m],Y[:,m:],([] if I is None else list(I.symbols))+[f'w{n}'],np.array([phi(0.)]) if I is None else np.r_[I.mass,phi(0.)],None if I is None else np.r_[I.cost,0.],provenance)
    colmap=[];start=0
    for a,b in zip(widths(ty,old),widths(ty,vocab)):
        colmap.extend(range(start,start+a));start+=b
    lab.o.core.acquire_observation(J,I,encoded,colmap)
    lab.o.install(J);return 'acquired'

def decode(v,ty,vocab):
    out=[];distributions=[];j=0
    for t,labels in zip(ty,vocab):
        if t=='r':out.append(float(v[j]));distributions.append(None);j+=1
        else:
            p=np.asarray(v[j:j+len(labels)]);j+=len(labels);ix=int(np.argmax(p));out.append(labels[ix]);distributions.append({z:float(p[i]) for i,z in enumerate(labels)})
    return out,distributions

def query(lab,name,cfg,I,row,live=False,commit=False):
    if I is None:return {'status':'uneducated','completed':None,'relation':name}
    ty=cfg['left']+cfg['right'];vocab=I.provenance['vocabulary'];m=I.minus.shape[1]
    try:e=encode(row,ty,vocab)
    except KeyError as exc:return {'status':'unseen_symbol','symbol':str(exc.args[0]),'completed':None,'relation':name}
    if live:
        core=lab.o.core;q=core.maintain_actuality(core.observe(I,e[:m],e[m:],kind='sequence' if cfg['order'] is not None else 'record',hard=cfg['hard'],temperature=cfg['temperature']),commit=commit)
    else:q=lab.o.execute(name,e[:m],e[m:],hard=cfg['hard'],temperature=cfg['temperature'])
    if q['status']=='contradiction':return {'status':'contradiction','completed':None,'relation':name,'work':q['work']}
    mean=np.r_[q['minus'],q['plus']];selected=np.r_[q['map_minus'],q['map_plus']]
    pred,dist=decode(selected if cfg['readout']=='map' else mean,ty,vocab)
    _,marginal=decode(mean,ty,vocab)
    # A completion preserves the actual observations; the witness itself may differ in graded mode.
    completed=[x if x is not None else y for x,y in zip(row,pred)]
    probs={str(i):p for i,p in enumerate(marginal) if p is not None and row[i] is None}
    ties={i:[label for label,w in p.items() if abs(w-max(p.values()))<=1e-12] for i,p in probs.items()}
    return {'status':q['status'],'relation':name,'completed':completed,'missing_indices':[i for i,x in enumerate(row) if x is None],
            'missing_values':[completed[i] for i,x in enumerate(row) if x is None],
            'symbol_weights':probs,'marginal_ties':{i:t for i,t in ties.items() if len(t)>1},
            'selected':q['selected'],'actuality':q.get('actuality'), 'energy':q['energy'],'support':len(q['support']),'work':q['work'],**({'temperature_source':q['temperature_source'],'dyad':q['dyad']} if 'dyad' in q else ({'temperature_source':'legacy_exact' if cfg['hard'] else 'legacy_temperature'} if I.provenance.get('dyad_status') else {}))}

def observe(lab,line):
    name,cfg,I=schema(lab);st=get(lab);ts=tokens(line)
    if not ts:raise ValueError('Empty observation')
    if cfg['order'] is not None:
        order=cfg['order'];vs=[value(x,cfg['right'][0]) for x in ts]
        if any(x is None for x in vs):
            # An explicitly masked window is a bilateral probe. A trailing mask can use live history.
            if len(vs)==order+1:return query(lab,name,cfg,I,vs)
            if vs[-1] is not None or any(x is None for x in vs[:-1]):raise ValueError(f'Interior masks require exactly {order+1} tokens in a complete window')
            hist=(st['history']+vs[:-1])[-order:]
            if len(hist)<order:return {'status':'need_context','have':len(hist),'need':order,'completed':None}
            return query(lab,name,cfg,I,hist+[None],live=not vs[:-1])
        acquired=reinforced=0
        for x in vs:
            hist=st['history'];I=stored(lab,name)
            if len(hist)==order and st['policy']=='learn':
                delta=acquire(lab,name,cfg,I,hist+[x]);acquired+=delta=='acquired';reinforced+=delta=='reinforced'
            if len(hist)==order and st['policy']=='freeze' and I is not None:
                try:
                    e=encode(hist+[x],cfg['left']+cfg['right'],I.provenance['vocabulary']);m=I.minus.shape[1];core=lab.o.core
                    o=core.observe(I,e[:m],e[m:],kind='sequence',hard=cfg['hard'],temperature=cfg['temperature'])
                    if o['result']['status']=='contradiction':core.reset_actuality(I)
                    else:core.maintain_actuality(o)
                except KeyError:lab.o.core.reset_actuality(I)
            st['history']=(hist+[x])[-order:]
        return {'status':'observed','relation':name,'tokens':len(vs),'acquired':acquired,'reinforced':reinforced,'context':st['history'],'policy':st['policy']}
    if not cfg['left']:
        # Defer the real/symbol sample dimension to a fully observed teaching record.
        nr=len(cfg['right']);m=len(ts)-nr
        if st['policy']=='freeze' or any(t=='?' or t.lower()=='nan' for t in ts):return {'status':'uneducated','completed':None,'relation':name,'note':'First supply a complete labelled record in learn mode'}
        if m<1:raise ValueError('First record must have at least one input')
        trial=dict(cfg,left=[cfg['auto_left']]*m);row=[value(v,t) for v,t in zip(ts,trial['left']+trial['right'])]
        delta=acquire(lab,name,trial,I,row);cfg['left']=trial['left'];return {'status':delta,'relation':name,'witnesses':1}
    ty=cfg['left']+cfg['right'];m=len(cfg['left'])
    if len(ts)==m:ts+=['?']*len(cfg['right'])
    if len(ts)!=len(ty):raise ValueError(f'Expected {len(ty)} values, or {m} left-side values; received {len(ts)}')
    row=[value(x,t) for x,t in zip(ts,ty)]
    if any(v is None for v in row):return query(lab,name,cfg,I,row)
    if st['policy']=='freeze':
        q=query(lab,name,cfg,I,row[:m]+[None]*len(cfg['right']),live=True,commit=True);q['target']=row[m:];return q
    delta=acquire(lab,name,cfg,I,row);return {'status':delta,'relation':name,'witnesses':len(stored(lab,name).symbols)}

def declare(lab,name,cfg):
    name=valid_name(name);st=get(lab);I=stored(lab,name);old=st['schemas'].get(name) or (I.provenance['schema'] if I is not None else None)
    if old and cfg.get('auto_left') and old['left']:
        if any(t!=cfg['auto_left'] for t in old['left']):raise ValueError('Auto schema conflicts with existing left boundary')
        cfg['left']=list(old['left'])
    if old and (any(old[k]!=cfg[k] for k in ('left','right','order')) or (not old['left'] and old.get('auto_left')!=cfg.get('auto_left'))):raise ValueError('A relation with this name has a different schema; choose a fresh name')
    st['schemas'][name]=cfg;st['active']=name;st['history']=[];lab.o.core.reset_actuality(I);return status(lab)

def status(lab):
    st=get(lab);n=st['active'];cfg=st['schemas'].get(n);I=lab.o.instructions.get(n)
    return {'active':n,'schema':cfg,'policy':st['policy'],'context':st['history'],'declared':list(st['schemas']),
            'witnesses':0 if I is None else len(I.symbols),'vocabulary':None if I is None else I.provenance.get('vocabulary'),**({'coupled_core':{'state':I.provenance.get('dyad_status','legacy'),'B1':len(I.symbols),'B2':0 if I.dyad_state is None else len(I.dyad_state['population']),'events':0 if I.dyad_state is None else I.dyad_state['events'],'actuality':None if I.dyad_state is None else {'b1':I.dyad_state['last1'].tolist(),'b2':I.dyad_state['last2'],'present':I.dyad_state['present']},'temperature_source':'legacy' if I.dyad_state is None else 'acquired_psi'}} if I is not None and I.provenance.get('dyad_status') else {})}

def rows(path,header=False):
    p=Path(path)
    with p.open(encoding='utf-8-sig',newline='') as f:
        skipped=not header
        for i,line in enumerate(f,1):
            line=line.strip()
            if not line or line.startswith('#'):continue
            if not skipped:skipped=True;continue
            if line.startswith(':'):raise ValueError(f'{p}:{i}: :read/:test accept data, not commands; use :script')
            yield i,line

def read(lab,path,header=False,episodes=False):
    st=get(lab);n,cfg,I=schema(lab);counts={};queries=[];total=0
    if episodes and cfg['order'] is None:raise ValueError('episodes=true requires :sequence')
    for i,line in rows(path,header):
        try:
            if episodes:st['history']=[];lab.o.core.reset_actuality(stored(lab,n))
            r=observe(lab,line);total+=1;key=r['status'];counts[key]=counts.get(key,0)+1
            if 'completed' in r:queries.append({'line':i,**r})
        except Exception as e:raise ValueError(f'{path}:{i}: {e}; {total} preceding records remain effective') from e
    return {'status':'read','path':str(path),'records':total,'counts':counts,'queries':queries,'witnesses':status(lab)['witnesses']}

def test(lab,path,header=False,episodes=False,mask='plus'):
    n,cfg,I=schema(lab)
    if I is None:raise ValueError('No acquired witnesses; educate the relation before examination')
    m=len(cfg['left']);ty=cfg['left']+cfg['right'];hist=[];records=[];cat_n=cat_ok=cat_seen=num_n=num_seen=0;sq=0.;no=0
    if episodes and cfg['order'] is None:raise ValueError('episodes=true requires :sequence')
    if cfg['order'] is not None and mask!='plus':raise ValueError('Sequence examination masks the next token only')
    def score(row,ids,line,pos=None):
        nonlocal cat_n,cat_ok,cat_seen,num_n,num_seen,sq,no
        clamp=[None if j in ids else x for j,x in enumerate(row)];r=query(lab,n,cfg,I,clamp);p=r['completed'];no+=p is None
        for j in ids:
            if ty[j]=='s':cat_n+=1;cat_seen+=p is not None;cat_ok+=p is not None and p[j]==row[j]
            else:
                num_n+=1
                if p is not None:num_seen+=1;sq+=(p[j]-row[j])**2
        records.append({'line':line,'position':pos,'status':r['status'],'target':[row[j] for j in ids],'prediction':None if p is None else [p[j] for j in ids]})
    for i,line in rows(path,header):
        try:
            ts=tokens(line)
            if cfg['order'] is not None:
                if episodes:hist=[]
                for pos,t in enumerate(ts):
                    v=value(t,cfg['right'][0]);
                    if v is None:raise ValueError('Examination needs observed target tokens')
                    if len(hist)==cfg['order']:score(hist+[v],[m],i,pos)
                    hist=(hist+[v])[-cfg['order']:]
            else:
                if len(ts)!=len(ty):raise ValueError(f'Examination requires {len(ty)} values')
                row=[value(v,t) for v,t in zip(ts,ty)]
                ids=list(range(m,len(ty))) if mask=='plus' else list(range(m))
                if any(row[j] is None for j in ids):raise ValueError('Examination targets must be observed; other coordinates may be missing')
                score(row,ids,i)
        except Exception as e:raise ValueError(f'{path}:{i}: {e}') from e
    return {'status':'examined','relation':n,'path':str(path),'cases':len(records),'unresolved':no,'categorical_targets':cat_n,'categorical_covered':cat_seen,'categorical_correct':cat_ok,
            'accuracy':cat_ok/cat_n if cat_n else None,'numeric_targets':num_n,'numeric_covered':num_seen,'rmse_on_covered':math.sqrt(sq/num_seen) if num_seen else None,'cases_detail':records}

def dispatch(lab,line):
    cmd,*a=shlex.split(line);st=get(lab)
    if cmd==':relation':
        a,o=opts(a,INFERENCE)
        if len(a)!=3:raise ValueError('Use :relation NAME LEFT RIGHT [options]')
        auto=a[1][0] if a[1] in ('r*','s*') else None
        l,r=([] if auto else types(a[1])),types(a[2]);return declare(lab,a[0],dict(left=l,right=r,order=None,auto_left=auto,hard=all(t=='s' for t in (([auto] if auto else l)+r)),temperature=.1,readout='mean')|o)
    if cmd==':sequence':
        a,o=opts(a,INFERENCE)
        if len(a) not in (2,3) or int(a[1])<1:raise ValueError('Use :sequence NAME ORDER [r|s]; order must be positive')
        t=enum('r','s')(a[2]) if len(a)==3 else 's';k=int(a[1]);return declare(lab,a[0],dict(left=[t]*k,right=[t],order=k,hard=True,temperature=.1,readout='mean')|o)
    if cmd==':use' and len(a)==1:
        n=a[0];I=stored(lab,n);cfg=st['schemas'].get(n)
        if cfg is None and I is not None:cfg=dict(I.provenance['schema'],hard=I.provenance['schema']['order'] is not None or all(t=='s' for t in I.provenance['schema']['left']+I.provenance['schema']['right']),temperature=.1,readout='mean')
        if cfg is None:raise ValueError('No typed relation named '+n)
        return declare(lab,n,cfg)
    if cmd==':observation' and not a:return status(lab)
    if cmd in (':learn',':freeze',':context') and not a:
        if cmd==':context':st['history']=[];lab.o.core.reset_actuality(stored(lab,st['active']))
        else:st['policy']=cmd[1:]
        return status(lab)
    if cmd==':inference':
        a,o=opts(a,INFERENCE)
        if a:raise ValueError('Use :inference [hard=...] [temperature=...] [readout=...]')
        _,cfg,_=schema(lab);cfg.update(o);return status(lab)
    if cmd in (':read',':test'):
        a,o=opts(a,{'header':boolean,'episodes':boolean}|({'mask':enum('minus','plus')} if cmd==':test' else {}))
        if len(a)!=1:raise ValueError('Use '+cmd+' PATH [options]')
        return (read if cmd==':read' else test)(lab,a[0],**o)
    raise ValueError('Invalid observation command; see :help')

def education_path(arg):
    p=ROOT/'education'/'observation'/(arg+'.syn') if re.fullmatch(r'[A-Za-z0-9_-]+',arg) else Path(arg)
    if not p.is_file():raise ValueError('Education not found: '+str(p))
    if p.suffix!='.syn':raise ValueError('Education file must have .syn extension; :load accepts original JSON curricula')
    return p


def human_report(r):
    """Compact human readout; structured API and batch results retain all diagnostics."""
    from control_language import report
    if not isinstance(r,dict):return report(r)
    status=r.get('status')
    if status in ('acquired','reinforced') and 'relation' in r:return f"{status} · {r['witnesses']} witnesses in {r['relation']}"
    if status=='observed' and 'tokens' in r:return f"observed {r['tokens']} tokens · +{r['acquired']} new / {r['reinforced']} reinforced · context: "+' '.join(map(str,r['context']))
    if status in ('compatible','graded','contradiction','unseen_symbol','uneducated','need_context') and 'completed' in r:
        if r['completed'] is None:return report(r)
        def fmt(x):return format(x,'.8g') if isinstance(x,float) else str(x)
        out='  '.join(map(fmt,r['missing_values']))+'\n  '+status+' · residual energy '+fmt(r['energy'])+' · '+str(r['support'])+' supported witnesses'
        if r.get('temperature_source')=='acquired_psi':out+=' · acquired ψ · B₂ '+str(len(r['dyad']['b2']))+' active field coordinates · '+str(len(r['dyad']['cycles']))+' reciprocal cycles'
        if r.get('target') is not None:out+=' · target: '+' '.join(map(fmt,r['target']))
        for i,p in r['symbol_weights'].items():
            ordered=sorted(p.items(),key=lambda z:-z[1]);out+='\n  coordinate '+i+' weights: '+', '.join(k+'='+fmt(v) for k,v in ordered[:8])+(' …' if len(ordered)>8 else '')
        if r.get('marginal_ties'):out+='\n  tied marginal maxima: '+str(r['marginal_ties'])
        return out
    if status=='examined':return report({k:v for k,v in r.items() if k!='cases_detail'})+'\n(per-case results retained in structured batch output)'
    if status=='read' and 'queries' in r:
        out=report({k:v for k,v in r.items() if k!='queries'})
        for q in r['queries'][:12]:out+='\nline '+str(q['line'])+': '+human_report(q)
        if len(r['queries'])>12:out+=f"\n… {len(r['queries'])-12} further readouts retained in structured batch output"
        return out
    if 'active' in r and 'schema' in r and 'policy' in r:
        c=r['schema'];layout='no relation' if c is None else ((','.join(c['left']) or c.get('auto_left','?')+'*')+' -> '+','.join(c['right']))
        return f"{r['active'] or 'newborn'} · {layout} · {r['policy']} · {r['witnesses']} witnesses"+(' · context: '+' '.join(map(str,r['context'])) if r['context'] else '')+('\n'+report(c) if c and r.get('vocabulary') is not None else '')+('\n'+report(r['coupled_core']) if r.get('coupled_core') else '')
    if status in ('completed','failed') and 'results' in r:
        out=[]
        for row in r['results']:out.append(f"{row['line']}> {row['command']}\n"+human_report(row['result']))
        if r.get('error'):out.append('Stopped: '+report(r['error']))
        return f"status: {status}\ncompleted: {r['completed']} lines\n"+'\n\n'.join(out)
    return report(r)
