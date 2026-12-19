import json,os,time,traceback
from pathlib import Path
from lecture import live
import numpy as np
out={}
for mode in ('legacy','dyad'):
 os.environ['SYNPRE_CORE']=mode; out[mode]={}
 for part in (1,2,3,4):
  t=time.monotonic()
  try:
   r=live.run(part)
   if part==1: s={'accuracy':r['test']['accuracy'],'validation':r['validation'],'selected':r['selected']}
   elif part==2:s={'completed':r['result']['completed'],'entropy':r['entropy']}
   elif part==3:s={'real_rmse':r['real']['test']['rmse_on_covered'],'real_validation':r['real']['validation'],'streams':[{ 'name':x['name'],'accuracy':x['test']['accuracy'],'h':x['selected']['h']} for x in r['streams']]}
   else:s={'rmse':r['regression']['test']['rmse_on_covered'],'regions':r['regression']['regions'],'validation':r['regression']['validation'],'branches_mean':r['mean']['result']['completed']}
   s['seconds']=time.monotonic()-t; out[mode][part]=s
   if mode=='dyad':
    cs={1:'wine',2:'mixed',3:'real',4:'sine'};c=live.controllers[cs[part]];I=next(iter(c.lab.o.instructions.values()));ss=I.dyad_state
    s['B1']=len(I.symbols);s['B2']=len(ss['mass2']);s['events']=ss['events'];s['psi1_spread']=float(np.std(ss['lp1']));s['psi2_spread']=float(np.std(ss['lp2']))
   print(mode,part,s,flush=True)
  except Exception as e:out[mode][part]={'error':str(e)};traceback.print_exc()
  Path('dyad_results.json').write_text(json.dumps(out,indent=2,allow_nan=False))
