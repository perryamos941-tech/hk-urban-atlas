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
 rng=random.Random(321)
 rng.shuffle(a)
 cases=list(dict.fromkeys(i[0] for i in a if len(i[0])>=3))[:220]
 trials=ev("""q=>q.map(s=>{const start=performance.now(),a=searchPlaces(norm(s));return [a.slice(0,3).some(v=>v[0]===s),performance.now()-start]})""",cases)
 print('Top 3 landmark',sum(v[0] for v in trials),len(trials),'p95',sorted(v[1] for v in trials)[208])
 assert sum(v[0] for v in trials)>=218
 zones=json.load(open('site/zones.json'))
 coords=[]
 for name,g in zones.items():
  from shapely.prepared import prep;obj=prep(shape(g))
  from itertools import islice;chosen=list(islice(((y,x)for _,y,x,*_ in a if obj.contains(Point(x,y))),6))
  assert len(chosen)==6,name
  coords+=chosen
 assert len(coords)==108
 checks=ev("""coords=>coords.map(([y,x],i)=>{
 const m=[500,1000,3000][i%3],s=performance.now()
 const indexed=data.filter(r=>District.inside(r,y,x,m)).map(r=>r.pid),ms=performance.now()-s
 const raw=data.filter(r=>distance(r,y,x)<=m).map(r=>r.pid)
 return [JSON.stringify(indexed)===JSON.stringify(raw),ms,raw.length]
 })""",coords)
 assert all(r[0]for r in checks)
 print('PASS 108 areas / 18 districts exact distance parity, max ms',max(r[1]for r in checks))
 p.click('#findAtlas')
 elapsed=[]
 for name in cases[:24]:
  elapsed.append(ev("""name=>{let start=performance.now();searchFor(name);$('results').getBoundingClientRect();return performance.now()-start}""",name))
 print('Rendered search p95',sorted(elapsed)[22])
 values=[]
 for y,x in coords[:24]:
  values.append(ev("""([y,x])=>{anchor=['測試',y,x,'屋苑'];radiusM=1000;mode=0;render();const t=performance.now();District.summary();pop.getBoundingClientRect();const ms=performance.now()-t;if(Number(pop.querySelector('.dnums b').textContent)!==shown.length)throw Error();pop.close();return ms}""",[y,x]))
 print('Summary p95',sorted(values)[22])
 assert not errors,errors
 assert sorted(elapsed)[22]<=100 and sorted(values)[22]<=150
