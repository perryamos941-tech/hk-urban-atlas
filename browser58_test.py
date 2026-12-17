"""Exercise the packaged UI in a real browser. Never invoke the OS share panel."""
import base64
import io
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import sys
import threading
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import sync_playwright
from pypdf import PdfReader
import zxingcpp


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def ready(page):
    page.wait_for_function("""() => {
      const img=$('img41')
      return ($('output41') && !$('output41').hidden && img.complete &&
              img.naturalWidth && img.currentSrc===$('save41').href) ||
             ($('retry41') && !$('retry41').hidden)
    }""")
    assert not page.is_visible('#retry41'), page.text_content('#msg41')
    assert page.evaluate('pop.scrollWidth <= pop.clientWidth + 2')
    caption = page.input_value('#caption41')
    assert 'NEVER_EXPORT' not in caption
    return caption


def png(page, has_code=True):
    with page.expect_download() as f:
        page.click('#save41')
    with Image.open(f.value.path()) as image:
        assert image.size == (1200, 1500)
        code = zxingcpp.read_barcode(image)
    caption = page.input_value('#caption41')
    if not has_code:
        assert not code and '#atlas=' not in caption
        return
    assert code and code.text == caption.splitlines()[-1]
    assert 'NEVER_EXPORT' not in code.text
    return code.text


def pdf(page, scope):
    if page.input_value('#pdfScope58') != scope:
        page.select_option('#pdfScope58', scope)
    with page.expect_download(timeout=45000) as f:
        page.click('#pdfMake58')
    assert f.value.suggested_filename.endswith('.pdf')
    assert page.is_visible('#pdfSave58')
    assert page.evaluate('pop.scrollWidth <= pop.clientWidth + 2')
    raw = f.value.path().read_bytes()
    reader = PdfReader(io.BytesIO(raw))
    text = '\n'.join(p.extract_text() for p in reader.pages)
    links, covers = [], []
    for p in reader.pages:
        if p.images:
            covers.append(zxingcpp.read_barcode(p.images[0].image))
        for a in p.get('/Annots', []):
            action = a.get_object().get('/A')
            if action and action.get('/URI'):
                links.append(str(action['/URI']))
    assert all(u.startswith(('https://', 'http://127.0.0.1:')) for u in links), links
    assert len(covers)==(2 if scope=='all' else 1)
    if not page.is_checked('#qr41'):
        assert not any(covers)
    else:
        topics=[]
        for qr in covers:
            assert qr and '#atlas=' in qr.text and 'NEVER_EXPORT' not in qr.text
            fragment=urlsplit(qr.text).fragment
            assert any(fragment==urlsplit(u).fragment for u in links)
            payload=json.loads(base64.urlsafe_b64decode(fragment.split('atlas=')[1]+'==='))
            options=payload['s55']
            assert options[7]=='2026-12-17'
            assert payload['a'][1:]==page.evaluate('anchor.slice(1,3)')
            topics.append(options[1])
        expected=1 if page.get_attribute('#dev41','aria-pressed')=='true' else 0
        assert topics==([0,1] if scope=='all' else [expected])
    assert 'NEVER_EXPORT' not in text+str(reader.metadata)+str(links)
    assert '2026-12-17' in text
    print('PDF', scope, len(reader.pages), 'pages,', len(raw), 'bytes')
    return len(reader.pages), text, links, raw


def share(page, raw):
    # Browser file-sharing may be unavailable or the user may cancel a native sheet.
    for mode in ('ok', 'AbortError', 'NotAllowedError', 'unsupported'):
        page.evaluate('window.shareMode58 = "' + mode + '";window.sent58 = []')
        page.tap('#pdfShare58')
        if mode == 'unsupported':
            assert not page.evaluate('sent58.length')
        else:
            page.wait_for_function('sent58.length===1')
            assert page.evaluate('sent58[0]') == ['application/pdf', len(raw)]
        assert page.is_visible('#pdfSave58')
        expected={'ok':'系統','AbortError':'取消'}.get(mode,'另存')
        assert expected in page.text_content('#pdfStatus58')
    with page.expect_download() as f:
        page.click('#pdfSave58')
    assert raw == f.value.path().read_bytes()
    print('PASS PDF Web Share file type, cancel, rejection, unsupported and fallback')


