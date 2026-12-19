"""Local-only browser console. One OS instance, persistent checkpoints."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json,argparse
from pathlib import Path
from console import dispatch
from synpre import BipolarOS

PAGE='''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SynPre 2.0</title><style>
body{font:16px system-ui;color:#17252e;background:#f4f6f7;max-width:1100px;margin:32px auto;padding:0 20px}h1{font-size:30px;margin-bottom:5px}h2{font-size:18px}p{line-height:1.55}.fields{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}.field{border:1px solid #9db8ce;background:#e8f0f7;border-radius:12px;padding:20px;text-align:center}.field:nth-child(2){background:#e2f2eb;border-color:#70a68f}.section{background:white;border:1px solid #d5dfe3;border-radius:12px;padding:18px;margin:16px 0}textarea{width:100%;box-sizing:border-box;font:14px monospace;padding:12px;min-height:110px;border:1px solid #b5c3cb;border-radius:8px}button{background:#176b80;color:white;border:0;border-radius:7px;padding:10px 14px;margin:4px;cursor:pointer}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:460px;overflow:auto;background:#f4f6f7;padding:12px;border-radius:8px}.muted{color:#536675;font-size:14px}</style>
<h1>SynPre 2.0</h1><p class="muted">Bipolar instructions · Three fields · Developmental OS</p><div class="fields"><div class="field"><b>R⁻</b><p>Observation / constraints</p></div><div class="field"><b>B</b><p>Digital witnesses / mediation</p></div><div class="field"><b>R⁺</b><p>Action / constraints</p></div></div><section class="section"><h2>Live instruction console</h2><p>Enter a JSON request or an external colon command. A null coordinate is unconstrained.</p><textarea id="cmd">:status</textarea><button onclick="run()">Execute</button><button onclick="sample(':load curricula/composition.json')">Composition school</button><button onclick="sample(':status')">Inspect OS</button><button onclick="sample(':save browser_state.json')">Save</button><pre id="out">Ready.</pre></section><section class="section"><h2>Current instruction set</h2><pre id="state"></pre></section><script>
const cmd=document.getElementById('cmd'),out=document.getElementById('out'),state=document.getElementById('state');async function refresh(){let r=await fetch('/status');state.textContent=JSON.stringify(await r.json(),null,2)}async function run(){out.textContent='Executing…';try{let r=await fetch('/execute',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({line:cmd.value.trim()})});out.textContent=JSON.stringify(await r.json(),null,2);await refresh()}catch(e){out.textContent=String(e)}}function sample(x){cmd.value=x;run()}refresh();</script>'''

def serve(o,path,port):
 class Handler(BaseHTTPRequestHandler):
  def reply(self,obj,status=200,html=False):
   body=(obj if html else json.dumps(obj,allow_nan=False)).encode();self.send_response(status);self.send_header('Content-Type','text/html; charset=utf-8' if html else 'application/json');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
  def do_GET(self):
   if self.path=='/':self.reply(PAGE,html=True)
   elif self.path=='/status':self.reply(o.status())
   else:self.reply({'error':'not found'},404)
  def do_POST(self):
   if self.path!='/execute':self.reply({'error':'not found'},404);return
   # Prevent cross-origin browser requests to local file operations.
   origin=self.headers.get('Origin');host=self.headers.get('Host');
   if origin and origin!=f'http://{host}':self.reply({'error':'origin rejected'},403);return
   try:
    n=int(self.headers.get('Content-Length','0'))
    if n>2_000_000:raise ValueError('request too large')
    line=json.loads(self.rfile.read(n))['line'];result=dispatch(o,line);o.save(path);self.reply({'result':result})
   except Exception as e:self.reply({'error':str(e)},400)
 http=HTTPServer(('127.0.0.1',port),Handler);print(f'SynPre 2.0 at http://127.0.0.1:{port}',flush=True)
 try:http.serve_forever()
 except KeyboardInterrupt:pass
 finally:o.save(path);http.server_close()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8772);p.add_argument('--state',default='browser_state.json');a=p.parse_args();o=BipolarOS.load(a.state) if Path(a.state).exists() else BipolarOS();serve(o,a.state,a.port)
