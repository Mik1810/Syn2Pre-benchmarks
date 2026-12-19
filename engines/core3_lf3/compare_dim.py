import os,json,time
from pathlib import Path
from lecture import live
out={}
for dim2 in ('0','1'):
 os.environ.update(SYNPRE_CORE='dyad',SYNPRE_PSI_RADIUS='competitive',SYNPRE_DYAD_FEEDBACK='1',SYNPRE_DYAD_RETURN='contrast',SYNPRE_PSI2_RADIUS='competitive',SYNPRE_PSI_DIM='1',SYNPRE_PSI2_DIM=dim2)
 key='dim1_dim2_'+dim2;out[key]={}
 for name in ('wine','real','sine','iris','digits'):
  t=time.monotonic();c=live.new(name)
  if name=='wine':rows=live.script(c,'wine_select');r=live.tune(c,rows,':test lecture/data/wine_test.csv header=true','accuracy');s={'accuracy':r['test']['accuracy'],'validation':r['validation'][0]['value']}
  elif name=='real':rows=live.script(c,'real');r=live.tune(c,rows,':test lecture/data/real_test.txt','rmse_on_covered');s={'rmse':r['test']['rmse_on_covered'],'validation':r['validation'][0]['value']}
  elif name=='sine':r=live.run(4)['regression'];s={'rmse':r['test']['rmse_on_covered'],'regions':r['regions'],'validation':r['validation'][0]['value']}
  else:
   rows=live.cmd(c,':script school/experiments/records/'+name+'.syn');assert rows['status']=='completed',rows;s={'tests':[(r['command'],r['result']['accuracy']) for r in rows['results'] if r['command'].startswith(':test')]}
  out[key][name]=s;print(key,name,s,'seconds',round(time.monotonic()-t,2),flush=True);Path('dimension_results.json').write_text(json.dumps(out,indent=2))
