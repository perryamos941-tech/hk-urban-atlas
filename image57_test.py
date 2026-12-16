"""Check source dates, attribution and uncertainty on actual exported images."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import sys
import threading
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

# Observe the same canvases that get encoded, including their attribution
# text. Also verify that each tested footer line has dark pixels on the PNG.
TRACE = """()=>{
 const proto=CanvasRenderingContext2D.prototype,paint=proto.fillText
 const encode=HTMLCanvasElement.prototype.toBlob
 proto.fillText=function(s,x,y,w){
   if(this.canvas.height===1500||this.canvas.height===1080){
     (this.canvas.trace57??=[]).push([s,x,y,w])
   }
   return paint.apply(this,arguments)
 }
 HTMLCanvasElement.prototype.toBlob=function(...args){
   if(this.trace57)window.drawn57=this.trace57
   return encode.apply(this,args)
 }
}"""
VISIBLE = """id=>{
 const image=document.getElementById(id)
 const a=document.createElement('canvas')
 a.width=image.naturalWidth;a.height=image.naturalHeight
 const c=a.getContext('2d')
 c.drawImage(image,0,0)
 return window.drawn57.filter(([,x,y])=>y>=a.height-113).every(([s,x,y,w])=>
   x>=0&&x+w<=a.width&&y<a.height-8&&
   c.getImageData(x,y-16,w,18).data.some((v,i)=>i%4===0&&v<120)
 )
}"""

def test(browser, url, db):
    p=browser.new_page(viewport=dict(width=390,height=844),has_touch=True,service_workers='block')
    p.set_default_timeout(25000)
    requests=[]
    errors=[]
    def external(route):
        requests.append(route.request.url)
        route.abort()
    p.route('https://**/*',external)
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(url+'?private=never-share#case56=A%2FYL%2F263',wait_until='domcontentloaded')
    p.wait_for_selector('#shareCase56')
    ev=p.evaluate
    ev(TRACE)
    ev("model.stars={test:{note:'NEVER_INCLUDE'}}")
    p.tap('#shareCase56')
    p.wait_for_function("$('image56')?.naturalWidth===1200")
    desc=p.text_content('#captionCase56')
    drawn='\n'.join(row[0] for row in ev('drawn57'))
    assert ev(VISIBLE,'image56')
    q=db['through'][0]
    day=next(row for row in db['items'] if row[0]=='A/YL/263')[4][-1][0]
    for text in [desc,drawn]:
        for token in ('A/YL/263',day,'地盤位置待核','地名及地段不代表申請範圍',q[:4]+' Q'+q[4:],db['checked']['apps'],'知識產權','城市規劃委員會','DATA.GOV.HK'):
            assert token in text,(token,text)
        if any(k.startswith('legacy16:') for k in db['issues']):
            assert '部分季度待核' in text
        for token in ('NEVER_INCLUDE','never-share','OpenStreetMap','CSDI','ozp.tpb.gov.hk'):
            assert token not in text,(token,text)
    assert desc.splitlines()[-1].startswith(url+'#case56=A%2FYL%2F263@')
    assert not any('tpb.gov.hk' in v for v in requests)
    ev("pop.close();chooseBase('simple');anchor=['錦上路站',22.434647,114.063414,'車站'];around(1000);District.summary()")
    p.tap('#share41')
    def check(dev,wide):
        p.wait_for_function("!$('output41')?.hidden&&$('img41')?.naturalWidth>0&&$('img41').currentSrc===$('save41').href")
        caption=p.input_value('#caption41')
        h=1080 if wide else 1500
        assert ev("$('img41').naturalHeight")==h
        footer=[s for s,x,y,w in ev('drawn57') if y>h-205]
        assert len(footer)==6 and ev(VISIBLE,'img41'),footer
        assert '資料日期' in footer[1] and '資料日期' in caption
        assert all(s in caption for s in footer[2:]),footer
        notice='不計規劃申請線索' if dev else '環評另列'
        for token in ('位置僅供參考',notice,'香港特別行政區政府','知識產權','Common Spatial Data Infrastructure (CSDI) Portal',
                      'https://portal.csdi.gov.hk/csdi-webpage/doc/TNC','© OpenStreetMap contributors','DATA.GOV.HK'):
            assert token in '\n'.join(footer), (token,footer)
        assert '位置僅供參考' in caption and 'NEVER_INCLUDE' not in caption
    check(True,False)
    p.tap('#settings55 > summary')
    p.uncheck('#qr41')
    check(True,False)
    assert '#atlas=' not in p.input_value('#caption41')
    p.select_option('#size41','w')
    check(True,True)
    p.tap('#work41')
    check(False,True)
    p.select_option('#size41','p')
    check(False,False)
    assert not errors,errors
    p.close()

if __name__=='__main__':
    dist=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    data=json.loads((dist/'planning.json').read_bytes())
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(dist))) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
            try:
                test(b,'http://127.0.0.1:'+str(server.server_port)+'/',data)
            finally:
                b.close()
                server.shutdown()
    print('PASS V0.5.7 source dates, coverage, position warnings, PNG and text credits, outbound isolation')
