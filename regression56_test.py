"""End-to-end upgrades: real 0.5.5 receipt, backups, isolated users and offline planning."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import sys
import threading

from playwright.sync_api import sync_playwright

# Published first group of the 500 m 天御 poster. Do not regenerate with the new codec.
RECEIPT = ('#atlas=eyJhIjpbIuWkqeW-oSIsMjIuMjgyNDk1LDExNC4xNDg4OF0sInIiOjUwMCwiczU1IjpbMSwwLD'
           'AsMCwxOTEsMCwwLCIyMDI2LTEyLTE2IiwiIiwiIiwwLDM0LCIxdGFtbGszIiwzXX0=')
CASE = 'A/YL/263'
ROUTE = '#case56=A%2FYL%2F263'
PRIVATE = ('note-56-私人', 'folder-56-私人', 'area-56-私人', 'search-56-私人')


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_legacy(p):
    p.wait_for_function("!$('output41').hidden && $('img41').naturalWidth === 1200")
    assert p.evaluate('[anchor.slice(0,3),radiusM]') == [['天御', 22.282495, 114.14888], 500]
    assert p.get_attribute('#work41', 'aria-pressed') == 'true'
    assert p.is_checked('#cnp41') and p.is_checked('#permits41') and p.is_checked('#eia41')
    assert '基準日 2026-12-16' in p.inner_text('#restore55')
    # Later releases are allowed to correct or remove records for that date.
    if len(p.locator('#list41 b').all_inner_texts()) != 34:
        assert '資料或結果已變' in p.inner_text('#restore55')
    print('PASS legacy work QR restores the exact point and absolute day across dates')


def card(p):
    p.tap('#shareCase56')
    p.wait_for_function("$('image56')?.naturalWidth === 1200")
    caption = p.text_content('#captionCase56')
    assert CASE in caption and '地盤位置待核' in caption
    assert not any(key in caption for key in PRIVATE)
    # Hash the actual rendered pixels via the browser. No use of real clipboard or share services.
    pixels = p.evaluate("""async () => {
        const c=document.createElement('canvas'), im=$('image56')
        c.width=im.naturalWidth; c.height=im.naturalHeight
        const x=c.getContext('2d')
        x.drawImage(im,0,0)
        return [...new Uint8Array(await crypto.subtle.digest('SHA-256',
            x.getImageData(0,0,c.width,c.height).data))]
    }""")
    p.tap('#backCase56')
    return caption, pixels


def backup(p):
    # A real follow and a local bookmark, private area and recent search.
    p.tap('#follow44')
    assert p.inner_text('#follow44') == '取消關注'
    pid = p.evaluate("""() => {
        const r=data.find(r=>['plan','forecast'].includes(r.phase))
        star(r)
        return r.pid
    }""")
    p.fill('#memo', PRIVATE[0])
    p.fill('#folder', PRIVATE[1])
    p.tap('#saveStar')
    p.evaluate('editArea()')
    p.fill('#wName', PRIVATE[2])
    p.select_option('#wR', '500')
    p.tap('#watchForm .primary')
    p.evaluate('t=>{remember(t);moreMenu()}', PRIVATE[3])
    with p.expect_download() as f:
        p.tap('#exportBtn')
    payload = f.value.path().read_bytes()
    state = json.loads(payload)
    assert state['stars'][pid]['note'] == PRIVATE[0]
    assert state['stars'][pid]['group'] == PRIVATE[1]
    assert state['areas'][0]['name'] == PRIVATE[2] and state['areas'][0]['r'] == 500
    assert CASE in state['planning'] and state['recent'] == []
    return payload


def restore(p, payload):
    # Import into a different, initially blank profile with Plan44 already loaded.
    assert p.evaluate("!Object.keys(model.stars).length && !Object.keys(PlanEntry.follows()).length")
    p.evaluate('moreMenu()')
    dialogs = []

    def handle(d):
        dialogs.append(d.type)
        d.accept()

    p.on('dialog', handle)

    def upload(data):
        p.set_input_files('#upload', dict(name='backup.json', mimeType='application/json', buffer=data))

    upload(payload)
    p.wait_for_selector('#saved5')
    p.tap('#saved5')
    p.tap('[data-case="'+CASE+'"]')
    assert p.inner_text('#follow44') == '取消關注'
    # A broken planning section must not overwrite any existing favourites.
    p.evaluate('moreMenu()')
    with p.expect_event('dialog'):
        upload(json.dumps(dict(json.loads(payload), stars={}, areas=[], planning={'?':'bad'})).encode())
    assert dialogs == ['confirm','alert'], dialogs
    p.remove_listener('dialog', handle)
    prefs = p.evaluate('[model.stars,model.areas,PlanEntry.follows()]')
    record = json.loads(payload)
    assert prefs == [record['stars'],record['areas'],record['planning']]
    print('PASS favourites, area and planning follow restored, invalid backup refused')
    return prefs


def offline(ctx, p, href, prefs, clean):
    # The default code-only worker must hand over to the opt-in verified snapshot.
    p.wait_for_function("navigator.serviceWorker.controller?.scriptURL.endsWith('/sw.js')")
    p.tap('#offline5')
    p.wait_for_function("!$('offline5').disabled", timeout=70000)
    assert '已儲存' in p.inner_text('#offline5')
    p.wait_for_function("navigator.serviceWorker.controller?.scriptURL.endsWith('/offline5.js')")
    ctx.set_offline(True)
    p.goto(href, wait_until='domcontentloaded')
    p.reload(wait_until='domcontentloaded')
    p.wait_for_selector('#follow44')
    assert p.inner_text('#follow44') == '取消關注'
    assert p.evaluate('[model.stars,model.areas,PlanEntry.follows()]') == prefs
    assert card(p) == clean, 'Planning text or pixels changed with private context'
    print('PASS private notes excluded from shared caption, link and PNG during offline reload')
    p.evaluate("""async () => {
        pop.close()
        chooseBase('simple')
        const groups=await PlanEntry.go('index56')
        const g=groups.find(g=>g.name==='大旗嶺' && g.rows.some(r=>r[0]==='A/YL/263'))
        map.setView([g.lat,g.lng],17,{animate:false})
        window.Deck??=initDeck()
        Future56.set(3)
    }""")
    p.locator('#map .name56').filter(has_text='大旗嶺').first.tap()
    p.select_option('#use54', value='安老')
    assert p.get_attribute('#allDates56','aria-pressed')=='true'
    if prefs[2][CASE] < '2024-12-20':
        p.tap('#early56')
    item = p.locator('#list54 [data-case="'+CASE+'"]')
    while not item.count() and p.locator('#more54').count():
        p.tap('#more54')
    item.tap()
    assert p.inner_text('#follow44') == '取消關注'
    print('PASS worker takeover, offline future layer, locality records, historical decisions and saved state')


def run(url):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),
                                   args=['--no-sandbox'])
        errors=[]

        def load(hash_):
            ctx=browser.new_context(viewport={'width':390,'height':844}, has_touch=True,
                                    timezone_id='Asia/Hong_Kong')
            ctx.route('https://**/*', lambda r:r.abort())
            p=ctx.new_page()
            p.set_default_timeout(22000)
            p.on('pageerror', lambda e:errors.append(str(e)))
            p.add_init_script("Date.now=()=>Date.parse('2026-12-20T08:00:00+08:00')")
            p.goto(url+hash_, wait_until='domcontentloaded')
            p.wait_for_function("searchReady&&!document.querySelector('#boot')")
            p.evaluate("chooseBase('simple');true")
            return ctx,p

        ctx,p=load(RECEIPT)
        check_legacy(p)
        ctx.close()
        ctx,p=load(ROUTE)
        clean=card(p)
        href=clean[0].splitlines()[-1]
        assert href.startswith(url+ROUTE+'@')
        payload=backup(p)
        ctx.close()
        ctx,p=load(ROUTE)
        p.wait_for_selector('#follow44')
        prefs=restore(p,payload)
        offline(ctx,p,href,prefs,clean)
        assert not errors,errors
        ctx.close()
        browser.close()


if __name__=='__main__':
    dist=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(dist))) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run('http://127.0.0.1:'+str(server.server_port)+'/')
        finally:
            server.shutdown()
