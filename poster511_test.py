"""Round-trip an actual image and restored public layers with a fresh browser."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import base64
import json
import shutil
import sys
import threading

from playwright.sync_api import sync_playwright
from browser58_test import Quiet, png, ready


def decode(url):
    return json.loads(base64.urlsafe_b64decode(url.split('#atlas=')[1]+'==='))


def run(browser, url):
    errors = []

    def tab(href=url, width=390):
        p = browser.new_page(viewport={'width':width, 'height':844}, has_touch=True,
                             service_workers='block', timezone_id='Asia/Hong_Kong')
        p.on('pageerror', lambda e:errors.append(str(e)))
        p.route('https://**/*', lambda r:r.abort())
        p.add_init_script("Date.now=()=>Date.parse('2026-12-17T12:30:00+08:00')")
        p.goto(href,wait_until='domcontentloaded')
        p.wait_for_function("searchReady&&!document.querySelector('#boot')")
        p.evaluate("chooseBase('simple');true")
        return p

    p = tab()
    p.click('#findAtlas')
    p.fill('#q','天盛苑')
    p.locator('button.placeItem').filter(has_text='天盛苑').first.tap()
    p.evaluate("""() => {
      pop.close()
      Fac511.set(3)
      Land511.set(192)
      around(3000)
      District.summary()
    }""")
    p.click('#share41')
    initial=ready(p)
    assert '安老及社福、教育' in initial and '土地另列' in initial
    p.click('#settings55 > summary')
    p.check('#reportLayer512')
    dev=ready(p)
    assert '全部年份' in dev and '簽辦' in dev and '註冊' in dev
    link=png(p)
    v=decode(link)
    assert v['s55'][0]==4 and v['s55'][15]['f']=='f511-3' and v['s55'][18]==704
    assert p.evaluate('Land511.mask()')==192
    q=tab(link,320)
    assert ready(q)==dev
    assert q.evaluate('Land511.mask()===704&&Fac511.mask()===3')
    q.close()
    print('PASS 3 km facility and land QR, independent lookback, all dates and restored filters')
    p.click('#work41')
    works=ready(p)
    p.check('#reportLayer256')
    steep=ready(p)
    assert works.splitlines()[0]==steep.splitlines()[0]
    assert '斜坡另列' in steep and '完成時間表' in steep
    cap=png(p)
    assert decode(cap)['s55'][18]==960
    q=tab(cap)
    assert ready(q)==steep and q.is_checked('#reportLayer256')
    q.close()
    for key in ['cnp','eia','permits']:
        p.uncheck('#'+key+'41')
        only=ready(p)
    assert '筆斜坡' in only and '筆許可' not in only
    p.select_option('#size41','w')
    assert '斜坡' in ready(p)
    p.close()
    print('PASS slope-only and mixed reports, separate permit totals, public links and landscape')
    v['s55'][11]=9999
    def reopen():
        return tab(url+'#atlas='+base64.urlsafe_b64encode(json.dumps(v).encode()).decode())
    q=reopen()
    ready(q)
    assert '9999' in q.inner_text('#restore55')
    q.close()
    v['s55'][18]=768
    q=reopen()
    assert not q.locator('#post41').count() and q.evaluate('Land511.mask()')==0
    q.close()
    assert not errors,errors
    print('PASS drift notification and malformed layer rejection')


if __name__=='__main__':
    root=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as http:
        threading.Thread(target=http.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),
                                     args=['--no-sandbox'])
                try:
                    run(b,'http://127.0.0.1:'+str(http.server_port)+'/')
                finally:
                    b.close()
        finally:
            http.shutdown()
