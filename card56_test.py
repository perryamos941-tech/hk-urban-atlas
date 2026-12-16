"""Check packaged application cards and independent recipients with only local assets."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote
import json, shutil, sys, threading
from PIL import Image
from playwright.sync_api import sync_playwright
import zxingcpp

dist=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
records={r[0]:r for r in json.loads((dist/'planning.json').read_bytes())['items']}
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def run(browser,url):
    errors=[]
    def visit(href,width):
        p=browser.new_page(viewport=dict(width=width,height=840),has_touch=True,
                           color_scheme='dark' if width==320 else 'light',service_workers='block')
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.route('https://**/*',lambda r:r.abort())
        p.set_default_timeout(18000)
        p.goto(href,wait_until='domcontentloaded')
        p.wait_for_function("searchReady&&!document.querySelector('#boot')")
        p.wait_for_selector('#shareCase56')
        assert p.evaluate('!anchor && !Plan44.active()')
        return p
    def caption(p):
        p.tap('#shareCase56')
        p.wait_for_function("$('image56')?.naturalWidth===1200")
        assert p.evaluate("pop.scrollWidth<=pop.clientWidth+1&&$('image56').naturalHeight===1500")
        return p.text_content('#captionCase56')
    for case in ('A/YL/263','Y/YL/19','Y/MOS/6'):
        row=records[case]
        day,section,status,_=row[4][-1]
        base=url+'#case56='+quote(case,safe='')
        expected=base+'@'+day+'~'+status
        p=visit(url+'?private=hidden#case56='+case,390)
        p.evaluate("model.stars={test:{note:'NOT_FOR_EXPORT'}}")
        p.tap('#follow44')
        assert '取消' in p.inner_text('#follow44')
        s=caption(p)
        assert all(t in s for t in (day,case,row[1],*row[2],'地盤位置待核','城規會','https://www.tpb.gov.hk/tc/application-search.html','DATA.GOV.HK'))
        assert s.endswith(expected) and 'NOT_FOR_EXPORT' not in s and 'hidden' not in s
        with p.expect_download() as capture:p.tap('#saveCase56')
        with Image.open(capture.value.path()) as im:
            assert im.size==(1200,1500)
            qr=zxingcpp.read_barcode(im)
            assert qr and qr.text==expected
        p.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:null})")
        p.tap('#copyCase56')
        assert p.input_value('#manualText56')==expected
        p.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>window.copied56=s}})")
        p.tap('#copyText56')
        assert p.evaluate("copied56")==s
        p.tap('#backCase56')
        assert '取消' in p.inner_text('#follow44')
        p.close()
        q=visit(qr.text,320)
        assert case in q.inner_text('#workspace') and '取消' not in q.inner_text('#follow44')
        assert not q.locator('#change56,#pin44').count() and caption(q)==s
        q.tap('#backCase56')
        q.evaluate("location.hash='#case56="+case+"@2000-01-01'")
        q.wait_for_selector('#change56')
        assert day in q.inner_text('#workspace')
        q.close()
        print('PASS case card, QR and fresh recipient',case)
    p=visit(url+'#case56='+case,390)
    assert p.evaluate("""()=>['x','%FF','A%2FABC%2F1?<img>','A/ABC/1@2026-02-31','A/ABC/1@2025-02-05~unknown','A/'+'a'.repeat(300)]
      .every(x=>!Card56.parse('#case56='+x,{}))""")
    p.evaluate("location.hash='#case56=A/XX/999999'")
    p.wait_for_selector('#findCase56')
    assert not p.locator('#shareCase56').count()
    p.close()
    assert not errors,errors
    print('PASS unknown and malformed case links')

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(dist)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
        try:run(b,'http://127.0.0.1:'+str(server.server_port)+'/')
        finally:b.close();server.shutdown()
