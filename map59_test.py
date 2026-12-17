"""Exercise map links separately from poster links, including in-tab navigation."""
import base64
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import shutil
import sys
import threading
from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def verify(browser, url):
    errors = []
    def tab(href):
        page = browser.new_page(viewport={'width': 360, 'height': 800}, service_workers='block')
        page.route('https://**/*', lambda r: r.abort())
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.add_init_script("""localStorage.setItem('atlas.layers.30','{"label30":"compact","xpOn":false}')""")
        page.goto(href, wait_until='domcontentloaded')
        page.wait_for_function("searchReady&&!document.querySelector('#boot')")
        return page

    p = tab(url)
    expected = dict(xpOn=True, tdOn=False, mask=3, time='custom', **{'from':'2026-12-14', 'to':'2027-01-10'})
    p.evaluate('async state=>{model.stars={test:{note:"NEVER_EXPORT"}};await Work59.apply(state)}', expected)
    link = p.evaluate("share();$('linkText').value")
    plain = base64.urlsafe_b64decode(link.split('#atlas=')[1]+'===')
    assert b'NEVER_EXPORT' not in plain
    payload = json.loads(plain)
    assert payload['w59'] == [1, 3, 'custom', '2026-12-14', '2027-01-10']
    q = tab(link)
    q.wait_for_function('!!window.Works')
    assert q.evaluate('Work59.snapshot()') == expected
    assert q.locator('[data-kind59=water]').get_attribute('aria-checked') == 'true'
    assert q.locator('[data-kind59=drain]').get_attribute('aria-checked') == 'true'
    assert q.evaluate("share();$('linkText').value===''" ) is False
    q.evaluate("pop.close()")
    # Reject malformed contents before reset, including a mask on disabled permits.
    for state in ([1,1<<19,'now','',''],[0,1,'active','',''],[1,3,'bad','',''],
                  [1,0,'custom','2026-02-30',''],[1,3,'custom','2027-02-01','2027-01-30'],
                  [True,0,'active','',''],[1,0,'now','private','']):
        assert not q.evaluate('v=>{try{workLink59(v);return true}catch{return false}}',state)
    def navigate(data, check):
        raw = base64.urlsafe_b64encode(json.dumps(data,ensure_ascii=False).encode()).decode()
        q.evaluate("h=>{location.hash=h}", '#atlas='+raw)
        q.wait_for_function(check)
        assert q.evaluate("JSON.parse(localStorage.getItem('atlas.layers.30')).xpOn===false")
    navigate(dict(payload,w59=[2,0,'7','','']),"$('tdOn').checked&&!$('xpOn').checked&&$('xpTime').value==='7'")
    navigate(dict(payload,w59=[1,(1<<18)+1,'now','','']),"Work59.selected()===262145&&!$('tdOn').checked")
    navigate(dict(payload,w59=[0,0,'active','','']),"!$('xpOn').checked&&!$('tdOn').checked")
    del payload['w59']
    payload['z'] = 12.75
    navigate(payload, "Math.abs(map.getZoom()-12.75)<0.01")
    assert q.evaluate('Work59.selected()') == 0
    assert not errors, errors
    print('PASS map work selections, dates, visibility, invalid links, saved preferences and legacy maps')


if __name__ == '__main__':
    directory = sys.argv[1] if len(sys.argv)>1 else 'dist'
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=directory)) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                b = pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'), args=['--no-sandbox'])
                try: verify(b,'http://127.0.0.1:'+str(server.server_port)+'/')
                finally: b.close()
        finally: server.shutdown()
