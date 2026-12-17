"""Verify independent data quality, lazy loading, filtering, fallback and reset."""
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from pathlib import Path
from datetime import datetime,timedelta
import json,threading,shutil,works,re
from shapely.geometry import shape
class Silent(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(Silent,directory='dist'))
threading.Thread(target=s.serve_forever,daemon=True).start()
data=json.loads(Path('dist/permits.json').read_bytes())
assert len({g['id'] for g in data['groups']})==data['total'] and data['total']>0
parts={g['part'] for g in data['groups']}
assert sum(len(geo)for k in parts for i,geo in json.loads(Path('dist/'+k+'.json').read_bytes())['items'])==sum(data['counts'])
print('counts',data['counts'],data['total'],len(data['groups']))
for layers in [[],[[],[],[]]]:
 try:works.assemble(layers,data,works.today);raise AssertionError()
 except ValueError:pass
assert works.category('UNKNOWN')=='other'
assert works.category('COLD MILLING & RESURFACING WORKS')=='surface'
assert works.category('LAY CABLE DUCTS')=='cable'
assert works.category('Gas Supply-burst or leaking gas main')=='gas'
assert works.category('REPLACE SWD')=='drain'
assert works.category('LAY PE MAIN')=='pipe'
assert works.category('')=='other'
assert works.category('SEWERAGE AND WATERMAINS CONNECTION')=='utility'
now=datetime.fromisoformat(data['checked']+'T12:00:00+08:00')
# Keep the place and synthetic TD notices within the date of this particular release.
row=next(r for r in data['groups'] if r['start']<=data['checked']<=r['end'] and r['cat']=='surface')
part=json.loads(Path('dist/'+row['part']+'.json').read_bytes())
point=shape(dict(part['items'])[row['key']][0]).representative_point()
x,y=point.x,point.y
centre=[y,x]
example={'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'Point','coordinates':[x,y]},'properties':{'roadworks_id':'77','starttime':(now-timedelta(hours=1)).strftime('%Y-%m-%d %H:%M'),'endtime':(now+timedelta(hours=1)).strftime('%Y-%m-%d %H:%M'),'roadname_tc':'模擬道路','district_tc':next(iter(row['zones']),''),'workstype_tc':'測試'}}]}
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
 for width in (390,1360):
  errors=[];urls=[]
  p=browser.new_page(viewport=dict(width=width,height=844),service_workers='block')
  p.clock.set_fixed_time(now)
  p.set_default_timeout(22000)
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('request',lambda r:urls.append(r.url))
  p.route('https://**/*',lambda r:r.abort())
  p.goto('http://127.0.0.1:'+str(s.server_port)+'/')
  p.wait_for_selector('#boot',state='detached')
  assert not any('permits.json' in u or 'works.js' in u for u in urls)
  p.evaluate("c=>{chooseBase('simple');map.setView(c,17,{animate:false});tab(0)}",centre)
  assert set(r['cat'] for r in data['groups'])<=set(p.evaluate('Work59.keys'))
  p.click('[data-deck=xpOn]');assert p.is_checked('#xpOn')
  p.wait_for_function("document.getElementById('worksList').textContent.includes('目前畫面') && !$('worksStatus').textContent.includes('未能')")
  print('list',width,p.inner_text('#worksList'),p.inner_text('#worksStatus'))
  expected=re.search(r'准許證 ([1-9][0-9]*) 張',p.text_content('#worksList'))
  assert expected and p.inner_text('[data-deck=xpOn] .count59')==expected[1]+' 張'
  p.click('#direct30')
  p.fill('#workFind',row['id'])
  p.locator('[data-xp]').filter(has_text=row['id']).first.click()
  assert row['id'] in p.inner_text('#workSheet')
  p.click('#workCnp');p.wait_for_function("document.getElementById('workCnpList').innerText.includes('100 米')")
  p.click('#workZoom')
  p.evaluate("tab(0);$('roadPanel').open=true;true")
  p.click('#closureList');p.wait_for_selector('#noticeSearch')
  p.fill('#noticeSearch','元朗');p.evaluate("pop.close()")
  p.evaluate('tab(0);true');p.click('[data-deck=xpOn]');assert not p.is_checked('#xpOn')
  p.evaluate("c=>{map.setView(c,17,{animate:false})}",centre)
  p.route('https://resource.data.one.gov.hk/**',lambda r:r.fulfill(json=example,headers={'Access-Control-Allow-Origin':'*'}))
  p.click('[data-deck=tdOn]');assert p.is_checked('#tdOn')
  p.wait_for_function("$('worksList').textContent.includes('封線 1 項')")
  p.click('[data-deck=tdOn]');assert not p.is_checked('#tdOn');p.unroute('https://resource.data.one.gov.hk/**');p.click('[data-deck=tdOn]');assert p.is_checked('#tdOn')
  p.click('#filters30');p.wait_for_function("!$('worksRetry').hidden")
  assert any('td_rcd_1760062790897_57588' in x for x in urls)
  assert '封線資料暫時無法取得' in p.inner_text('#worksStatus')
  p.route('https://portal.csdi.gov.hk/**',lambda r:r.fulfill(json=example,headers={'Access-Control-Allow-Origin':'*'}))
  p.click('#worksRetry')
  p.wait_for_function("$('worksList').textContent.includes('封線 1 項')&&$('worksRetry').hidden")
  p.evaluate('reset()')
  assert not p.is_checked('#xpOn') and not p.is_checked('#tdOn')
  assert not p.is_visible('[data-deck=tdOn] .count59') and p.evaluate('Work59.selected()===0')
  sample="GkIKFTQzX0h5ZHJvZ3JhcGh5UG9seV81SxIXEgIAABgDIg8JAIBAGgD/P4BAAACAQA8aB19zeW1ib2wiAiABKIAgeAIaOwoOMjZfQnVpbGRpbmdfMUsSFxICAAAYAyIPCQCAQBoA/z+AQAAAgEAPGgdfc3ltYm9sIgIgACiAIHgC"
  for off in (False,True):
   assert p.evaluate("""async ([b64,off])=>{
    const bytes=Uint8Array.from(atob(b64),c=>c.charCodeAt(0)),worker=window.Worker
    try{
     if(off)window.Worker=undefined
     const out=await decodeTile(bytes.buffer,new AbortController().signal)
     return out.length>0&&!!out[0].xy===!off&&featurePath(out[0]) instanceof Path2D
    }finally{window.Worker=worker}
   }""",[sample,off])
  assert not errors,errors
  print('PASS layer',width)
  p.close()
