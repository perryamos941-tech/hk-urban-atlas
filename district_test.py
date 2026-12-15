"""Phone and desktop acceptance for the railway cards, bookmarks and nearby works."""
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
 for w in (390,320,360,412,480,768,1024,1360,1920):
  errors=[]
  p=b.new_page(viewport=dict(width=w,height=844),has_touch=True,service_workers='block')
  p.set_default_timeout(12000)
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.route('https://**/*',lambda r:r.abort())
  p.goto(url)
  p.wait_for_function("searchReady&&!document.querySelector('#boot')")
  ev=p.evaluate
  ev("chooseBase('simple')")
  p.click('#findAtlas')
  if w==390:
   for t in ('朗天峰','HAVA','北環線','小蠔灣站','凹頭站','鐵路','洪水橋站','商場'):
    p.fill('#q',t)
    results=p.inner_text('#results')
    assert '未找到項目' not in results and '找不到相符地點' not in results and '站 · 洪水橋站' not in results,(t,results[:120])
    if t=='北環線':assert '北環線主線' in p.locator('.railSearch button').first.inner_text()
   p.fill('#q','掘路')
   p.wait_for_selector('#results .drow')
   print('Permit',p.locator('#results .drow').first.inner_text()[:80])
   p.fill('#q','GW-RN1429-26')
   p.wait_for_selector('#results h3:text("噪音許可證")')
  p.fill('#q','HAVA')
  count=int(p.locator('.nearCount').first.inner_text().split()[3])
  p.locator('.nearCount').first.click()
  p.wait_for_selector('#district32')
  assert count==ev("shown.length")==int(p.locator('.dnums b').first.inner_text())>0
  assert ev("pop.scrollWidth<=pop.clientWidth+1")
  if w in (390,320):p.screenshot(path=f'/tmp/d{w}.png')
  if w==390:
   for t in ['3','5','10','known','unknown','7d','30d','']:
    p.select_option('#time32',t)
    print('Timeline',t,p.inner_text('#sum32 h3'))
   p.click('#works32')
   p.wait_for_selector('#local32 h3')
   assert '資料暫缺' not in p.inner_text('#local32')
   p.screenshot(path='/tmp/local32.png')
   p.click('#back32')
   p.click('#watch32')
   assert ev("$('wR').value==='1000'")
   p.evaluate("pop.close();District.summary()")
  p.click('#workspace header button')
  p.click('#areaList')
  assert ev("shown.length===matches.length&&shown.length>0")
  p.click('#summary32')
  p.locator('#sum32 .drow').first.click()
  p.wait_for_selector('#detail')
  assert not errors,errors
  print('PASS district',w,count)
  p.close()
