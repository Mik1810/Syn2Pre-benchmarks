#!/usr/bin/env python3
"""Read-only viewer for a stream runner. It never imports or controls the machine."""
import argparse,json
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

HTML='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SynPre · Stream observer</title><style>
:root{color-scheme:light dark;font:16px system-ui}body{max-width:950px;margin:40px auto;padding:0 20px}h1{font-size:26px;margin:0}p{color:GrayText}section{border:1px solid GrayText;border-radius:12px;padding:18px;margin:16px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:18px}label{color:GrayText;font-size:13px;display:block}.num{font-size:26px;font-variant-numeric:tabular-nums}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:420px;overflow:auto;font-size:13px}h2{font-size:17px;margin:0 0 14px}small{color:GrayText}.row{display:flex;align-items:center;justify-content:space-between;gap:12px}button{padding:7px 12px;border-radius:6px;cursor:pointer}select{padding:5px}#state{font-weight:bold}
</style><body><h1>SynPre / Stream observer</h1><p>Read-only snapshots. The machine runs independently of this page.</p><div class="row"><div><span id="state">Waiting for a run</span> <small id="updated"></small></div><div><label for="poll" style="display:inline">Poll every </label><select id="poll"><option value="2">2 s</option><option value="5" selected>5 s</option><option value="15">15 s</option><option value="60">60 s</option><option value="0">Paused</option></select> <button id="refresh">Refresh</button></div></div><section class="grid" id="numbers"></section><section><h2>Latest sampled present</h2><pre id="present">No snapshot</pre></section><section><h2>Cumulative measurements</h2><pre id="metrics"></pre></section><section><h2>Run configuration and recent sampled events</h2><pre id="details"></pre></section><script>
const $=x=>document.getElementById(x);let last=null;const fmt=x=>typeof x==='number'?x.toLocaleString():x??'—';const show=x=>JSON.stringify(x,null,2);function draw(d){last=d;$('state').textContent=d.status+(d.error?' · '+d.error:'');$('updated').textContent='· snapshot '+Math.round(Math.max(0,Date.now()/1000-d.updated_at))+' s ago';let items=[['Presented',d.position],['Stored witnesses',d.witnesses],['Core ticks',d.ticks],['Samples / s',d.session_rate],['Checkpoint position',d.checkpoint_position],['Uncheckpointed',d.position-d.checkpoint_position],['Objects',d.objects],['Elapsed (s)',d.elapsed_seconds]];$('numbers').replaceChildren();for(let [k,v] of items){let b=document.createElement('div'),l=document.createElement('label'),n=document.createElement('div');l.textContent=k;n.textContent=fmt(v);n.className='num';b.append(l,n);$('numbers').append(b)}$('present').textContent=show(d.activity);$('metrics').textContent=show({...d.metrics,hit_rate:d.metrics.queries?d.metrics.hits/d.metrics.queries:null,audit:d.audit});$('details').textContent=show({config:d.config,trace:d.trace})}let timer,busy=false;async function refresh(){if(busy)return;busy=true;try{let r=await fetch('/progress',{cache:'no-store'});if(!r.ok)throw Error('Waiting for progress.json');draw(await r.json())}catch(e){$('state').textContent=e.message; if(last)$('updated').textContent='· last displayed snapshot may be stale'}finally{busy=false}}function schedule(){clearInterval(timer);let n=+$('poll').value;if(n)timer=setInterval(refresh,n*1000)}$('poll').onchange=schedule;$('refresh').onclick=refresh;refresh();schedule();</script></body></html>'''

def serve(run,port):
    p=Path(run).resolve()/'progress.json'
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):pass
        def do_GET(self):
            if self.headers.get('Host') not in (f'127.0.0.1:{port}',f'localhost:{port}'):
                self.send_error(403);return
            if self.path=='/':data=HTML.encode();typ='text/html; charset=utf-8';status=200
            elif self.path=='/progress':
                typ='application/json';status=200
                try:data=p.read_bytes();json.loads(data)
                except (OSError,ValueError):data=b'{"error":"No snapshot yet"}';status=404
            else:data=b'Not found';typ='text/plain';status=404
            self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    with ThreadingHTTPServer(('127.0.0.1',port),Handler) as server:
        print(f'Read-only stream viewer: http://127.0.0.1:{port} · {p}',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run_dir');p.add_argument('--port',type=int,default=8774);a=p.parse_args();serve(a.run_dir,a.port)
