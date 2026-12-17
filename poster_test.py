"""PNG exports, share API behaviour and radius statistics."""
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
 from PIL import Image
 import zxingcpp
 ev=p.evaluate
 p.set_default_timeout(45000)
 assert not ev("!!window.Poster41")
 # Trace the exact strings painted onto the canvas that is encoded. Verify actual PNG ink separately.
 ev("""() => {
  const paint=CanvasRenderingContext2D.prototype.fillText,encode=HTMLCanvasElement.prototype.toBlob
  CanvasRenderingContext2D.prototype.fillText=function(s,x,y,...rest){
   if(y>=this.canvas.height-80)(this.canvas.creditRows??=[]).push([s,x,y,...rest])
   return paint.call(this,s,x,y,...rest)
  }
  HTMLCanvasElement.prototype.toBlob=function(...args){
   if(this.creditRows)window.posterCredits=this.creditRows
   return encode.apply(this,args)
  }
 }""")
 ev("chooseBase('simple');anchor=['錦上路站',22.434647,114.063414,'車站'];around(1000);District.summary()")
 p.click('#share41')
 def ready():
  p.wait_for_function("!$('output41')?.hidden&&$('img41')?.complete&&$('img41').naturalWidth>0&&$('img41').currentSrc===$('save41').href||$('retry41')&&!$('retry41').hidden")
  assert not p.is_visible('#retry41'),p.inner_text('#msg41')
  assert ev("$('post41').scrollWidth<=$('post41').clientWidth+1")
 def download(w=1200,qr=True):
  ready()
  with p.expect_download() as f:p.click('#save41')
  im=Image.open(f.value.path())
  assert im.size==(w,1500 if w==1200 else 1080)
  caption=p.input_value('#caption41')
  drawn=ev('posterCredits')
  assert len(drawn)==3,drawn
  for text,x,y,width in drawn:
   assert text in caption.splitlines() and '…' not in text and x>=0 and x+width<=w
   assert im.height-80<=y<=im.height-18
   assert im.crop((x,y-17,x+width,y+5)).convert('L').getextrema()[0]<130
  credits='\n'.join(line[0] for line in drawn)
  for token in ['香港特別行政區政府','香港房屋協會（HKHS）','知識產權','CSDI','DATA.GOV.HK','© OpenStreetMap contributors · ODbL 1.0 · openstreetmap.org/copyright']:
   assert token in credits,credits
  code=zxingcpp.read_barcode(im)
  if not qr:
   assert not code and '#atlas=' not in caption
   return
  assert code and code.text==caption.splitlines()[-1]
  return code.text
 link=download()
 assert ev("parseInt($('msg41').textContent)===shown.length")
 assert ev("""() => {
 const t='2026-12-15',f=Poster41.range('7',t).test,g=Poster41.range('end',t).test
 return f({start:t,end:t})&&f({start:'2026-12-21',end:'2027-01-01'})&&!f({start:'2026-12-22',end:'2026-12-23'})&&!f({start:t})&&!g({start:'2026-12-16',end:'2026-12-17'})&&g({start:t,end:'2026-12-22'})
 }""")
 assert ev('''()=>{
   const t='2026-12-17',range=k=>Poster41.range(k,t).test
   const ongoing={start:'2026-12-16',end:t},last={start:'2026-12-24',end:'2026-12-24'}
   return range('7')(ongoing)&&!range('start7')(ongoing)&&!range('7')(last)&&range('start7')(last)&&
     range('active')(ongoing)&&range('start0')({start:t,end:t})&&!range('start0')(ongoing)
 }''')
 for mode,label in [('ok','系統'),('AbortError','取消'),('NotAllowedError','下載'),('no','下載')]:
  ev("""m=>{Object.defineProperties(navigator,{canShare:{configurable:true,value:()=>m!=='no'},share:{configurable:true,value:async({files,text})=>{window.testFile=files[0];window.testCaption=text;if(m!=='ok')throw new DOMException('test',m)}}})}""",mode)
  p.click('#send41')
  assert label in p.inner_text('#shareStatus41')
  assert ev("testFile.type==='image/png'&&testFile.size>1000")
  if mode=='ok':assert ev('testCaption')==p.input_value('#caption41')
 p.click('#post41 > details > summary')
 for width,layout in [(320,'analysis'),(412,'map'),(1280,'all')]:
  p.set_viewport_size(dict(width=width,height=810))
  p.select_option('#layout41',layout)
  if width==320:p.check('#rail41')
  download()
  p.select_option('#size41','w')
  download(1920)
  p.select_option('#size41','p')
  ready()
 p.uncheck('#qr41');download(qr=False)
 assert '政府新聞處' in p.input_value('#caption41')
 p.check('#qr41');ready()
 print('PASS PNG, QR, Web Share and fallback')
 p.set_viewport_size(dict(width=390,height=844))
 p.click('#work41');download()
 assert all(n in p.input_value('#caption41') for n in ['路政署','環境保護署'])
 p.select_option('#size41','w');download(1920)
 p.select_option('#size41','p');ready()
 from pyproj import Transformer,Geod
 from shapely.ops import transform
 from datetime import date,timedelta
 from functools import lru_cache
 project=Transformer.from_crs(4326,2326,always_xy=True).transform
 geod=Geod(a=6371000,b=6371000)
 x,y=114.063414,22.434647
 center=Point(project(x,y))
 @lru_cache(None)
 def parts(key):
  part=json.load(open('dist/'+key+'.json'))
  assert part['credit'] and part['source'] and part['terms']
  return dict(part['items'])
 near=[]
 for k in ['permits','eia','cnp']:
  ds=json.load(open('dist/'+k+'.json'))
  for r in ds.get('groups',ds.get('rows')):
   if k=='permits':
    if not any(center.distance(transform(project,shape(g)))<=1000 for g in parts(r['part'])[r['key']]):continue
   elif r.get('wide') or r.get('missing') or geod.inv(x,y,r['x'],r['y'])[2]>1000:continue
   near.append((k,r))
 def verify_dates(t):
  today=date.fromisoformat(ev('currentHK()'))
  last=(today+timedelta(days={'now':0,'end':7,'custom':29}.get(t,int(t)-1 if t.isdigit() else 0))).isoformat()
  first=today.isoformat()
  want={r.get('reg') or r['id'] for k,r in near if k=='eia' or (r['start']<=last and r['end']>=first and (t!='end' or r['start']<=first and r['end']<=last))}
  actual=ev("""Array.from($('list41').querySelectorAll('b'),e=>e.textContent.split('　')[0])""")
  assert set(actual)==want and len(actual)==len(want),(t,set(actual)^want)
  print('PASS',t,len(want))
 verify_dates('now')
 for t in ['7','30','90','end','custom']:
  p.select_option('#time41',t);ready()
  verify_dates(t)
 p.fill('#b41','2001-02-03');p.locator('#b41').blur()
 p.wait_for_selector('#retry41')
 p.uncheck('#permits41');p.uncheck('#cnp41');ready()
 assert '無有效期資料' in ev("$('list41').textContent")
 p.uncheck('#eia41');p.wait_for_selector('#retry41')
 p.click('#dev41');ready()
 print('PASS work filters and invalid dates')
 from collections import Counter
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
 result=[]
 for i in range(0,len(a),20):
  result+=ev("""async places=>{
   const samples=[]
   for(const [y,x]of places){
    const m=1000,rows=data.filter(r=>District.inside(r,y,x,m)),ctx={center:['測試',y,x],m,rows,filter:'測試'},o={dev:true,units:true,timeline:true,fac:true,page:0}
    const t=performance.now(),d=await Poster41.collect(ctx,o)
    const cv=Poster41.draw(ctx,o,d,[],'')
    if(parseInt(d.metric)!==rows.length||d.legend.reduce((a,b)=>a+b[1],0)!==rows.length||cv.width!==1200||cv.height!==1500)throw Error('count')
    cv.width=0;samples.push([rows.length,performance.now()-t])
   }return samples
  }""",a[i:i+20])
 print('PASS 500 draws',min(result)[0],max(result)[0],'p95 ms without tiles/encoding',sorted(t for n,t in result)[474])
 p.goto('about:blank');p.goto(link);p.wait_for_function("anchor?.[0]==='錦上路站'&&radiusM===1000")
 assert not errors,errors
 b.close()
