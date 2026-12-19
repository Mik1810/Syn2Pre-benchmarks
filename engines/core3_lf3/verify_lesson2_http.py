import json, tempfile, subprocess, sys, socket, time
from pathlib import Path
from urllib.request import urlopen, Request
ROOT=Path(__file__).parent
with tempfile.TemporaryDirectory() as t:
 with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 base=f'http://127.0.0.1:{port}'
 p=subprocess.Popen([sys.executable,'lab.py','--state',str(Path(t)/'browser.json'),'--port',str(port)],cwd=ROOT,stdout=subprocess.DEVNULL)
 try:
  for _ in range(100):
   try:version=json.loads(urlopen(base+'/version',timeout=1).read());break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('Server did not start')
  assert 'human control terminal' in urlopen(base).read().decode().lower()
  def call(cmd):return json.loads(urlopen(Request(base+'/control',json.dumps({'line':cmd}).encode(),{'Content-Type':'application/json'})).read())['result']
  assert call(':new')=='Newborn created'
  assert call(':serial-learn education/history_A.txt')['witnesses_after']==16
  assert call(':serial-query ?N1?')['alternatives']==['0N1I']
  assert call(':serial-run 0NON')['stream']=='0N1O1N0'
  assert call(':compose lesson.serial lesson.serial lesson.two')['witnesses']==20
  assert call(':serial-learn education/history_B.txt')['witnesses_after']==29
  assert call(':serial-run 0NON')['status']=='ambiguous'
  print('PASS: browser /control, same live machine, raw education, masks, execution, composition and conflict.',version)
 finally:p.terminate();p.wait(timeout=10)
