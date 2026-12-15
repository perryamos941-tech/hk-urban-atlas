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
 from shapely.geometry import shape,Point
 import random,re,math
 p=b.new_page(viewport=dict(width=390,height=844),has_touch=True,service_workers='block')
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.route('https://**/*',lambda r:r.abort())
 p.goto(url)
 p.wait_for_function("searchReady&&!document.querySelector('#boot')")
 ev=p.evaluate
 ev("chooseBase('simple')")
 a=json.load(open('site/landmarks.json'))['places']
 from shapely import STRtree
 from shapely.ops import transform
 from shapely.geometry import GeometryCollection
 from pyproj import Transformer
 from collections import Counter
 import numpy as np
 rows=json.load(open('site/projects.json'))['records']
 f=Transformer.from_crs(4326,2326,always_xy=True).transform
 landmarks=json.load(open('site/landmarks.json'))['places']
 random.Random(42).shuffle(landmarks)
 zones=[shape(v) for v in json.load(open('site/zones.json')).values()]
 d=Counter();a=[]
 for name,y,x,*_ in landmarks:
  for i,z in enumerate(zones):
   if d[i]<28 and z.contains(Point(x,y)):
    d[i]+=1;a.append((y,x));break
  if len(a)==500:break
 assert len(a)==500 and len(d)==18
 tree=STRtree([transform(f,GeometryCollection(list(map(shape,r['g'])))) for r in rows])
 ref=[sorted(rows[i]['pid']for i in tree.query(Point(f(x,y)),predicate='dwithin',distance=m)) for y,x in a for m in (500,1000,3000)]
 obs=ev("a=>a.flatMap(([y,x])=>[500,1000,3000].map(m=>data.filter(r=>District.inside(r,y,x,m)).map(r=>r.pid).sort()))",a)
 print('geometry differences',sum(x!=y for x,y in zip(ref,obs)))
 assert ref==obs
 qs={}
 for n,y,x,t,en,*_ in landmarks:
  if len(n)>=3:qs[n]=n
  if len(qs)==800:break
 for n,y,x,t,en,*_ in landmarks:
  s=en.split(' · ')[0]
  if re.fullmatch('[A-Za-z0-9 ]{5,}',s) and s!=n:qs.setdefault(s,n)
  if len(qs)==1000:break
 qs.update({'HAVA':'朗天峰','形點一期':'形點 I','形點2期':'形點II','太古城中心2期':'太古城中心第二期'})
 trials=ev("""a=>a.map(([s,n])=>{let t=performance.now(),res=searchPlaces(norm(s));return [s,res.slice(0,3).some(r=>r[0]===n),performance.now()-t]})""",list(qs.items()))
 for group in [trials[:800],trials[800:]]:
  misses=[r[0]for r in group if not r[1]]
  print('top3',len(group)-len(misses),len(group),misses[:10],'p95',np.percentile([r[2]for r in group],95))
  assert len(misses)<=len(group)*.01
  assert np.percentile([r[2]for r in group],95)<=100
 titles=list(dict.fromkeys(r['title'] for r in rows if r['phase'] not in ('withdrawn','stale','done') and len(r['title'])>3))
 random.Random(42).shuffle(titles)
 ev("openSearch()")
 projects=ev("""qs=>qs.map(t=>{const s=performance.now();searchFor(t);const match=[...$('results').querySelectorAll('.listitem strong')].slice(0,3).some(v=>v.textContent===t);return [match,performance.now()-s]})""",titles[:200])
 print('projects top3',sum(x[0]for x in projects),'p95',np.percentile([x[1]for x in projects],95))
 assert sum(x[0] for x in projects)>=198 and np.percentile([x[1]for x in projects],95)<=100
 ev("q.value='';hide();mode=0")
 ev("anchor=['朗天峰',22.437707,114.030117,'屋苑'];around(1000);District.summary()")
 p.click('#future04 summary')
 p.select_option('#horizon04','until')
 assert '供地' in p.inner_text('#sum32')
 p.click('#compare04')
 p.wait_for_function("$('diff04').textContent.includes('現時')")
 p.click('#land04')
 p.select_option('#where04','all')
 for k in ['res_pending','res_grant','res_exit','consent_cancel','land_sale','land_notice']:
  p.select_option('#kind04',k)
  assert p.locator('#rows04 .drow').count()>0
 p.locator('#rows04 .drow').first.click()
 p.wait_for_selector('.leaflet-popup-content')
 assert '公告範圍' in p.inner_text('.leaflet-popup-content')
 ev("LandView.clear()")
 assert not errors,errors
 print('PASS future, history and polygon')
