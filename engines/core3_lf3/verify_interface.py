"""Verify colon protocol and unchanged persistence."""
from tempfile import TemporaryDirectory
from pathlib import Path
from lab import Lab
from control_language import parse
with TemporaryDirectory() as d:
    lab=Lab(Path(d)/'state.json')
    assert ':complete' in lab.control(':help')['report']
    lab.control(':educate identity 0->0 1->1')
    assert lab.control(':complete identity minus=1')['result']['plus']==[1.]
    assert lab.control(':complete identity plus=0')['result']['minus']==[0.]
    assert lab.control(':complete identity minus=1 plus=0')['result']['status']=='contradiction'
    assert len(lab.control(':complete identity')['result']['support'])==2
    lab.control(':compose identity identity twice')
    lab.control(':quotient twice reduced');lab.control(':reverse reduced inverse')
    lab.control(':assimilate inverse adapted epochs=2')
    lab.control(':educate xor 0,0->0 0,1->1 1,0->1 1,1->0')
    assert len(lab.control(':complete xor minus=1,?')['result']['support'])==2
    lab.control(':study discovered primitives=identity train=0->0 validation=1->1 depth=2')
    lab.control(':grid g 0->0 1->1 bits=2 epochs=2')
    lab.control(':regulate g minus=0');lab.control(':feedback minus=0 plus=0')
    for cmd in (':api {"name":"identity"}',':complete identity minus=nan',':educate o 0->0 0,1->1',':complete identity nonsense=1'):
        try:lab.control(cmd)
        except ValueError:pass
        else:raise AssertionError(cmd)
    path=Path(d)/'saved state.json';lab.control(f':save "{path}"');lab.control(':new');lab.control(f':restore "{path}"')
    assert lab.control(':complete identity minus=1')['result']['plus']==[1.]
    assert parse(':complete xor minus=1,?')[1]['minus']==[1.,None]
    # Inspect does not execute.
    t=lab.o.core.ticks;lab.control(':inspect identity');assert lab.o.core.ticks==t
print('PASS: all colon operations, constraints, validation, checkpoint, no JSON command')
