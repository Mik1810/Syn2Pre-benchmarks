"""Optional browser smoke test with Playwright + installed Chromium, not a runtime dependency."""
import os,sys,subprocess,tempfile,time,socket
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as t:
 with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 base=f'http://127.0.0.1:{port}';p=subprocess.Popen([sys.executable,'syn2lab.py','--state',str(Path(t)/'browser.json'),'--port',str(port)],cwd=ROOT,stdout=subprocess.DEVNULL,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'})
 try:
  for _ in range(100):
   try:urlopen(base+'/status',timeout=1).close();break
   except OSError:time.sleep(.05)
  with sync_playwright() as pw:
   b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1360,'height':940});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(base+'/advanced');page.wait_for_function("document.querySelector('#online').textContent.startsWith('Local')")
   page.locator('#name').fill('browser');page.locator('#input').fill(':new?\n:new?\n:new?\n');page.locator('#run').click();page.wait_for_function("document.querySelector('#online').textContent.includes('finished')",timeout=15000)
   assert int(page.locator('#b1').inner_text())>0 and int(page.locator('#b2').inner_text())>0
   page.locator('#input').fill(':new');page.locator('#predict').click();page.wait_for_function("document.querySelector('#output').textContent.includes('text_alternatives: [?]')")
   page.locator('#commands').fill(':dyad-status\n:objects');page.locator('#execute').click();page.wait_for_function("document.querySelector('#output').textContent.includes('status: completed')")
   page.locator('#scriptFile').set_input_files({'name':'inspect.syn','mimeType':'text/plain','buffer':b':inspect dyad.browser.B1\n:inspect dyad.browser.B2'});page.wait_for_function("document.querySelector('#commands').value.includes('dyad.browser.B2')")
   page.locator('#execute').click();page.wait_for_function("document.querySelector('#output').textContent.includes('dyad.browser.B2')")
   page.locator('#architecture').select_option('synpre');page.wait_for_function("document.querySelector('#architecture').value==='synpre' && !document.querySelector('#execute').disabled")
   page.locator('#architecture').select_option('syn2pre');page.wait_for_function("document.querySelector('#architecture').value==='syn2pre' && !document.querySelector('#execute').disabled")
   page.goto(base+'/lab');page.wait_for_selector('#rawPanel');page.wait_for_timeout(800);assert not errors,errors
   b.close();print('PASS: Chromium browser: real stream presentation, literal text probe, multiline execution, script-file chooser, architecture switching and full dashboard.')
 finally:p.terminate();p.wait(timeout=20)
