"""Additional direct-controller tests for paired/audio protocols and publication timing."""
import tempfile, time, json, shutil, wave, struct
from pathlib import Path
from lab import Lab
from unified_lab import Controller
with tempfile.TemporaryDirectory() as td:
    r=Path(td); a=r/'a.jsonl';b=r/'b.txt';a.write_text('[1,2]\n[2,3]\n[1,2]\n');b.write_text('1\n2\n1\n')
    l=Lab(r/'state.json');c=Controller(l)
    d=dict(input=str(a),format='jsonl',paired=str(b),paired_format='numeric',name='pairs',policy='learn',view_seconds=0,checkpoint_seconds=0)
    c.configure(d);c.worker.join(10);assert c.phase=='finished' and c.position()==3
    before=l.o.instructions['pairs'].dump();d['policy']='frozen';c.configure(d);c.worker.join(10);assert c.phase=='finished' and c.totals['hits']==3 and l.o.instructions['pairs'].dump()==before
    print('PASS: unified paired input and frozen reuse')
    if shutil.which('ffmpeg'):
        f=r/'tone.wav'
        with wave.open(str(f),'wb') as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(struct.pack('<16000h',*([100,-100]*8000)))
        for fmt in ('waveform','fft','logmel','cochlear'):
            c.configure(dict(input=str(f),format=fmt,name=fmt,policy='learn'));c.worker.join(10);assert c.phase=='finished' and c.position()>0,(fmt,c.info())
        print('PASS: four unified audio representations')
    a=r/'long.txt';a.write_text('abacabadabacaba\n'*2500)
    c.configure(dict(input=str(a),name='long',format='text',view_seconds=.05,checkpoint_seconds=.1));time.sleep(.35)
    s=c.status();assert s['background']['position']>0 and s['background']['checkpoint_position']>0
    c.stop();assert c.position()==c.cpos
    print('PASS: independent periodic observation and checkpoint; stop at sample boundary')
