from playwright.sync_api import sync_playwright
import threading,shutil,gzip,time
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory='dist',**kw)
 def log_message(self,*a):pass
 def do_GET(self):
  f=self.translate_path(self.path)
  if f.endswith('/'):f+='index.html'
  try:b=gzip.compress(open(f,'rb').read(),5)
  except OSError:return self.send_error(404)
  self.send_response(200);self.send_header('Content-Type',self.guess_type(f));self.send_header('Content-Encoding','gzip');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
s=ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=s.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(s.server_port)+'/'
with sync_playwright() as pw:
 import os,statistics
 b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
 results=[]
 for mode in ['survey','vector','hybrid']:
  ts=[]
  for i in range(int(os.getenv('TRIALS',30))):
   c=b.new_context(viewport={'width':390,'height':844},has_touch=True,service_workers='block')
   c.add_init_script("localStorage.setItem('atlas.basemap','"+mode+"')")
   p=c.new_page()
   p.route('https://**/*',lambda r:r.abort())
   cd=c.new_cdp_session(p);cd.send('Network.enable')
   cd.send('Network.emulateNetworkConditions',dict(offline=False,latency=70,downloadThroughput=1250000,uploadThroughput=500000))
   cd.send('Emulation.setCPUThrottlingRate',dict(rate=4))
   p.goto(url,wait_until='domcontentloaded')
   p.wait_for_function("performance.getEntriesByName('atlas-ready').length && shown.length && map.getSize().x>0")
   ts.append(p.evaluate("performance.getEntriesByName('atlas-ready')[0].startTime"))
   assert p.evaluate('modeMap')==mode
   c.close()
   if i%5==0:print(mode,i,ts[-1],flush=True)
  med=statistics.median(ts);p95=sorted(ts)[int(.95*len(ts)+.999)-1]
  print(mode,'cold local base + interactive, external tiles excluded',len(ts),med,p95,flush=True)
  results.append(med<=1500 and p95<=3000)
 assert all(results)
