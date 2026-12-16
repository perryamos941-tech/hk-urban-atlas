"""App release identity at boot, menus and offline after previous shell replacement."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import json,hashlib,threading,shutil
from playwright.sync_api import sync_playwright
from version53 import VERSION,verify_version,check_panel,check_references
from smoke54 import check_clues
from smoke55 import check_offline_card
root=Path('dist')
release=json.loads((root/'release.json').read_bytes())
assert release['version']==VERSION
html=(root/'index.html').read_text()
core=(root/'atlas.js').read_text()
menu=(root/'plus.js').read_text()
verify_version(html,core,menu)
for file in ('index.html','atlas.js','plus.js','offline5.js'):
 h=hashlib.sha256((root/file).read_bytes()).hexdigest()
 assert release['files'][file]==h
 if file!='offline5.js':
  assert h in (root/'offline5.js').read_text()
  if file.endswith('.js'):assert h in html
for broken in [(html.replace(VERSION,'V9.9.9',1),core,menu),(html,core,menu+"<p>V9.9.9</p>")]:
 try:verify_version(*broken)
 except AssertionError:pass
 else:raise AssertionError('unnoticed version mismatch')

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
 for w in (320,390,1360):
  ctx=b.new_context(viewport=dict(width=w,height=844),has_touch=True)
  p=ctx.new_page();errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.route('https://**/*',lambda r:r.abort())
  p.set_default_timeout(14000)
  p.goto(url);p.wait_for_function("searchReady&&!document.querySelector('#boot')")
  p.evaluate("chooseBase('simple');true")
  check_panel(p)
  if w==320:check_references(p)
  if w==390:
   old='atlas5:'+url+'0'*64
   p.evaluate("""async k=>{
    await (await caches.open(k)).put('index.html',new Response('stale version'))
    await caches.open('keep-independent-cache')
    localStorage.setItem('preserve-test','ok')
    moreMenu()
   }""",old)
   p.click('#offline5')
   p.wait_for_function("!$('offline5').disabled",timeout=70000)
   assert '已儲存' in p.inner_text('#offline5')
   keys=p.evaluate('caches.keys()')
   assert old not in keys and 'atlas5:'+url+release['files']['index.html'] in keys
   assert 'keep-independent-cache' in keys
   ctx.set_offline(True)
   p.reload(wait_until='domcontentloaded')
   p.wait_for_function("searchReady&&!document.querySelector('#boot')")
   assert p.evaluate("localStorage.getItem('preserve-test')==='ok'")
   check_panel(p)
   check_references(p)
   check_clues(p)
   check_offline_card(p)
   print('PASS versioned offline snapshot, previous shell removed and local preferences preserved')
  assert not errors,errors
  print('PASS versions',w,VERSION)
  ctx.close()
 b.close()
server.shutdown();server.server_close()
