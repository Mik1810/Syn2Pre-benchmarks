"""Reproducible stream-runner regression checks. Optional audio tests if FFmpeg exists."""
import json, os, shutil, subprocess, sys, tempfile, wave
from pathlib import Path
from lab import Lab
from stream_audio import audio_samples
import numpy as np
ROOT=Path(__file__).resolve().parent

def run(root,source,dest,*args):
    p=subprocess.run([sys.executable,str(ROOT/'stream_run.py'),str(source),'--run-dir',str(root/dest),'--quiet',*args],cwd=ROOT,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'},capture_output=True,text=True)
    if p.returncode:raise AssertionError(p.stderr+'\n'+p.stdout)
    return json.loads((root/dest/'state.json').read_text())

def check(a,b):
    for key in ('instructions','ticks','audit','history','stats','pending'):
        assert a[key]==b[key],key

with tempfile.TemporaryDirectory() as tmp:
    r=Path(tmp);s=r/'short.txt';seq='αb\nac😀aba'*10;s.write_text(seq,encoding='utf-8')
    regular=Lab(r/'baseline.json');regular.start(dict(mode='temporal',policy='learn',name='stream',schema=['text/codepoint']))
    for i,c in enumerate(seq):regular.step(dict(position=i,a=[ord(c)]))
    regular.save()
    lean=run(r,s,'lean','--view-every','13','--view-seconds','0','--checkpoint-every','23','--checkpoint-seconds','0')
    check(json.loads((r/'baseline.json').read_text()),lean)
    print('PASS: headless temporal semantics equal the original Lab.step semantics')
    s=r/'long.txt';s.write_text('abacabadabacaba\n'*1600,encoding='utf-8')
    full=run(r,s,'full','--view-every','10000','--view-seconds','0','--checkpoint-seconds','0')
    run(r,s,'split','--limit','12345','--view-seconds','0','--checkpoint-seconds','0')
    resumed=run(r,s,'split','--resume','--view-every','7000','--view-seconds','0','--checkpoint-every','4000','--checkpoint-seconds','0')
    check(full,resumed)
    for key in ('episode','totals'):assert full['stream'][key]==resumed['stream'][key],key
    assert full['stream']['episode']['position']==25600
    assert full['stream']['totals']['queries']==25597
    print('PASS: 25,600 objects; stop/resume produces identical state, temporal history, ticks and metrics')
    s=r/'pairs.jsonl';s.write_text('[1,2]\n[2,3]\n[1,2]\n');t=r/'labels.txt';t.write_text('1\n2\n1\n')
    paired=run(r,s,'paired','--format','jsonl','--paired',str(t),'--paired-format','numeric','--max-witnesses','0')
    assert len(paired['instructions'][0]['symbols'])==2 and sum(paired['instructions'][0]['mass'])==3
    frozen=run(r,s,'frozen','--format','jsonl','--paired',str(t),'--paired-format','numeric','--policy','frozen','--from-state',str(r/'paired/state.json'))
    assert frozen['instructions']==paired['instructions'] and frozen['stream']['totals']['hits']==3
    print('PASS: paired vector input and frozen reuse')
    s=r/'unique.txt';s.write_text('abcdefg',encoding='utf-8')
    limited=run(r,s,'limited','--max-witnesses','2');unlimited=run(r,s,'unlimited','--max-witnesses','0')
    assert len(limited['instructions'][0]['symbols'])==2 and limited['stream']['totals']['capacity_misses']==3
    assert len(unlimited['instructions'][0]['symbols'])==5
    print('PASS: capacity restriction is explicit; zero disables it')
    c=ROOT/'curricula/student_01_all.json'
    if c.exists():
        educated=run(r,s,'educated','--curriculum',str(c),'--policy','capture')
        extended=run(r,s,'extended','--from-state',str(r/'educated/state.json'))
        assert len(educated['instructions'])==26 and extended['instructions'][:26]==educated['instructions']
        print('PASS: 26 educated objects preserved in a new sensory run')
    if shutil.which('ffmpeg'):
        path=r/'tone.wav';fs=16000
        with wave.open(str(path),'wb') as w:w.setparams((1,2,fs,0,'NONE',''));w.writeframes((15000*np.sin(2*np.pi*440*np.arange(fs)/fs)).astype('<i2').tobytes())
        for fmt in ('waveform','fft','logmel','cochlear'):
            x=list(audio_samples(path,fmt,fs,512,10,40,128));n=125 if fmt=='waveform' else 97;d=1 if fmt=='waveform' else 256 if fmt=='fft' else 40
            assert len(x)==n and len(x[0])==d
        a=run(r,path,'audio','--format','logmel');run(r,path,'audio-split','--format','logmel','--limit','31');b=run(r,path,'audio-split','--format','logmel','--resume');check(a,b)
        print('PASS: four audio encodings; resumed audio state equals uninterrupted state')
    else:print('SKIP: optional FFmpeg audio tests (FFmpeg not installed)')
