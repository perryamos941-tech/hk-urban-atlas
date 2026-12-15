"""Phone and desktop acceptance for the planning records and landmarks."""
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
with sync_playwright()as pw:
 b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
 for w in (390,320,1360):
  p=b.new_page(viewport=dict(width=w,height=844),has_touch=True,service_workers='block')
  errors=[];calls=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('request',lambda r:calls.append(r.url)if '/planning.' in r.url else None)
  p.route('https://**/*',lambda r:r.abort())
  p.set_default_timeout(16000)
  ev=p.evaluate;p.goto(url);p.wait_for_function("searchReady&&!document.querySelector('#boot')")
  ev("chooseBase('simple');true")
  initial=ev('shown.length');assert not calls, calls
  print('boot',w,initial,errors)
  # A previously cached OSM snapshot may predate this extractor. Exercise the
  # same search index on a temporary isolated fixture in either case.
  assert ev("""()=>{
   const r=['明月製衣廠',22.3,114.1,'工廠地標','搜尋變體 明月衣廠'], q=norm('明月衣廠')
   gazette.push([r,norm(r[0]),norm(r[4])])
   try{return searchPlaces(q).includes(r)}
   finally{gazette.pop();exact32.delete(q)}
  }""")
  print('OSM factories / sample match',ev("[gazette.filter(([r])=>r[3]==='工廠地標').length,searchPlaces(norm('恆香餅廠')).filter(r=>r[3]==='工廠地標').length]"))
  p.click('#findAtlas');p.fill('#q','大旗嶺 安老院')
  p.wait_for_function("$('ps44')?.textContent.includes('4 宗')")
  p.click('#ps44')
  p.wait_for_selector('#workspace [data-case="A/YL/263"]')
  cases={'A/YL/263','A/YL/256','A/YL/302','A/YL/289'}
  assert set(ev("[...$('data44').querySelectorAll('[data-case]')].map(a=>a.dataset.case)"))==cases
  for query in ['安老院 大旗嶺','大旗岭 老人院','大旗嶺安老院','大旗嶺 RCHE']:
   p.fill('#query44',query);p.wait_for_timeout(300)
   assert set(ev("[...$('data44').querySelectorAll('[data-case]')].map(a=>a.dataset.case)"))==cases
  for k,mark,msg in [('A/YL/263','2021-02-05','安老'),('Y/YL/19','2025-01-10','部分同意')]:
   p.fill('#query44',k)
   p.wait_for_function("document.querySelectorAll('#data44 .rec44').length===1")
   p.click('#workspace [data-case="'+k+'"]')
   s=p.inner_text('#workspace')
   print(k,s[:60]);assert mark in s and msg in s
   assert ev("pop.scrollWidth<=pop.clientWidth+1")
   assert p.locator('.verify51 a').get_attribute('href')=='https://www.tpb.gov.hk/tc/application-search.html'
   ev("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async x=>window.copied51=x}})")
   p.click('#copy51');assert ev('window.copied51')==k
   ev("Object.defineProperty(navigator,'clipboard',{configurable:true,value:null})")
   p.click('#copy51');assert p.input_value('#msg51 input')==k
   p.click('#follow44');assert '取消' in p.inner_text('#follow44')
   assert not p.locator('#pin44').count() and '不計入附近發展總數' in s
   assert '改劃已核准' not in s and '2026-04-10' not in s
   p.click('#back44')
  p.fill('#query44','');p.select_option('#phase44','stars');p.wait_for_timeout(300)
  assert p.locator('#data44 .rec44').count()==2
  p.select_option('#phase44','')
  def count():return int(p.inner_text('#data44 h3').split()[0])
  total=count()
  p.select_option('#use44','小型屋宇');small=count();assert small>0
  p.select_option('#use44','excludeSmall');assert count()+small==total
  p.select_option('#use44','分層／私人住宅');assert count()>0
  p.select_option('#use44','')
  for a,b1 in [('recent','history'),('landmark','missing')]:
   p.select_option('#phase44',a);n=count()
   p.select_option('#phase44',b1);assert count()+n==total and n>0
  p.click('#data44 .rec44 >> nth=0')
  assert not p.locator('#pin44').count() and '不計入附近發展總數' in p.inner_text('#workspace')
  p.click('#back44');assert p.input_value('#phase44')=='missing'
  p.click('#oz44');p.fill('#query44','S/YL/29');p.wait_for_timeout(300);assert '核准圖' in p.inner_text('#data44')
  ev("pop.close();reset();tab(0);true")
  assert not ev('Plan44.active()');p.click('#planOn44');p.wait_for_function('Plan44.active()');p.click('#showAtlas')
  ev("map.setView([22.35,114.1],11,{animate:false});true")
  p.wait_for_selector('.zonePlan44')
  ev("reset();anchor=['朗天峰',22.437707,114.030117,'地點'];around(1000);District.summary();true")
  before=ev('shown.length')
  p.click('#near44');p.wait_for_selector('#clues5 h3')
  for name,k in [('大旗嶺','A/YL/263'),('十八鄉路','Y/YL/19')]:
   assert not p.locator('#workspace [data-case="'+k+'"]').count()
   assert '未核實申請位置' in p.inner_text('#clues5')
   p.click('#clues5 [data-name="'+name+'"]')
   p.wait_for_selector('#workspace [data-case="'+k+'"]')
   assert ev("shown.length")==before
   ev("District.summary();true")
   p.click('#near44');p.wait_for_selector('#clues5 h3')
  # A generic spatial landmark is still selectable.
  ev("Plan44.open()");p.wait_for_selector('#phase44')
  p.select_option('#phase44','landmark')
  p.locator('#data44 .rec44').first.click();p.click('#pin44')
  p.wait_for_selector('.pinPlan44')
  assert not errors,errors
  p.close();print('PASS planning',w)
 b.close()
