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
import construction
from copy import deepcopy
d=json.load(open('dist/construction.json'))
construction.validate(d,d)
for field,value in [('licence',''),('date','2025-01-01'),('features',d['features'][:120]),('tpb',[]),('features',d['features']+[d['features'][0]])]:
 bad={**d,field:value}
 try:construction.validate(bad,d)
 except ValueError:continue
 raise AssertionError(field)
print('PASS snapshot integrity',len(d['features']))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
 for w in (390,320,1360):
  p=b.new_page(viewport=dict(width=w,height=844),has_touch=True,service_workers='block')
  errors=[];calls=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('request',lambda r:calls.append(r.url) if 'construction.json' in r.url else None)
  p.route('https://**/*',lambda r:r.abort())
  p.set_default_timeout(11000)
  ev=p.evaluate;p.goto(url);p.wait_for_function("searchReady&&!document.querySelector('#boot')")
  ev("chooseBase('simple');tab(0);true")
  assert not calls and not ev('Footprints.enabled()')
  initial=ev('shown.length')
  if w==320:
   p.route('**/construction.json*',lambda r:r.fulfill(body='{}'))
   p.click('#fpSwitch');p.wait_for_function("!Footprints.enabled()&&$('fpMeta').textContent.includes('重試')")
   assert ev('shown.length')==initial
   p.unroute('**/construction.json*')
  p.click('#fpSwitch');p.wait_for_function("document.querySelector('.fpPin')")
  print('loaded',w,ev("$('fpMeta').textContent"),len(calls))
  assert ev("$('form').scrollWidth<=$('form').clientWidth+1")
  p.select_option('#fpSelect','1');p.select_option('#fpSelect','0')
  p.click('#showAtlas')
  ev("map.setView([22.44,114.03],13,{animate:false});true")
  p.wait_for_timeout(450)
  ev("""()=>{const s=map.getSize();const a=Array.from(document.querySelectorAll('.fpPin'));const dis=x=>{const r=x.getBoundingClientRect();return Math.hypot(r.x-s.x/2,r.y-s.y/2)};a.sort((a,b)=>dis(a)-dis(b))[0].click()}""")
  p.wait_for_function('map.getZoom()>=15')
  p.wait_for_timeout(450)
  ev("""()=>{const rows=[];map.eachLayer(l=>{if(l instanceof L.Polygon && l.options.color==='#b7470b')rows.push(l)});const r=rows[0];if(!r)throw Error('polygon missing');map.setView(r.getCenter(),18,{animate:false})}""")
  p.wait_for_timeout(400)
  point=ev("""()=>{for(let y=190;y<650;y+=9)for(let x=30;x<innerWidth-30;x+=9){const el=document.elementFromPoint(x,y);if(el?.closest('.leaflet-footprints42-pane')&&el.tagName==='path')return [x,y]}}""")
  assert point,'No touchable footprint'
  p.touchscreen.tap(*point)
  p.wait_for_selector('.fpInfo')
  assert 'openstreetmap.org/' in p.locator('.fpInfo a').get_attribute('href')
  ev("map.closePopup();District.summary();true")
  assert ev("shown.length")==initial
  for k in ['獲批','施工','規劃']:
   p.click('[data-step="'+k+'"]');assert ev("$('class32').value")==k
   assert ev("parseInt($('sum32').querySelector('h3').textContent)")==int(p.locator('[data-step="'+k+'"]').text_content().split()[-1])
  ev("pop.close();reset();true")
  assert not ev('Footprints.enabled()') and not p.locator('.fpPin').count() and not errors,errors
  p.close();print('PASS controls, filters and isolation',w)
 b.close()
