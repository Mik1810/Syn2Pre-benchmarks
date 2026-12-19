"""Capture the real observer using its Python backend via Playwright routing (no network needed)."""
from live import run,mixed,ROOT
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse,parse_qs
import json,sys
from pathlib import Path
out=Path(sys.argv[1] if len(sys.argv)>1 else 'lecture/screens');out.mkdir(parents=True,exist_ok=True)
results={}
def route(url):
 p=urlparse(url);q=parse_qs(p.query)
 if p.path=='/run':k=q['part'][0];d=run(int(k));results[k]=d
 elif p.path=='/mixed':k=q['stage'][0];d=mixed(int(k));results['stage'+k]=d
 else:raise ValueError(url)
 return d
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1280,'height':900},device_scale_factor=1);page.expose_function('nativeRequest',route);page.set_content('<script>window.fetch=async url=>({ok:true,json:async()=>await window.nativeRequest(url)})</script>'+ (ROOT/'lecture/live.html').read_text())
 for i in range(1,5):
  page.evaluate(f'set({i})');page.locator('#run').click();page.locator('.panel').first.wait_for(timeout=60000);page.screenshot(path=str(out/f'part{i}.png'));print(i,page.locator('#out').inner_text()[:250]);
  if i in (3,4):
   page.evaluate('detail()');page.screenshot(path=str(out/f'part{i}_detail.png'),full_page=True);page.locator('.layout').screenshot(path=str(out/f'part{i}_detail_panels.png'));page.evaluate('render(latest)')
  if i==2:
   page.evaluate('reveal(0)');page.wait_for_function("document.querySelector('#stage')?.textContent==='0 / 5'");page.screenshot(path=str(out/'part2_empty.png'))
 b.close()
(out/'results.json').write_text(json.dumps(results,indent=2))
