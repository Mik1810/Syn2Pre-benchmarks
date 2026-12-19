import os,json,time
from pathlib import Path
from lecture import live
out={}
for policy in ('global','neighbor','compact'):
 for fb in ('0','1'):
  os.environ['SYNPRE_CORE']='dyad';os.environ['SYNPRE_PSI_RADIUS']=policy;os.environ['SYNPRE_DYAD_FEEDBACK']=fb
  os.environ['SYNPRE_PSI_DIM']='0';os.environ['SYNPRE_PSI2_DIM']='0';os.environ['SYNPRE_PSI2_RADIUS']='global';os.environ['SYNPRE_DYAD_RETURN']='identify'
  key=policy+'_feedback'+fb;out[key]={}
  for part in (1,3,4):
   t=time.monotonic();r=live.run(part)
   if part==1:s={'accuracy':r['test']['accuracy']}
   elif part==3:s={'rmse':r['real']['test']['rmse_on_covered'],'stream_accuracy':{x['name']:x['test']['accuracy'] for x in r['streams']}}
   else:s={'rmse':r['regression']['test']['rmse_on_covered'],'regions':r['regression']['regions']}
   out[key][part]=s;print(key,part,s,'seconds',round(time.monotonic()-t,2),flush=True);Path('split_results.json').write_text(json.dumps(out,indent=2))
