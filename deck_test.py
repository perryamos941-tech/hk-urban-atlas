"""Phone and desktop acceptance for the new layer controller and road sheets."""
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from pathlib import Path
import threading,shutil,json,statistics
from datetime import datetime
from collections import Counter
from shapely.geometry import shape,Point
# Use a compact active polygon from the snapshot for marker and hit tests.
data=json.loads(Path('dist/permits.json').read_bytes())
day=data['checked']
freq=Counter(r['id'] for r in data['groups'])
def fixture():
 for r in data['groups']:
  if r['title']!='COLD MILLING & RESURFACING WORKS' or freq[r['id']]!=1 or not r['start']<=day<=r['end']:continue
  x,y,e,n=r['bounds']
  if max(e-x,n-y)>.0011:continue
  point=Point((x+e)/2,(y+n)/2)
  part=json.loads(Path('dist/'+r['part']+'.json').read_bytes())
  for g in dict(part['items'])[r['key']]:
   geo=shape(g)
   if g['type']=='Polygon' and geo.distance(point)<.00012 and geo.area>0:
    q=geo.representative_point()
    return r,[q.y,q.x]
 raise AssertionError('No active single-ID resurfacing polygon in release')
row,centre=fixture()
pid=row['id']
marker='[data-permit="'+pid+'"]'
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
  p.clock.set_fixed_time(datetime.fromisoformat(day+'T12:00:00+08:00'))
  p.set_default_timeout(18000)
  p.on('pageerror',lambda e:errors.append(e.stack))
  p.route('https://**/*',lambda r:r.abort())
  p.goto(url);p.wait_for_selector('#boot',state='detached')
  ev=p.evaluate
  ev("c=>{chooseBase('simple');map.setView(c,18,{animate:false})}",centre)
  ms=ev("()=>{let t=performance.now();tab(0);$('cityGrid').getBoundingClientRect();return performance.now()-t}")
  for id in ['filter','filters30','maps30','filter']:
   p.click('#'+id)
   assert ev("$('form').scrollWidth<=$('form').clientWidth+1")
  assert ev('''()=>[...document.querySelectorAll('#cityGrid [data-deck] .count59')].reduce((sum,el)=>sum+(parseInt(el.textContent)||0),0)===shown.length''')
  assert not p.is_visible('[data-deck=xpOn] .count59')
  p.click('[data-deck=xpOn]')
  p.click('#showAtlas')
  p.wait_for_function("$('worksList').textContent.includes('目前畫面')")
  if not p.locator(marker).count():
   ev("id=>Works.locate(id)",pid)
   p.wait_for_selector('#workSheet');p.click('#close30')
  p.wait_for_selector(marker)
  print('marker',pid,w,centre)
  assert ev("""()=>{let a=[...$('workNames').children].map(b=>b.getBoundingClientRect());return a.every((r,i)=>a.slice(i+1).every(s=>r.right<=s.left||r.left>=s.right||r.bottom<=s.top||r.top>=s.bottom))}""")
  p.tap(marker)
  assert '路面刨鋪及重鋪' in p.inner_text('#workSheet')
  assert row['start'] in p.inner_text('#workSheet') and row['end'] in p.inner_text('#workSheet')
  assert ev("getComputedStyle($('workSheet').querySelector('header')).color!==getComputedStyle($('workSheet').querySelector('header')).backgroundColor")
  p.click('#size30');assert ev("$('workSheet').dataset.step==='2'")
  p.click('#size30');assert ev("$('workSheet').dataset.step==='0'")
  p.click('#size30');assert ev("$('workSheet').dataset.step==='1'")
  p.click('#fav30');p.click('#share30')
  link=p.input_value('#roadURL');assert link==url+'#work='+pid
  p.click('#workspace header button');p.click('#close30')
  ev("library()");p.click('#workspace button:text-is("道路收藏")');p.click('[data-saved="'+pid+'"]')
  p.wait_for_selector('#workSheet');p.click('#close30')
  p.goto(url+'?test=1#work='+pid);p.wait_for_selector('#workSheet')
  assert '已關注' in p.inner_text('#fav30')
  p.click('#close30')
  ev("c=>{chooseBase('simple');map.setView(c,18,{animate:false})}",centre)
  p.wait_for_selector(marker)
  # Tap within the 22px near-hit tolerance of an interior point.
  p.wait_for_function("!map._animatingZoom && !$('worksList').textContent.includes('正在核對')")
  xy=ev("c=>{let p=map.latLngToContainerPoint(c),b=$('map').getBoundingClientRect();return [p.x+b.left,p.y+b.top]}",centre)
  p.touchscreen.tap(xy[0]-13,xy[1])
  p.wait_for_function("!$('workSheet').hidden||$('workspace').open")
  if ev('pop.open'):p.locator('[data-xp]').filter(has_text=pid).first.click()
  assert pid in p.inner_text('#workSheet')
  p.click('#close30')
  times=ev("""async()=>{let a=[];tab(0);const b=document.querySelector('[data-deck="0"]')
   for(let i=0;i<100;i++){let t=performance.now();b.click();a.push(performance.now()-t);if(i%10===0)await new Promise(r=>setTimeout(r,10))}return a}""")
  assert len(times)==100
  print('PASS',w,'panel',round(ms,1),'ms, 100 layer changes median',round(statistics.median(times),1),'ms')
  assert not errors,errors
  p.close()
