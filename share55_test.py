"""Round-trip the real share dialog via a fresh browser, including calendar drift."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, sys, shutil, threading, base64
from PIL import Image
import zxingcpp

root=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/'
def read(h):return json.loads(base64.urlsafe_b64decode(h.split('#atlas=')[1]+'==='))
def link(v):return url+'#atlas='+base64.urlsafe_b64encode(json.dumps(v,ensure_ascii=False).encode()).decode()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
    errors=[]
    def tab(h=url,w=390,t='2026-12-16'):
        p=b.new_page(viewport=dict(width=w,height=844),has_touch=True,service_workers='block',timezone_id='Asia/Hong_Kong',color_scheme='dark' if w==320 else 'light')
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.route('https://**/*',lambda r:r.abort())
        p.add_init_script("Date.now=()=>Date.parse('"+t+"T08:00:00+08:00')")
        p.set_default_timeout(18000)
        p.goto(h,wait_until='domcontentloaded')
        p.wait_for_function("searchReady&&!document.querySelector('#boot')")
        p.evaluate("chooseBase('simple');true")
        return p
    def ready(p):
        p.wait_for_function("""()=> $('output41')&&!$('output41').hidden&&$('img41').complete&&$('img41').naturalWidth>0&&$('img41').currentSrc===$('save41').href||$('retry41')&&!$('retry41').hidden""")
        assert not p.is_visible('#retry41'),p.inner_text('#msg41')
        assert p.evaluate("pop.scrollWidth<=pop.clientWidth+2")
        return p.input_value('#caption41')
    def scan(p):
        with p.expect_download() as f:p.click('#save41')
        im=Image.open(f.value.path())
        code=zxingcpp.read_barcode(im)
        assert code and code.text==p.input_value('#caption41').splitlines()[-1]
        return code.text
    def fresh(p,sel):
        p.click(sel)
        return ready(p)
    try:
        p=tab()
        p.click('#findAtlas');p.fill('#q','天御')
        p.locator('button.placeItem').filter(has_text='天御').first.tap()
        p.evaluate("pop.close();around(500);District.summary();true")
        p.tap('#share41')
        ready(p)
        assert p.input_value('#layout41')=='summary'
        p.tap('#settings55 summary')
        p.select_option('#layout41','all');ready(p)
        p.tap('#settings55 summary')
        first=fresh(p,'#work41')
        cap=scan(p)
        current=read(cap)
        print('Loaded',p.inner_text('#msg41'),current['a'],len(cap),flush=True)
        assert current['r']==500 and current['a'][1:]==p.evaluate('anchor.slice(1,3)')
        assert p.evaluate("$('work41').getAttribute('aria-pressed')==='true'")
        ids=p.locator('#list41 b').all_inner_texts()
        if '34 筆' in first and len(ids)==34:
            assert '第 1 / 9 組' in first
        if len(ids)>4:
            second=fresh(p,'#next41')
            assert second!=first and ids[4] in second
            url2=scan(p)
            assert url2!=cap
            q=tab(url2,320,'2026-12-19')
            assert ready(q)==second,(ready(q)[:280],second[:280])
            assert q.locator('#page55').inner_text().startswith('第 2')
            assert '原篩選' in q.inner_text('#restore55')
            q.close()
            fresh(p,'#prev41')
        print('PASS work QR, restored centre, radius, absolute date, visible group and caption',flush=True)
        p.tap('#zoom41')
        p.wait_for_function("$('full55')?.open && $('full55').querySelector('section').scrollLeft>0")
        p.tap('#fit55');p.tap('#close55')
        p.tap('#settings55 summary')
        p.uncheck('#cnp41');ready(p)
        p.uncheck('#eia41');ready(p)
        p.select_option('#time41','custom');ready(p)
        p.fill('#a41','2026-12-15');p.locator('#a41').blur();ready(p)
        p.fill('#b41','2026-12-24');p.locator('#b41').blur();ready(p)
        p.select_option('#size41','w');ready(p)
        p.select_option('#layout41','analysis');custom=ready(p)
        shared=scan(p)
        q=tab(shared,390,'2026-12-28')
        assert ready(q)==custom
        assert [q.input_value('#'+i+'41')for i in ('time','a','b','size','layout')]==['custom','2026-12-15','2026-12-24','w','analysis']
        assert not q.is_checked('#cnp41') and not q.is_checked('#eia41')
        q.close()
        p.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async text=>window.copied=text}})")
        p.click('#links55 summary');p.click('#latest55')
        new=p.evaluate("window.copied")
        q=tab(new,390,'2026-12-28');a=ready(q)
        assert q.input_value('#time41')=='now' and '2026-12-28' in a and '重算' in q.inner_text('#restore55')
        q.close()
        print('PASS fullscreen, isolated layers, custom dates, landscape, latest link',flush=True)
        p.tap('#back41')
        p.select_option('#class32','房屋')
        p.tap('#share41');dev=ready(p);devlink=scan(p)
        q=tab(devlink,390,'2026-12-19')
        assert ready(q)==dev,(ready(q)[:270],dev[:270])
        q.close()
        p.close()
        other=read(cap);other['s55'][11]=8000;other['s55'][12]='abc'
        p=tab(link(other));ready(p)
        assert '8000' in p.inner_text('#restore55')
        p.close()
        p=tab(link({'a':current['a'],'r':500}))
        assert p.evaluate("anchor[0]==='天御'&&radiusM===500&&!$('post41')")
        p.close()
        bad=read(cap);bad['s55'][7]='2026-02-30'
        p=tab(link(bad))
        assert not p.locator('#post41').count()
        p.close()
        assert not errors,errors
        print('PASS development selection, changed data, legacy links and malformed date')
    finally:
        if errors:print('Browser errors',errors[:4])
        b.close()
server.shutdown();server.server_close()
