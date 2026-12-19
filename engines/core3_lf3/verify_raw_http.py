"""Real server API integration; all learning and queries use the live machine."""
import json, tempfile, subprocess, sys, socket, time
from pathlib import Path
from urllib.request import urlopen, Request
ROOT=Path(__file__).parent
with tempfile.TemporaryDirectory() as t:
 with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 base=f'http://127.0.0.1:{port}';p=subprocess.Popen([sys.executable,'lab.py','--state',str(Path(t)/'browser.json'),'--port',str(port)],cwd=ROOT,stdout=subprocess.DEVNULL)
 try:
  for _ in range(100):
   try:version=json.loads(urlopen(base+'/version',timeout=1).read());break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('Server did not start')
  assert 'id="rawPanel"' in urlopen(base).read().decode()
  def api(path,data):return json.loads(urlopen(Request(base+path,json.dumps(data).encode(),{'Content-Type':'application/json'})).read())['result']
  def cmd(line):return api('/control',{'line':line})
  def raw(mode,name,text,width=4):return api('/raw-stream',dict(mode=mode,name=name,text=text,width=width))
  assert cmd(':new')=='Newborn created';assert 'Raw stream' in cmd(':help')
  r=raw('learn','raw.delay4',(ROOT/'raw_education/history.txt').read_bytes().decode());assert r['witnesses_after']==208
  cmd(':load raw_education/develop.json')
  assert not raw('check','raw.observed','the cat runs.\n')['all_supported']
  assert raw('check','raw.syntax','the cat runs.\n')['all_supported']
  assert not raw('check','raw.syntax','the cat run.\n')['all_supported']
  assert raw('next','raw.syntax','cat ')['distinct_realizations']==6
  assert cmd(':raw-mask raw.syntax "cat ...." 4,5,6,7')['distinct_realizations']==6
  raw('learn','literal', 'a?b!a?b!\n',2);assert cmd(':raw-mask literal "a?b!" -')['support']
  # Colon is ordinary sensory data as well.
  raw('learn','colon',':new:new:new\n',2);assert cmd(':raw-mask colon ":new" -')['support'];assert any(x['name']=='raw.syntax' for x in cmd(':objects'))
  checkpoint=Path(t)/'raw_verified.json';cmd(f':save "{checkpoint}"');assert cmd(f':restore "{checkpoint}"')=='Restored '+str(checkpoint);assert raw('check','raw.syntax','the cat runs.')['all_supported']
  print('PASS: actual /control and /raw-stream API; native curriculum, literal ?, literal :new, whitespace, checkpoint, and exact support.',version)
 finally:
  p.terminate();p.wait(timeout=10)