def test(browser, url, root):
    errors, requests = [], []
    assets = json.loads((root/'release.json').read_bytes())['files']
    # Exact screenshot values are safe only for the same source snapshot.
    original = all(assets.get(k+'.json','').startswith(digest) for k,digest in
                   [('cnp','251a1a6f'),('permits','47ea172f'),('eia','943f77c9')])
    def tab(link, width):
        p = browser.new_page(viewport={'width':width,'height':844}, has_touch=True,
            timezone_id='Asia/Hong_Kong', service_workers='block',
            color_scheme='dark' if width==320 else 'light')
        p.on('pageerror', lambda e:errors.append(str(e)))
        p.on('request', lambda req: requests.append(req.url))
        p.route('https://**/*',lambda route:route.abort())
        p.add_init_script("""(() => {
          Date.now=()=>Date.parse('2026-12-17T08:00:00+08:00')
          window.sent58=[]
          Object.defineProperties(navigator,{
            canShare:{configurable:true,value:v=>!!v.files && shareMode58!=='unsupported'},
            share:{configurable:true,value:async ({files})=>{
              sent58.push([files[0].type,files[0].size])
              if(shareMode58!=='ok')throw new DOMException('mock',shareMode58)
            }}
          })
          window.shareMode58='ok'
        })()""")
        p.set_default_timeout(26000)
        p.goto(link, wait_until='domcontentloaded')
        p.wait_for_function("searchReady&&!document.querySelector('#boot')")
        p.evaluate("chooseBase('simple');model.stars={test:{note:'NEVER_EXPORT'}};true")
        return p

    p = tab(url+'?private=NEVER_EXPORT', 390)
    p.click('#findAtlas')
    p.fill('#q','天盛苑')
    p.locator('button.placeItem').filter(has_text='天盛苑').first.tap()
    p.evaluate('pop.close();around(1000);District.summary();true')
    p.tap('#share41')
    dev = ready(p)
    assert p.input_value('#layout41')=='summary' and p.is_checked('#rail41')
    assert p.input_value('#pdfScope58')=='all' and not p.is_visible('#pages41')
    if assets.get('rail-osm.json','').startswith('df28ac4c'):
        assert all(x in dev for x in ('港深西部鐵路','廈村','930','570')), dev
    devlink = png(p)
    p.click('#settings55 > summary')
    p.uncheck('#rail41')
    off = ready(p)
    assert '港深西部鐵路' not in off and '廈村站' not in off
    p.check('#rail41')
    assert ready(p)==dev
    p.click('#settings55 > summary')
    p.tap('#work41')
    works = ready(p)
    assert not p.is_visible('#pages41') and '環評' in works
    assert not any(urlsplit(u).path.endswith(('pdf58.ttf','pdf-lib58.js','fontkit58.js','report58.js')) for u in requests)
    ids = [v.split('　')[0] for v in p.locator('#list41 b').all_text_contents()]
    assert len(ids)==len(set(ids))
    if original:
        for label in ('50 筆','環評另列 1 筆','12/17–12/24 2 筆','12/25–12/31 11 筆','2027/01/01 起 37 筆'):
            assert label in works,(label,works)
        assert len(ids)==51 and 'GW-RN1208-26' in ids and '1311408' in ids
    worklink = png(p)
    for href, caption in ((devlink,dev),(worklink,works)):
        q = tab(href,320)
        assert ready(q)==caption and q.input_value('#layout41')=='summary'
        assert not q.is_visible('#pages41')
        q.close()
    if len(ids)>4:
        # Re-open a v1 URL whose page number refers to the old four-row layout.
        old = {'a':p.evaluate('anchor.slice(0,3)'),'r':1000,
               's55':[1,0,0,0,191,1,0,'2026-12-17','','',0,len(ids),'legacy',3]}
        q = tab(url+'#atlas='+base64.urlsafe_b64encode(json.dumps(old).encode()).decode(),320)
        # The list is grouped by trade. The old QR still follows original image order.
        fifth = p.locator('#list41 [data-share-order="4"] b').text_content().split('　')[0]
        assert fifth in ids and fifth in ready(q) and q.input_value('#layout41')=='all'
        assert q.is_visible('#pages41') and q.text_content('#page55').startswith('第 2')
        q.close()
    print('PASS automatic rail, both summary QR round trips and v1 grouped link')

    # Reject only the lazy font request. The PNG must remain available for retry.
    failed = []
    def refuse(route):
        failed.append(route.request.url)
        route.abort()
    p.route('**/pdf58.ttf*',refuse)
    p.click('#pdfMake58')
    p.wait_for_function("!$('pdfMake58').disabled && $('pdfStatus58').textContent.trim()")
    assert failed and not p.is_visible('#pdfSave58'), p.inner_text('#pdfStatus58')
    assert png(p)==worklink
    p.unroute('**/pdf58.ttf*',refuse)
    count, text, links, raw = pdf(p, 'all')
    assert count>=3 and '天盛苑' in text
    assert '[U+' not in text, 'Missing glyph in the bundled Traditional Chinese font'
    if '港深西部鐵路' in dev:
        assert '港深西部鐵路' in text and '廈村' in text
    assert all(i in text for i in ids), [i for i in ids if i not in text]
    if original and assets.get('start.json','').startswith('6f0af1e3'):
        assert count==5
    if original:
        for s in ('2026-12-20','2026-12-22','2027-06-30','2027-12-31','AEIAR-027/1999'):
            assert s in text,s
    print('PASS blocked font, retry, searchable Chinese and all',len(ids),'record IDs')
    share(p,raw)
    p.select_option('#time41','end')
    ready(p)
    assert not p.is_visible('#pdfSave58')
    p.click('#settings55 > summary')
    p.uncheck('#eia41')
    ready(p)
    selected = [v.split('　')[0] for v in p.locator('#list41 b').all_text_contents()]
    if original:
        assert set(selected)=={'GW-RN1208-26','1311408'}
    _,text,_,_ = pdf(p,'current')
    assert all(i in text for i in selected)
    assert 'AEIAR-027/1999' not in text and '港深西部鐵路' not in text
    assert not any(i in text for i in set(ids)-set(selected) if len(i)>6)
    print('PASS current-only PDF honours date and layer changes')
    p.close()

    # Start a second area from a private watch. Freeze the first font fetch until
    # after cancellation so a delayed completion cannot leak the superseded export.
    p = tab(url,320)
    p.on('dialog', lambda d:d.accept())
    p.evaluate("anchor=['NEVER_EXPORT',22.434647,114.063414,'關注地區'];around(1000);District.summary();true")
    p.tap('#share41')
    assert '所選位置' in ready(p) and not p.is_checked('#qr41')
    png(p,False)
    pending,downloads=[],[]
    p.on('download', lambda d:downloads.append(d.suggested_filename))
    p.route('**/pdf58.ttf*',lambda route:pending.append(route))
    p.click('#pdfMake58')
    p.wait_for_selector('#pdfCancel58:visible')
    for _ in range(100):
        if pending:break
        p.wait_for_timeout(50)
    assert pending, 'lazy font not requested'
    p.click('#pdfCancel58')
    assert '取消' in p.text_content('#pdfStatus58')
    p.unroute('**/pdf58.ttf*')
    for route in pending:
        route.continue_()
    p.tap('#work41')
    ready(p)
    assert not downloads and not p.is_visible('#pdfSave58')
    count,_,links,_=pdf(p,'brief')
    assert count==1 and len(downloads)==1
    assert not any('#atlas=' in u or '22.434647' in u or '114.063414' in u for u in links)
    assert not any('NEVER_EXPORT' in u for u in requests if not u.startswith(url+'?private='))
    assert not errors,errors
    p.close()
    print('PASS mobile privacy, cancelled stale generation and private 1-page PDF')


if __name__=='__main__':
    root=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url='http://127.0.0.1:'+str(server.server_port)+'/'
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
                try:test(browser,url,root)
                finally:browser.close()
        finally:
            server.shutdown()
