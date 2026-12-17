"""Offline Chromium regression for observed permit dates, stale counts and notices."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


DAY = '2026-12-17'
NOW = datetime.fromisoformat(DAY + 'T15:33:00+08:00')
URL = 'https://atlas.test/'
INCIDENT = '9d2a64bb58dae476b2ca36e4426a009e00297e11004d39f0b83dfef0882770d9'


def encode(snapshot):
    return json.dumps(snapshot, ensure_ascii=False, separators=(',', ':')).encode()


def check(root):
    cnp = (root / 'cnp.json').read_bytes()
    source = json.loads(cnp)
    index = (root / 'index.html').read_text()
    token = sha256(cnp).hexdigest()
    assert token in index
    errors = []

    def visit(snapshot, at=NOW):
        data = encode(snapshot) if snapshot else cnp
        html = index.replace(token, sha256(data).hexdigest())

        def route(request):
            url = request.request.url
            name = Path(urlsplit(url).path).name or 'index.html'
            if not url.startswith(URL):
                return request.abort()
            if name == 'index.html':
                return request.fulfill(body=html, content_type='text/html')
            if name == 'cnp.json':
                return request.fulfill(body=data, content_type='application/json')
            path = root / name
            return request.fulfill(path=path) if path.is_file() else request.abort()

        p = context.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.route('**/*', route)
        p.clock.set_fixed_time(at)
        p.goto(URL, wait_until='domcontentloaded')
        p.wait_for_function("window.deckReady && !document.querySelector('#boot')")
        p.evaluate("""()=>{
          chooseBase('simple');clearArea();zone.value='';
          window.testAlerts=[];alertText=s=>testAlerts.push(s)
        }""")
        return p

    def select(p, kind='new', pile=False):
        return p.evaluate("""async ([k,pile])=>{
          const f=Env.shareFilters();f[4]=k;f[6]=true;f[7]=false;f[8]=pile
          await Env.applyFilters(f)
          return [$('eRows').textContent,$('eRows').dataset.cnp,$('eStatus').textContent,Env.shareFilters()[4]]
        }""", [kind, pile])

    def watch(p):
        return p.evaluate("""async()=>{
          model.areas=[{x:114.1,y:22.4,r:500}]
          localStorage.setItem('hk24.watch','true')
          await Promise.all([Env.alerts(),Env.alerts()]);await Env.alerts()
          return [$('epAlerts').textContent,testAlerts.filter(x=>x.includes('關注範圍')),
                  JSON.parse(localStorage.getItem('hk24.seen')||'[]')]
        }""")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'), args=['--no-sandbox'])
        context = browser.new_context(viewport=dict(width=390, height=844), has_touch=True,
                                      is_mobile=True, timezone_id='Asia/Hong_Kong', service_workers='block')
        p = visit(None)
        day = source['ok']
        if day <= DAY:
            live = sum(r['start'] <= DAY <= r['end'] for r in source['rows'])
            recent = sum(r.get('new', False) and '2026-12-11' <= r['first'] <= day and DAY <= r['end']
                         for r in source['rows'])
            if token == INCIDENT:
                assert (live, recent) == (2014, 49)
            for kind, value in [('now', live), ('new', recent)]:
                text, badge, _, key = select(p, kind)
                assert key == kind
                if value:
                    assert str(value)+' 張' in badge and badge in text, (kind, value, text)
            print('PASS released CNP snapshot, effective and recent', live, recent)
        p.close()
        # Restore only the older metadata if the current rows match the original
        # incident byte-for-byte. No copy of any address list is committed.
        replay = dict(source, status='fallback')
        replay.pop('okAt', None)
        replay.pop('baseline', None)
        if sha256(encode(replay)).hexdigest() == INCIDENT:
            p = visit(replay)
            p.click('#mobile button:text-is("圖層")')
            p.click('[data-deck=eC]')
            p.wait_for_function("$('eStatus').textContent.includes('CNP')")
            assert '已知 2014 張' in p.inner_text('[data-deck=eC]')
            p.click('#filters30')
            p.select_option('#eTime', 'new')
            p.click('#filter')
            p.wait_for_function("$('eRows').dataset.cnp.includes('已知 49 張')")
            assert '舊資料' in p.inner_text('[data-deck=eC]') and DAY in p.inner_text('#status30')
            p.click('#epLayers summary')
            p.click('#eRows')
            p.click('#epMore')
            ids = p.locator('#epMatches [data-env]').evaluate_all('rows=>rows.map(r=>r.dataset.env)')
            expected = {r['id'] for r in replay['rows']
                        if r['new'] and '2026-12-11' <= r['first'] <= DAY <= r['end']}
            assert len(ids) == len(expected) == 49 and set(ids) == expected
            assert p.evaluate('pop.scrollWidth<=pop.clientWidth+2')
            print('PASS SHA-256 incident replay 390px · 2014 valid · 49 known additions, matching IDs')
            # The following simulated snapshots install their own time precision
            # before the first download. Avoid auto-loading the previous selection.
            p.evaluate("localStorage.removeItem('atlas.layers.30')")
            p.close()
        # Deterministic seven-day edges, expiry, prior observations and a future row.
        base = dict(first=DAY, start='2026-12-15', end='2026-12-22', issue='2026-12-14',
                    x=114.1, y=22.4, new=True, title='測試工程', kind='一般建築工程')
        rows = [dict(base, id='GW-T'+str(i), **changes) for i, changes in enumerate([
            {}, dict(first='2026-12-11'), dict(first='2026-12-10', x=114.2),
            dict(end='2026-12-16'), dict(new=False), dict(first='2026-12-18')])]
        stale = dict(source, rows=rows, ok=DAY, checked=DAY, status='fallback', baseline=True)
        stale.pop('okAt', None)
        p = visit(stale)
        p.evaluate("""()=>{window.Recovery513={...window.Recovery513,
          data:async()=>({sources:{cnp:{ok:'2026-12-17T06:25:11Z'}}})}}""")
        text, badge, status, _ = select(p)
        assert '已知 2 張' in badge and '舊資料' in text and '最後成功 '+DAY+' 14:25 HKT' in status
        p.evaluate("localStorage.setItem('hk24.seen',JSON.stringify(['GW-T1']))")
        alert, pushed, seen = watch(p)
        assert '暫停' in alert and not pushed and seen == ['GW-T1']
        p.evaluate("$('epAlerts').click()")
        p.wait_for_selector('#workspace[open]')
        assert '標記已讀' not in p.inner_text('#workspace') and '保留' in p.inner_text('#workspace')
        assert p.locator('#epMatches [data-env]').count() == 1
        assert p.locator('#epMatches [data-env]').first.get_attribute('data-env') == 'GW-T0'
        assert p.evaluate("localStorage.getItem('hk24.announced')") is None
        p.evaluate("pop.close()")
        text, badge, _, _ = select(p, pile=True)
        assert '暫未能核實' in badge and '0 張' not in text
        p.evaluate('Env.list()')
        assert '暫未能核實' in p.inner_text('#workspace') and ' · 0' not in p.inner_text('#workspace')
        p.close()
        p = visit(dict(stale, ok=''))
        text, _, status, _ = select(p)
        assert '暫未能核實' in text and '日期待核實' in status
        p.close()
        p = visit(stale, datetime.fromisoformat('2026-12-24T00:00:01+08:00'))
        text, _, status, _ = select(p)
        assert '暫未能核實' in text and '7 日前' in status
        p.close()
        print('PASS stale day, expired, seven-day boundary, empty filters and watch pause')
        fresh = dict(stale, status='ok')
        for first in (dict(fresh, baseline=False), dict(fresh, baseline=None, rows=[dict(base, id='GW-X', new=False)])):
            p = visit(first)
            text, badge, status, _ = select(p)
            assert '暫未能核實' in badge and '0 張' not in text and '暫停' in status
            p.evaluate('Env.summary()')
            assert '暫未能核實' in p.inner_text('#workspace')
            alert, pushed, seen = watch(p)
            assert '暫停' in alert and not pushed and seen == ['GW-T1']
            p.close()
        p = visit(fresh)
        assert '2 張' in select(p)[0]
        assert '0 張' in select(p, pile=True)[0]
        alert, pushed, seen = watch(p)
        assert '1 張未讀' in alert and len(pushed) == 1 and seen == ['GW-T1']
        p.close()
        p = visit(stale)
        alert, pushed, seen = watch(p)
        assert '暫停' in alert and not pushed and seen == ['GW-T1']
        p.close()
        p = visit(fresh)
        alert, pushed, seen = watch(p)
        assert '1 張未讀' in alert and not pushed and seen == ['GW-T1']
        p.evaluate("$('epAlerts').click()")
        p.get_by_text('以上全部標記已讀', exact=True).click()
        alert, pushed, seen = watch(p)
        assert not pushed and '0 張未讀' in alert and set(seen) == {'GW-T0','GW-T1'}
        p.close()
        p = visit(dict(fresh, rows=rows+[dict(base, id='GW-T6')]))
        alert, pushed, seen = watch(p)
        assert '1 張未讀' in alert and len(pushed) == 1 and '1 張' in pushed[0]
        assert set(seen) == {'GW-T0','GW-T1'}
        assert not errors, errors
        browser.close()
    print('PASS recovery preserves unread, avoids repeated notices and respects explicit reads')


if __name__ == '__main__':
    check(Path(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
