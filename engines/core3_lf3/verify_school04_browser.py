"""Optional Playwright test of the simple UI, using actual local HTTP backend."""
import os, sys, socket, subprocess, tempfile, time, shutil
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as td:
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    proc=subprocess.Popen([sys.executable,'syn2lab.py','--port',str(port),'--state',str(Path(td)/'state.json')],env=dict(os.environ,OPENBLAS_NUM_THREADS='1'),stdout=subprocess.DEVNULL)
    try:
        base='http://127.0.0.1:'+str(port)
        for _ in range(100):
            try:urlopen(base+'/status',timeout=1).close();break
            except OSError:time.sleep(.05)
        with sync_playwright() as p:
            opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
            if shutil.which('chromium'):opts['executable_path']=shutil.which('chromium')
            browser=p.chromium.launch(**opts);page=browser.new_page(viewport={'width':1100,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            def bridge(source,path,body=None):
                try:
                    req=Request(base+path,data=None if body is None else body.encode(),headers={'Content-Type':'application/json'} if body is not None else {})
                    with urlopen(req,timeout=30) as f:return {'status':f.status,'text':f.read().decode()}
                except HTTPError as e:return {'status':e.code,'text':e.read().decode()}
            page.expose_binding('schoolFetch',bridge)
            html=urlopen(base).read().decode();override="<script>window.fetch=async (path,opts={})=>{let r=await window.schoolFetch(path,opts.body??null);return new Response(r.text,{status:r.status,headers:{'Content-Type':'application/json'}})}</script>"
            page.set_content(html.replace('<script>',override+'<script>',1));page.wait_for_function("document.querySelector('#tree button') !== null")
            page.locator('#input').fill(':educate classifier\n5.1 3.5 1.4 0.2 setosa\n7 3.2 4.7 1.4 versicolor\n5 NaN 1.5 0.2 ?');page.locator('#run').click();page.wait_for_function("document.querySelector('#state').textContent.includes('2 witnesses')")
            assert 'setosa' in page.locator('#transcript').inner_text(); assert not errors,errors
            page.locator('summary').click();page.locator('#tree button').first.click();assert page.locator('#input').input_value().strip();assert '2 witnesses' in page.locator('#state').inner_text()
            if os.environ.get('SCHOOL_SCREENSHOT'):page.screenshot(path=os.environ['SCHOOL_SCREENSHOT'],full_page=True)
            browser.close();print('PASS: simple Chromium interface, real HTTP bridge, multiline education and completion, tree loads without execution, no JS errors')
    finally:proc.terminate();proc.wait(timeout=10)
