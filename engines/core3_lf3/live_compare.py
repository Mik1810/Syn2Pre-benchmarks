"""Optional real-model experiment. Requires local Ollama; no hosted API.
Compare full-transcript model answers with acquired native memory after disconnect.
Teacher-proposed frames are admitted only when they match independently authored reference annotations.
No test annotations are given to the model. Output is written after each query.
"""
import argparse,json,urllib.request,time,os
from pathlib import Path
from experiment import new,phrase,FRAMES,LANGS,KINDS,expected,observed
from assimilation import Assimilator
from multilingual_corpus import norm

def call(model,system,payload,schema,timeout=180):
    body={'model':model,'stream':False,'format':schema,'options':{'temperature':0},'messages':[{'role':'system','content':system},{'role':'user','content':json.dumps(payload,ensure_ascii=False)}]}
    req=urllib.request.Request('http://127.0.0.1:11434/api/chat',json.dumps(body).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=timeout) as f:raw=f.read(1_000_001)
    if len(raw)>1_000_000:raise ValueError('oversized response')
    return json.loads(json.loads(raw)['message']['content'])
ANN={'type':'object','properties':{'kind':{'type':'string','enum':KINDS},'predicate':{'type':'string','enum':['lives_in','studies','owns','is_a']},'spans':{'type':'object','properties':{'s':{'type':['string','null']},'o':{'type':['string','null']}},'required':['s','o']}},'required':['kind','predicate','spans']}
ANS={'type':'object','properties':{'triples':{'type':'array','items':{'type':'array','minItems':3,'maxItems':3,'items':{'type':'string'}}}},'required':['triples']}

def run(model,out,n,predicates):
    out=Path(out);out.mkdir(exist_ok=True,parents=True);t0=time.monotonic();o,m=new();a=Assimilator(m);truth={tuple(r['triple']) for r in m.rows('facts')};history=[];records=[];scores={'annotation_attempts':0,'annotation_accepted':0,'native_assertions_correct':0,'native_assertions_total':0,'standalone_correct':0,'disconnected_correct':0,'test_total':0,'model_errors':0}
    def save():
        (out/'results.json').write_text(json.dumps({'model':model,'predicates':predicates,'scores':scores,'seconds':round(time.monotonic()-t0,2),'records':records},indent=2,ensure_ascii=False))
    for l in LANGS:
        for p in predicates:
            for k in KINDS:
                for s,b in [('Avelin','Torvessa'),('Merodan','Lunefar')]:
                    text=phrase(l,p,k,s,b);gold={r:v for r,v in [('s',s),('o',b)] if r in {'assert':['s','o'],'forward':['s'],'reverse':['o'],'polar':['s','o']}[k]};scores['annotation_attempts']+=1
                    try:
                        d=call(model,'Annotate the utterance. s=subject, o=object, copy EXACT contiguous surface spans; unknown roles null. assert is a statement, forward asks for object, reverse asks for subject, polar asks whether a complete relation holds. Map to the enumerated semantic predicates. Do not invent text.',{'language':l,'utterance':text},ANN)
                        spans={r:norm(v) for r,v in d['spans'].items() if v is not None};ok=d['kind']==k and d['predicate']==p and spans=={r:norm(v) for r,v in gold.items()}
                        if ok:a.observe(l,text,k,p,spans);scores['annotation_accepted']+=1
                        records.append({'phase':'teacher','text':text,'proposal':d,'accepted':ok})
                    except Exception as e:scores['model_errors']+=1;records.append({'phase':'teacher','text':text,'error':str(e)})
                    save()
    exams=[]
    for l in LANGS:
        for p in predicates:
            for i in range(n):
                s=f'novel {l} {p} person {i}'.replace('_',' ');b=f'new {l} {p} object {i}'.replace('_',' ');text=phrase(l,p,'assert',s,b);t=(s,p,b);truth.add(t);history.append({'language':l,'utterance':text});r=a.say(l,text);scores['native_assertions_total']+=1;scores['native_assertions_correct']+=int(r.get('triple')==list(t) and r['status']=='recorded testimony');ql=LANGS[(LANGS.index(l)+1)%3];exams.append((ql,phrase(ql,p,'forward',s,b),(s,p,None)))
    o.save(out/'educated.json')
    # First evaluate every native query without any model calls, from a restored checkpoint.
    from synpre.os import BipolarOS
    from multilingual import Multi
    a=Assimilator(Multi(BipolarOS.load(out/'educated.json')));native=[]
    for l,text,q in exams:native.append(a.say(l,text))
    # Standalone model gets the complete assertion transcript at each test query (strong baseline).
    # It does not get the reference answers, or access to SynPre's memory.
    for (l,text,q),r in zip(exams,native):
        gold=expected(truth,*q);scores['test_total']+=1;scores['disconnected_correct']+=int(observed(r)==gold and r.get('status')=='supported')
        try:
            d=call(model,'Answer the question using the complete conversation transcript, returning only supporting answer triples in canonical English. Use predicates lives_in, studies, owns, is_a. Return no triples if unsupported.',{'history':history,'language':l,'question':text},ANS)
            result={tuple(norm(v) if i!=1 else v for i,v in enumerate(t)) for t in d['triples']};scores['standalone_correct']+=int(result==gold);records.append({'phase':'test','question':text,'expected':sorted(gold),'native':r,'standalone':d})
        except Exception as e:scores['model_errors']+=1;records.append({'phase':'test','question':text,'expected':sorted(gold),'native':r,'error':str(e)})
        save()
    print(json.dumps(scores,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--out',default='live_assimilation');p.add_argument('--per-language',type=int,default=3);p.add_argument('--all-predicates',action='store_true');args=p.parse_args();run(args.model,args.out,args.per_language,list(FRAMES['en']) if args.all_predicates else ['lives_in'])
