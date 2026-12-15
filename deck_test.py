"""Phone and desktop acceptance for the new layer controller and road sheets."""
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from pathlib import Path
import threading,shutil,json,statistics
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory='dist'))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
 for w in (390,1360,320):
  errors=[]
  p=b.new_page(viewport=dict(width=w,height=844),has_touch=True,service_workers='block')
  p.set_default_timeout(10000)
  p.on('pageerror',lambda e:errors.append(e.stack))
  p.route('https://**/*',lambda r:r.abort())
  p.goto(url);p.wait_for_selector('#boot',state='detached')
  ev=p.evaluate
  ev("chooseBase('simple');map.setView([22.43707,114.02948],18,{animate:false});true")
  ms=ev("()=>{let t=performance.now();tab(0);$('cityGrid').getBoundingClientRect();return performance.now()-t}")
  for id in ['filter','filters30','maps30','filter']:
   p.click('#'+id)
   assert ev("$('form').scrollWidth<=$('form').clientWidth+1")
  p.click('[data-deck=xpOn]')
  p.click('#showAtlas')
  p.wait_for_function("$('worksList').textContent.includes('目前畫面')")
  if not p.locator('[data-permit="1370808"]').count():
   ev("Works.locate('1370808')")
   p.wait_for_selector('#workSheet');p.click('#close30')
  p.wait_for_selector('[data-permit="1370808"]')
  assert ev("""()=>{let a=[...$('workNames').children].map(b=>b.getBoundingClientRect());return a.every((r,i)=>a.slice(i+1).every(s=>r.right<=s.left||r.left>=s.right||r.bottom<=s.top||r.top>=s.bottom))}""")
  p.tap('[data-permit="1370808"]')
  assert '路面刨鋪及重鋪' in p.inner_text('#workSheet')
  assert '2026-12-28' in p.inner_text('#workSheet')
  assert ev("getComputedStyle($('workSheet').querySelector('header')).color!==getComputedStyle($('workSheet').querySelector('header')).backgroundColor")
  p.click('#size30');assert ev("$('workSheet').dataset.step==='2'")
  p.click('#size30');assert ev("$('workSheet').dataset.step==='0'")
  p.click('#size30');p.click('#fav30');p.click('#share30')
  link=p.input_value('#roadURL');assert link==url+'#work=1370808'
  p.click('#workspace header button');p.click('#close30')
  ev("library()");p.click('#workspace button:text-is("道路收藏")');p.click('[data-saved="1370808"]')
  p.wait_for_selector('#workSheet');p.click('#close30')
  p.goto(url+'?test=1#work=1370808');p.wait_for_selector('#workSheet')
  assert '已關注' in p.inner_text('#fav30')
  p.click('#close30')
  ev("chooseBase('simple');map.setView([22.43707,114.02948],18,{animate:false});true")
  p.wait_for_selector('[data-permit="1370808"]')
  # Hit either inside the narrow polygon or beside its left edge.
  p.wait_for_timeout(220)
  xy=ev("()=>{let p=map.latLngToContainerPoint([22.43708,114.02953]),b=$('map').getBoundingClientRect();return [p.x+b.left,p.y+b.top]}")
  p.touchscreen.tap(xy[0]-13,xy[1])
  p.wait_for_function("!$('workSheet').hidden||$('workspace').open")
  if ev('pop.open'):p.locator('[data-xp]').filter(has_text='1370808').first.click()
  assert '1370808' in p.inner_text('#workSheet')
  p.click('#close30')
  times=ev("""async()=>{let a=[];tab(0);const b=document.querySelector('[data-deck="0"]')
   for(let i=0;i<100;i++){let t=performance.now();b.click();a.push(performance.now()-t);if(i%10===0)await new Promise(r=>setTimeout(r,10))}return a}""")
  assert len(times)==100
  print('PASS',w,'panel',round(ms,1),'ms, 100 layer changes median',round(statistics.median(times),1),'ms')
  assert not errors,errors
  p.close()
