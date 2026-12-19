import subprocess, sys, os, time, socket, tempfile
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as td:
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    proc=subprocess.Popen([sys.executable,'syn2lab.py','--port',str(port),'--state',str(Path(td)/'state.json')],env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1'),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    try:
        base='http://127.0.0.1:'+str(port)
        for _ in range(100):
            try:urlopen(base+'/status',timeout=1).close();break
            except OSError:time.sleep(.05)
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--no-proxy-server'])
            page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            def bridge(source,path,body=None):
                try:
                    req=Request(base+path,data=None if body is None else body.encode(),headers={'Content-Type':'application/json'} if body is not None else {})
                    with urlopen(req,timeout=30) as f:return {'status':f.status,'text':f.read().decode()}
                except HTTPError as e:return {'status':e.code,'text':e.read().decode()}
            page.expose_binding('schoolFetch',bridge)
            html=Path('syn2pre.html').read_text();override="<script>window.fetch=async (path,opts={})=>{let r=await window.schoolFetch(path,opts.body??null);return new Response(r.text,{status:r.status,headers:{'Content-Type':'application/json'}})}</script>"
            page.set_content(html.replace('<script>',override+'<script>',1),wait_until='domcontentloaded',timeout=10000)
            page.get_by_text('Experimentation tree · choose a branch').wait_for(timeout=5000)
            page.locator('[data-school="planner"]').click();page.locator('#execute').click();page.wait_for_function("document.getElementById('output').textContent.includes('school.planner')",timeout=15000)
            page.locator('#converge').click();page.wait_for_function("document.getElementById('output').textContent.includes('converged: true')",timeout=15000)
            page.locator('#schoolPath').click();page.locator('#execute').click();page.locator('#schoolVisual svg').wait_for(timeout=15000)
            page.screenshot(path='/tmp/school_console.png',full_page=True)
            page.locator('[data-school="digits"]').click();page.locator('#execute').click();page.locator('#schoolVisual .digit').wait_for(timeout=20000)
            assert page.locator('#schoolVisual .pixel').count()==64
            page.set_content(Path('school/guide.html').read_text(),wait_until='domcontentloaded');page.get_by_text('Reference benchmark · three seeds').wait_for(timeout=5000);page.screenshot(path='/tmp/school_guide.png',full_page=True)
            assert not errors,errors
            print('PASS: rendered Chromium console with fetch bridged to actual local HTTP server; planner path, digit mask and guide; no JS errors')
            browser.close()
    finally:proc.terminate();proc.communicate(timeout=10)
