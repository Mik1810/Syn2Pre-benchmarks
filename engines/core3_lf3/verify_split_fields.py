"""Additional state/field checks on Core 02, independent of OS changes."""
import os,copy,json
import numpy as np
from lecture import live
from synpre import Instruction
from pathlib import Path
os.environ.update(SYNPRE_CORE='dyad',SYNPRE_PSI_RADIUS='competitive',SYNPRE_PSI2_RADIUS='competitive',SYNPRE_PSI_DIM='1',SYNPRE_PSI2_DIM='1',SYNPRE_DYAD_RETURN='contrast',SYNPRE_DYAD_FEEDBACK='1')
c=live.new('splitfields')
for cmd in (':new',':relation t r r',':learn','0 0','1 2','2 3','3 5','4 8',':freeze'):live.cmd(c,cmd)
I=c.lab.o.instructions['t'];s=I.dyad_state;core=c.lab.o.core
assert s['P1'].shape==I.Y.shape and not np.shares_memory(s['P1'],I.minus)
assert s['P2'].shape==s['Y2'].shape and np.max(np.abs(s['P2']-s['Y2']))>0
r=core.dyad_execute(I,[1.25]);trace=r['dyad'];assert len(trace['r1_phi'])==2 and len(trace['r1_psi_actual'])==len(I.symbols)
assert trace['cycles'] and len(trace['cycles'][0]['r2_psi'])==2*len(I.symbols)
assert any(np.any(np.array(t['r2_distinction'])<0) for t in trace['cycles'])
Q=Instruction.load(copy.deepcopy(I.dump()));os.environ.update(SYNPRE_PSI_RADIUS='global',SYNPRE_PSI2_RADIUS='global',SYNPRE_PSI_DIM='0',SYNPRE_PSI2_DIM='0',SYNPRE_DYAD_RETURN='identify')
assert core.dyad_execute(Q,[1.25])==r
assert core.dyad_execute(I,[1.25])==r
old=copy.deepcopy(I.dump());old['dyad_state']['version']=1
try:Instruction.load(old)
except ValueError:pass
else:raise AssertionError('Core01 adaptive state accepted silently')
res={'separate_maps':True,'signed_distinctions':True,'actual_fields_exposed':True,'checkpoint_policy_invariant':True,'old_adaptive_checkpoint_rejected':True}
Path('split_fields_verification.json').write_text(json.dumps(res,indent=2));print(res)
