"""Original School 04 interface assertions run through the new core in legacy mode.
The sole audit change checks the preserved reference core, not the experimental file.
"""
import copy, hashlib, json, os, shlex, socket, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import urlopen, Request
from syn2lab import Syn2Lab
from unified_lab import Controller
from school.bench import digest
from school.script_batch import run
from school.tree import read_tree
ROOT=Path(__file__).resolve().parent

def check(s):print('PASS: '+s,flush=True)
def throws(fn):
    try:fn()
    except (ValueError,KeyError,OSError):return
    raise AssertionError('Expected error')
def main():
    os.environ['SYNPRE_CORE']='legacy'
    m=json.loads((ROOT/'core_audit/patch_manifest.json').read_text())
    for p,h in m['installed'].items():assert hashlib.sha256((ROOT/('synpre/core_legacy.py' if p=='synpre/core.py' else p)).read_bytes()).hexdigest()==h,p
    check('Archived reference CoreISA and unchanged OS/dyad hashes match original audit; running compatibility branch')
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);c=Controller(Syn2Lab(t/'state.json'));cmd=lambda s:c.control(s)['result'];lab=c.lab
        cmd(':new');assert cmd(':educate classifier')['status']=='completed';assert cmd('1 ?')['status']=='uneducated';assert not lab.o.instructions
        cmd('1 2 A');cmd('3 4 B');cmd('1 2 A');assert lab.o.instructions['classifier'].mass.tolist()==[2.,1.]
        cmd('0 0 C');I=lab.o.instructions['classifier'];assert I.minus.shape==(3,2) and I.plus.tolist()==[[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]]
        before=digest(lab.o);assert cmd('1 NaN ?')['missing_values'][-1]=='A';assert cmd('1 2')['missing_values']==['A'];assert cmd('? ? B')['completed'][-1]=='B';assert abs(cmd('1 NaN A')['missing_values'][0]-2.)<.001;assert cmd('? ? Z')['status']=='unseen_symbol';assert digest(lab.o)==before
        throws(lambda:cmd('1 2 3 A'));assert digest(lab.o)==before
        cmd(':freeze');assert cmd('1 2 C')['missing_values']==['A'];assert digest(lab.o)==before
        cmd(':inference hard=true');assert cmd('8 8 ?')['status']=='contradiction';assert cmd('? ? B')['missing_values']==[3.,4.]
        p=t/'exam.csv';p.write_text('a,b,label\n1,NaN,A\n3,4,B\n');r=cmd(':test '+str(p)+' header=true');assert r['accuracy']==1 and r['cases']==2 and digest(lab.o)==before
        check('Auto dimension, categorical expansion, repeated mass, NaNs, forward/reverse, freeze and masked examination')
        cmd(':save '+str(t/'saved.json'));cmd(':new');assert not lab.o.instructions;cmd(':restore '+str(t/'saved.json'));assert digest(lab.o)==before;assert cmd(':observation')['policy']=='freeze';assert cmd('? ? B')['missing_values']==[3.,4.]
        cmd(':new');cmd(':merge '+str(t/'saved.json'));cmd(':use classifier');assert cmd('1 2 ?')['missing_values']==['A'];check('Save/restore typed metadata; :merge native dictionary; :use')
        cmd(':new');cmd(':educate sequence');cmd('1 2 3 1 2 3');st=copy.deepcopy(lab.observation);before=digest(lab.o);assert cmd('1 2 ?')['missing_values']==['3'];assert cmd('? 2 3')['missing_values']==['1'];assert lab.observation==st and digest(lab.o)==before
        cmd(':context');assert cmd('?')['status']=='need_context';cmd('1 2');assert cmd('?')['missing_values']==['3'];cmd(':freeze');cmd('0 4 5');assert digest(lab.o)==before
        p=t/'episodes.txt';p.write_text('1 2 3\n2 3 1\n');r=cmd(':test '+str(p)+' episodes=true');assert r['accuracy']==1 and r['cases']==2 and lab.observation['history']==['4','5'] and digest(lab.o)==before
        check('Sequence contexts, arbitrary masked window, no self-feeding, frozen test context independent')
        cmd(':new');cmd(':educate xor');cmd('0 0 0');cmd('0 1 1');cmd('1 0 1');cmd('1 1 0');assert cmd('1 0 ?')['missing_values']==['1'];assert cmd('1 ? ?')['marginal_ties'];assert cmd('? 1 1')['missing_values']==['0'];check('Exact symbolic XOR and ambiguity')
        bad=t/'bad.txt';bad.write_text('0 0 0\nwrong dimensions bad extra\n1 1 1\n');before=lab.o.instructions['xor'].mass[0];throws(lambda:cmd(':read '+str(bad)));assert lab.o.instructions['xor'].mass[0]==before+1
        r=cmd('0 1 1\n:no-such-command\n:educate last 0->0');assert r['status']=='failed' and r['completed']==1 and 'last' not in lab.o.instructions
        e=t/'bad.syn';e.write_text(':relation local r r\n:no-such-command\n');r=cmd(':educate '+str(e)+'\n:relation should_not_exist r r');assert r['status']=='failed' and 'should_not_exist' not in lab.observation['schemas']
        check('File and script errors stop at correct boundary; earlier observations retained')
        tree=read_tree();assert len(tree)>=13
        plan=t/'plan.json';plan.write_text(json.dumps([{'id':'bad','script':str(e)},{'id':'good','script':'school/experiments/records/classification.syn'}]));r=run(plan,t/'run');assert [j['status'] for j in r['jobs']]==['failed','completed'];assert (t/'run/good/state.json').exists();check('Independent scripts and failure isolation')
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        proc=subprocess.Popen([sys.executable,'syn2lab.py','--port',str(port),'--state',str(t/'http.json')],env=dict(os.environ,OPENBLAS_NUM_THREADS='1'),stdout=subprocess.DEVNULL)
        try:
            base=f'http://127.0.0.1:{port}'
            for i in range(100):
                try:urlopen(base+'/status',timeout=1).close();break
                except OSError:time.sleep(.05)
            def post(s):return json.load(urlopen(Request(base+'/control',data=json.dumps({'line':s}).encode(),headers={'Content-Type':'application/json'})))
            assert b'Observation' in urlopen(base+'/version').read();assert b'Human Control' in urlopen(base).read();assert b'Input Stream' in urlopen(base+'/advanced').read()
            assert post(':educate classifier\n1 2 A\n3 4 B\n1 NaN ?')['result']['results'][-1]['result']['missing_values'][-1]=='A'
            assert json.load(urlopen(base+'/school/tree'))==tree
            assert b'School 04' in urlopen(base+'/school/manual').read()
            check('Actual HTTP console, observation execution, tree, advanced route and manual')
        finally:proc.terminate();proc.wait(timeout=10)
    print('All School 04 checks passed.')
if __name__=='__main__':main()
