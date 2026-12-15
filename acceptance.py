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
 b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
 for w in [390,1360]:
  errors=[]
  c=b.new_context(viewport={'width':w,'height':844},permissions=['geolocation'],geolocation={'latitude':22.437707,'longitude':114.030117,'accuracy':12},has_touch=w==390)
  t=c.new_page();ev=t.evaluate;t.set_default_timeout(12000)
  t.on('pageerror',lambda e:(print('JS ERROR',e.stack),errors.append(e)))
  t.on('console',lambda x:print('Console',x.text[:180]) if x.type=='error' else None)
  t.route('https://**/*',lambda r:r.abort())
  if w==390:
   cd=c.new_cdp_session(t);cd.send('Network.enable')
   cd.send('Network.emulateNetworkConditions',dict(offline=False,latency=60,downloadThroughput=1250000,uploadThroughput=500000))
  def ready():
   t.wait_for_selector('#boot',state='detached')
   assert ev("performance.getEntriesByName('atlas-ready')[0].startTime")<2500
   print('READY',w,ev("performance.getEntriesByName('atlas-ready')[0].startTime"),ev('shown.length'))
  t.goto(url);ready()
  ev("""async()=>{const c=await caches.open('atlas-data-23'); await c.put(rootURL+'cnp.json?v='+assets.cnp,new Response('{"rows":[]}'));await c.put(rootURL+'start.json?v='+assets.start,new Response('invalid'))}""")
  assert ev("shown.length===data.filter(r=>!['done','withdrawn','stale'].includes(r.phase)).length")
  t.wait_for_function('searchReady')
  assert ev("gazette.length>60000")
  print('Search ms',ev("()=>{let a=performance.now();searchPlaces(norm('朗天峰'));return performance.now()-a}"))
  ev("chooseBase('simple')")
  assert not t.is_visible('#side') and t.is_visible('#findAtlas')
  t.click('#findAtlas')
  total=ev('shown.length')
  for label in ['房屋','交通','民生','安老','規劃','全部']:
   t.click('#quick button:text-is("'+label+'")')
   assert ev('quickKey')==label and ev('shown.length')==total
   assert t.locator('#quick button[aria-pressed=true]').count()==1
   if label=='安老' and ev("matches.some(quickGroups['安老'])"):
    assert t.locator('#results .listitem').count()
  t.click('#drawerClose')
  t.click('#mobile button:text-is("圖層")')
  assert t.is_visible('#mapOptions') and t.is_visible('#showAtlas')
  t.click('#showAtlas')
  t.click('#findAtlas')
  t.fill('#q','HAVA');t.locator('.placeItem').first.click()
  assert ev("anchor[0]")=='朗天峰'
  t.click('.radii button:text-is("1 km")')
  print('Nearby',ev('shown.length'));assert ev('shown.length')>0
  t.click('#areaList')
  assert ev("radiusM===1000 && anchor[0]==='朗天峰'")
  t.click('#drawerClose')
  t.wait_for_function('routes.length>0')
  assert not ev("performance.getEntriesByType('resource').some(e=>/cnp[.]json|eia[.]json/.test(e.name))")
  ev('tab(0)');t.click('#epLayers summary')
  for k in ['C','E']:
   ev("window.epBegin=performance.now()");t.check('#e'+k)
   t.wait_for_function("document.querySelector('#eStatus').textContent.includes('"+('CNP' if k=='C' else 'EIA')+"')")
   ms=ev('performance.now()-epBegin')
   print('Layer',w,k,ms,t.inner_text('#eRows'))
   assert ms<1000
  assert ev("""async()=>{for(let i=0;i<50;i++){
    $('eC').checked=i%2===0;$('eE').checked=i%3===0;await Env.refresh()
    if(!$('eRetry').hidden)return false
  }$('eC').checked=$('eE').checked=true;await Env.refresh();return !!document.querySelector('.epDot')}""")
  print('PASS 50 real layer changes')
  t.check('#eOld')
  t.wait_for_timeout(150)
  print('HAVA environment',t.inner_text('#eRows'))
  ev("share()");shared=t.input_value('#linkText');t.click('#workspace header button')
  u=c.new_page();u.route('https://**/*',lambda r:r.abort());u.goto(shared)
  u.wait_for_function("typeof Env!=='undefined' && document.querySelector('#eStatus').textContent.includes('EIA')")
  assert u.evaluate("anchor[0]==='朗天峰'&&radiusM===1000&&$('eOld').checked&&$('eC').checked&&$('eE').checked")
  assert u.inner_text('#eRows')==t.inner_text('#eRows')
  u.close()
  t.screenshot(path='/tmp/screen'+str(w)+'.png')
  t.click('#eRows');t.wait_for_selector('#epFind')
  if t.locator('.epRow').count():
   t.locator('.epRow').first.click();t.click('#epFav');t.click('#epShare')
   link=t.input_value('#epLink input');assert '#env=' in link and '114.030' not in link
   u=c.new_page();u.route('https://**/*',lambda r:r.abort());u.goto(link);u.wait_for_selector('#epGo');assert u.locator('#workspace h3').first.inner_text()==t.locator('#workspace h3').first.inner_text();u.close()
   t.click('#workspace header button')
   ev('Env.saved()');assert t.locator('#workspace [data-env]').count()==1
   t.click('#workspace [data-env]');t.click('#epGo');assert ev('map.getZoom()')==17
   ev('tab(0)')
  else:t.click('#workspace header button')
  t.check('#ePile');t.select_option('#eTime','7');t.uncheck('#ePile')
  t.uncheck('#eC');t.uncheck('#eE')
  ev('clearArea();render()')
  t.select_option('#epYear','custom')
  t.fill('#epFrom','2027');t.fill('#epTo','2027');t.press('#epTo','Tab')
  assert ev("shown.length&&shown.every(r=>r.origin!=='de'&&Env.years(r)[0]<=2027&&Env.years(r)[1]>=2027)")
  t.select_option('#epYear','land');assert ev("shown.length&&shown.every(r=>r.origin==='de')")
  t.select_option('#epYear','');t.select_option('#epHome','公屋')
  assert ev("shown.length&&shown.every(r=>Env.housing(r)==='公屋')")
  t.click('#eSummary');assert '地區摘要' in t.inner_text('#workspace');t.click('#workspace header button')
  ev("reset();hide();chooseBase('simple')")
  ev("clearArea();home();render()")
  t.wait_for_timeout(300)
  t.click('#gps');t.wait_for_function("anchor?.[3]==='定位'")
  t.wait_for_timeout(400)
  assert ev("!JSON.stringify(localStorage).includes('22.437707')")
  ev("share()");assert not ev('pop.open')
  ev("gpsMenu()");t.click('#follow');t.wait_for_function("watchId!==null")
  ev("clearArea();home();render()");assert ev('watchId===null')
  ev("north.checked=true;drawNorth()");t.wait_for_function('!!meta.north[0].geo')
  ev("eventsBy.set(data[0].pid,[[meta.checked,data[0].pid,'new','test']]);lastVisit=journal.baseline.slice(0,10)")
  assert ev("newFor({},data[0]).length===1")
  ev("pick(data[0],false)");assert ev("!newFor({},data[0]).length")
  ev("closeD();home()");t.reload();ready();assert ev('!!model.read[data[0].pid]')
  assert ev("!!document.querySelector('#epLayers')&&shown.length>0")
  c.clear_permissions();t.click('#gps');t.wait_for_function("document.getElementById('gps').textContent==='◎'")
  ev("map.fire('contextmenu',{latlng:L.latLng(22.3,114.1)});true")
  assert ev("anchor[3]==='選點'")
  ev("clearArea();home();render()")
  print('Cluster 10k ms',ev("""()=>{const prev=shown, t=performance.now();
    shown=Array.from({length:10000},(_,i)=>({...data[i%data.length],pid:'test'+i,g:[{type:'Point',coordinates:[113.92+(i%100)*.004,22.2+Math.floor(i/100)*.003]}]}))
    paint();shown=prev;const elapsed=performance.now()-t;paint();return elapsed}"""))
  ev("Object.defineProperty(navigator,'geolocation',{configurable:true,value:{getCurrentPosition(ok,bad){bad({code:3})}}});locateMe()")
  assert '逾時' in t.inner_text('#notice')
  assert not errors,errors
  print('PASS browser',w)
  c.close()
 b.close()
