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
  ctx=b.new_context(viewport=dict(width=w,height=844),has_touch=True)
  p=ctx.new_page();ev=p.evaluate
  errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.route('https://**/*',lambda r:r.abort())
  p.set_default_timeout(14000)
  p.goto(url);p.wait_for_function("searchReady&&!document.querySelector('#boot')")
  ev("chooseBase('simple');true")
  ev("PlanEntry.health()");p.wait_for_selector('#health5 article')
  assert '規劃' in p.inner_text('#health5')
  ev("pop.close();reset();hide();true")
  p.click('#findAtlas')
  for term,k in [('大旗嶺 安老院','A/YL/302'),('Y/YL/19','Y/YL/19'),('大旗岭 护老院','A/YL/289'),('A/YL/263','A/YL/263')]:
   p.fill('#q',term);p.wait_for_timeout(350)
   p.wait_for_selector('#results [data-case="'+k+'"]')
   assert '主要發展清單 · 0' not in p.inner_text('#results')
  p.click('#results [data-case="A/YL/263"]')
  p.click('#follow44');ev('pop.close();library()')
  p.locator('#workspace button',has_text='規劃關注').first.click()
  p.wait_for_selector('#workspace [data-case="A/YL/263"]')
  assert p.locator('#workspace .rec44').count()==1
  assert ev("PlanEntry.follows()['A/YL/263']==='2021-02-05'")
  assert ev("(()=>{const backup=PlanEntry.follows();PlanEntry.restore({});PlanEntry.restore(backup);return Object.keys(PlanEntry.follows()).length===1})()")
  assert ev("data.filter(r=>PlanEntry.months(r)>=24).every(r=>stageName(r).includes('待'))")
  for name in ['朗天峰','錦上路站']:
   ev("pop.close();reset();hide();true");p.click('#findAtlas');p.fill('#q',name)
   p.get_by_text('項發展 · 查看摘要',exact=False).first.click()
   p.wait_for_function("$('near44')?.textContent.includes('地名線索')")
   print(w,name,p.inner_text('#near44'),ev("$('near44').getBoundingClientRect().bottom"))
   assert ev("$('near44').getBoundingClientRect().bottom < innerHeight")
   if w==390 and Path('../qa5').is_dir():p.screenshot(path='../qa5/'+name+'.png')
   before=ev('shown.length')
   if name=='朗天峰' and w==390:
    p.click('#share41')
    p.wait_for_function("$('caption41')?.value.includes('不含規劃地標')")
    assert '另有規劃地標' not in ev("$('caption41').value") and 'A/YL/263' not in ev("$('caption41').value")
    ev("District.summary();true")
    p.wait_for_selector('#near44')
   p.click('#near44');p.wait_for_selector('#clues5 h3')
   assert ev('shown.length')==before
   print(p.inner_text('#clues5')[:125])
   if name=='朗天峰':assert p.locator('#clues5 [data-name]').count()>=2
   if w==390 and Path('../qa5').is_dir():p.screenshot(path='../qa5/c'+name+'.png')
   ev('District.summary()');p.click('[data-radius="5000"]')
   assert ev("radiusM===5000")
   p.select_option('#time32','1')
   assert ev("pop.scrollWidth<=pop.clientWidth+2")
  ev("pop.close();reset();true")
  p.click('#impact5');p.wait_for_function("$('xpOn').checked&&$('eC').checked")
  ev("Deck.page(0);true");p.click('#future5');assert ev("!$('xpOn').checked&&!$('eC').checked")
  if w==390:
   ev("moreMenu()");p.click('#offline5')
   p.wait_for_function("!$('offline5').disabled",timeout=70000)
   print(p.inner_text('#offline5'))
   assert '已儲存' in p.inner_text('#offline5')
   ctx.set_offline(True)
   p.reload(wait_until='domcontentloaded')
   p.wait_for_function("searchReady&&!document.querySelector('#boot')")
   p.click('#findAtlas');p.fill('#q','A/YL/263');p.wait_for_selector('#results [data-case="A/YL/263"]')
   print('Offline PASS')
  assert not errors,errors
  print('PASS',w);ctx.close()
 b.close()
