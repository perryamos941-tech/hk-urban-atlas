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
  p.set_default_timeout(5500)
  p.on('pageerror',lambda e:errors.append(str(e)))
  req=[]
  p.on('request',lambda r:req.append(r.url))
  p.route('https://**/*',lambda r:r.abort())
  p.goto(url)
  p.wait_for_function("searchReady && !document.querySelector('#boot')",timeout=20000)
  assert not any('/rail' in x for x in req)
  p.evaluate("chooseBase('simple');tab(0);true")
  p.click('#railSwitch')
  p.wait_for_selector('#railSwitch[aria-checked=true]')
  p.click('#railBrowse')
  p.check('[data-rail=study]')
  print(w,p.inner_text('#railTotal'))
  p.locator('.railRow').filter(has_text='北環線主線').first.click()
  p.click('#railCard [data-rstop="0"]')
  assert '凹頭' in p.inner_text('#railCard')
  p.click('#railStar')
  p.click('#railShare')
  link=p.input_value('#railURL')
  assert link.endswith('#rail=nol.0')
  p.evaluate("pop.close()")
  p.click('#railAround')
  p.wait_for_function("!$('railOther').textContent.includes('正在')")
  print(p.inner_text('#railOther')[:80],errors)
  p.evaluate("pop.close()")
  p.click('#railAll')
  p.click('#railSaved')
  p.locator('.railRow').filter(has_text='凹頭').first.click()
  p.click('#railClose')
  p.click('#findAtlas')
  p.fill('#q','凹頭站')
  p.click('.railSearch button')
  p.wait_for_selector('#railAround')
  p.goto(link)
  p.reload()
  p.wait_for_selector('#railAround',timeout=15000)
  assert '凹頭' in p.inner_text('#railCard')
  assert p.evaluate("$('railCard').scrollWidth<=$('railCard').clientWidth+1")
  if w==390:p.screenshot(path='/tmp/railphone.png')
  assert not errors,errors
  print('PASS railway',w)
  p.close()
