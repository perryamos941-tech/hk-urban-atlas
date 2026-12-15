"""Run after pack.py with mobility.json. Simulate the provider, never bulk fetch tiles."""
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
import threading,shutil,base64
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory='dist'))
threading.Thread(target=srv.serve_forever,daemon=True).start()
places=[(22.437707,114.030117),(22.437,114.025),(22.435,114.031),(22.327595,114.140501),(22.281701,114.158919),(22.279,114.165),(22.319,114.169),(22.433,113.997),(22.307,114.26),(22.315,113.936)]
cases="""朗天峰 元朗朗天峰 HAVA hava 十八鄉路 元朗站 朗屏站 洪水橋 大旗嶺 元朗
屯門站 天水圍站 兆康站 錦上路站 荃灣西站 美孚站 南昌站 柯士甸站 尖東站 紅磡站
中環站 金鐘站 灣仔站 銅鑼灣站 天后站 炮台山站 北角站 鰂魚涌站 太古站 西灣河站
筲箕灣站 杏花邨站 柴灣站 香港站 九龍站 奧運站 荔景站 青衣站 東涌站 機場站
荃灣站 大窩口站 葵興站 葵芳站 荔枝角站 長沙灣站 深水埗站 太子站 旺角站 油麻地站
佐敦站 尖沙咀站 黃埔站 何文田站 觀塘站 藍田站 油塘站 調景嶺站 將軍澳站 坑口站
寶琳站 康城站 彩虹站 九龍灣站 牛頭角站 鑽石山站 黃大仙站 樂富站 九龍塘站 石硤尾站
維多利亞公園 香港公園 九龍公園 沙田公園 香港大學 香港中文大學 香港理工大學 香港科技大學 香港城市大學 香港浸會大學
彌敦道 青山公路 皇后大道中 軒尼詩道 告士打道 英皇道 上海街 通菜街 亞皆老街 窩打老道
海港城 時代廣場 新城市廣場 朗豪坊 圓方 又一城 太古城中心 屯門市廣場 形點 香港國際機場""".split()
assert len(cases)==100
def fixture(r):
 if '/vt/' in r.request.url:
  return r.fulfill(headers={'Access-Control-Allow-Origin':'*'},body=base64.b64decode('GkIKFTQzX0h5ZHJvZ3JhcGh5UG9seV81SxIXEgIAABgDIg8JAIBAGgD/P4BAAACAQA8aB19zeW1ib2wiAiABKIAgeAIaOwoOMjZfQnVpbGRpbmdfMUsSFxICAAAYAyIPCQCAQBoA/z+AQAAAgEAPGgdfc3ltYm9sIgIgACiAIHgC'),content_type='application/octet-stream')
 r.fulfill(content_type='image/svg+xml',body='<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"/>')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
 p=b.new_page(viewport={'width':390,'height':700},is_mobile=True,has_touch=True,service_workers='block')
 p.set_default_timeout(12000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(e))
 p.route('https://**/*',fixture)
 p.goto(f'http://127.0.0.1:{srv.server_port}/')
 p.wait_for_function('searchReady')
 results=p.evaluate("qs=>qs.map(x=>searchPlaces(norm(x)).slice(0,3).map(v=>v[0]))",cases)
 miss=[(q,r) for q,r in zip(cases,results) if ('朗天峰' if q in cases[:4] else q) not in r]
 print('Top 3',100-len(miss),miss)
 ready="visibleSurvey&&tileJobs.size>2&&[...tileJobs].every(j=>j.ready)&&!roadLoads.size&&routes.some(x=>x.kind&&x.box.intersects(map.getBounds()))"
 count=0
 for rep in range(10):
  for pt in places:
   for m in ['survey','vector','hybrid']:
    p.evaluate("([pt,m])=>{chooseBase(m);map.setView(pt,18,{animate:false})}",[pt,m])
    p.wait_for_function(ready)
    assert (p.locator('.leaflet-survey-pane canvas').count()>0)==(m!='survey')
    count+=1
  print('Layer loads',count)
 for mode in ['survey','vector','hybrid']:
  p.evaluate('m=>chooseBase(m)',mode)
  for i in range(12):
   p.evaluate("()=>{for(let i=0;i<85;i++)map.setZoom(17+i%4,{animate:false});map.setZoom(18,{animate:false})}")
   p.wait_for_function(ready)
   assert p.evaluate('!pendingTiles.length&&!activeTiles')
  print('zoom 1020',mode)
 assert not errors,errors
 assert len(miss)<=5
