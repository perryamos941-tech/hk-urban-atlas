"""Exercise packaged map and menu, including CNP-only and land-only outages."""
import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def exercise(browser, root, fault, width):
    url = 'https://atlas.invalid/'
    index = (root / 'index.html').read_text()
    start = json.loads((root / 'start.json').read_bytes())
    health = json.loads((root / 'health5.json').read_bytes())
    meta = start['p']['meta']
    for row in meta['sources'].values():
        row['status'] = 'ok'
    for row in health['sources']:
        if row['status'] == 'fallback':
            row['status'] = 'ok'
    for row in health['inventory']['lines']:
        row['stale'] = row['id'] == 'slope' and fault == 'land'
    health.pop('recovery', None)
    if fault == 'cnp':
        health['recovery'] = {'sources': {'cnp': dict(status='fallback', reason='gateway', failures=2,
            ok='2026-12-17T14:25:11+08:00', checked='2026-12-17T15:17:35+08:00',
            next='2026-12-17T15:47:35+08:00')}}
    files = {}
    for name, obj in [('start.json', start), ('health5.json', health)]:
        payload = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()
        digest = lambda data: hashlib.sha256(data).hexdigest()
        index = index.replace(digest((root / name).read_bytes()), digest(payload))
        files[name] = payload

    errors, checks = [], []

    def serve(route):
        req = urlsplit(route.request.url)
        if req.netloc != 'atlas.invalid':
            return route.abort()
        name = req.path.lstrip('/') or 'index.html'
        if name == 'index.html':
            return route.fulfill(body=index, content_type='text/html')
        if name == 'health5.json':
            checks.append(name)
            if fault == 'offline' and len(checks) <= 2:
                return route.abort()
        if name in files:
            return route.fulfill(body=files[name], content_type='application/json')
        if Path(name).name != name or not (root / name).is_file():
            return route.abort()
        return route.fulfill(path=root / name)

    p = browser.new_page(viewport=dict(width=width, height=805), has_touch=True,
                         service_workers='block', timezone_id='Asia/Hong_Kong')
    p.set_default_timeout(20000)
    p.clock.set_fixed_time(datetime.fromisoformat(meta['checked']))
    p.route('**/*', serve)
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.goto(url, wait_until='domcontentloaded')
    p.wait_for_function("searchReady && !document.querySelector('#boot')")
    p.evaluate("chooseBase('simple');true")
    if fault == 'offline':
        p.wait_for_function("$('atlasState').textContent==='更新狀態待核'")
    else:
        p.evaluate("Promise.all([Recovery513.data(),Recovery513.data()])")
        assert p.inner_text('#atlasState') == ('部分沿用舊資料' if fault else 'HK Urban Atlas')
    assert p.evaluate("$('findAtlas').scrollWidth<=$('findAtlas').clientWidth+2")
    p.evaluate("enabled=new Set(['bd']);$('eC').checked=true;moreMenu()")
    assert '已發佈' in p.inner_text('#reloadScope513')
    p.click('#coverage513')
    p.wait_for_selector('#inventory511')
    assert p.locator('#inventory511 a').count() == 9
    selected = p.text_content('#selected513')
    assert '屋宇署月報' in selected and '施工噪音許可證' in selected and '隔音屏障' not in selected
    if fault == 'cnp':
        assert '沿用上次資料' in selected and '最後成功 2026-12-17 14:25' in selected
    if fault in ('land', 'cnp'):
        assert '1 類' in p.inner_text('#recovery513 summary')
        p.click('#recovery513 summary')
        info = p.inner_text('#recovery513')
        if fault == 'cnp':
            for txt in ['施工噪音許可證', '上游服務', '連續 2 次', '14:25', '15:17', '最早重試', '15:47']:
                assert txt in info, info
        else:
            assert '政府斜坡加固' in info and '時間待定' in info
        p.evaluate("theme('dark');true")
        p.locator('#inventory511 summary').click()
    else:
        assert p.locator('#recovery513').count() == 0
        assert p.inner_text('#atlasState') == 'HK Urban Atlas'
    assert p.evaluate("pop.scrollWidth<=pop.clientWidth+2")
    assert not errors, errors
    assert len(checks) == (3 if fault == 'offline' else 1), checks
    p.close()
    print('PASS health, scoped reload, single catalogue load, responsive', width, fault or 'normal')


if __name__ == '__main__':
    base = Path(sys.argv[1] if len(sys.argv) > 1 else 'dist')
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),
                               args=['--no-sandbox'])
        for scenario, w in [('cnp', 320), ('land', 390), ('offline', 360), ('', 1280)]:
            exercise(b, base, scenario, w)
        b.close()
