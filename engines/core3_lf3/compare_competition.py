import os,json,time
from pathlib import Path
from lecture import live
out={}
for policy,feedback,ret in [('competitive','0','identify'),('competitive','1','identify'),('competitive','1','contrast'),('query','1','identify')]:
 os.environ['SYNPRE_CORE']='dyad';os.environ['SYNPRE_PSI_RADIUS']=policy;os.environ['SYNPRE_DYAD_FEEDBACK']=feedback;os.environ['SYNPRE_DYAD_RETURN']=ret
 os.environ['SYNPRE_PSI_DIM']='0';os.environ['SYNPRE_PSI2_DIM']='0';os.environ.setdefault('SYNPRE_PSI2_RADIUS','global')
 key=f'{policy}_{feedback}_{ret}';out[key]={}
 # unchanged scripts and test command, no categorical stream repetition needed here
 for name in ('wine','real','sine'):
  t=time.monotonic();c=live.new(name)
  if name=='wine':rows=live.script(c,'wine_select');r=live.tune(c,rows,':test lecture/data/wine_test.csv header=true','accuracy');s={'accuracy':r['test']['accuracy'],'validation':r['validation']}
  elif name=='real':rows=live.script(c,'real');r=live.tune(c,rows,':test lecture/data/real_test.txt','rmse_on_covered');s={'rmse':r['test']['rmse_on_covered'],'validation':r['validation']}
  else:
   r=live.run(4)['regression'];s={'rmse':r['test']['rmse_on_covered'],'regions':r['regions'],'validation':r['validation']}
  out[key][name]=s;print(key,name,s,'seconds',round(time.monotonic()-t,2),flush=True);Path('competition_results.json').write_text(json.dumps(out,indent=2))
