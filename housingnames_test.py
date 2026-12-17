"""Check reviewed names, ambiguity, location and filtered project search."""
import copy
import json
import shutil
import sys
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

import housingnames
from map59_test import Quiet


def checks(base):
    sample = dict(origin='ha', category='ha', label='九龍城區 · 資助出售房屋',
                  title='啟德2B1號地盤', url=housingnames.HKHS, g=[], aliases=['Kai Tak Area 2B1'])
    ambiguous = [dict(sample, pid='a'), dict(sample, pid='b')]
    housingnames.apply(ambiguous)
    assert not any('nameNotice' in r for r in ambiguous)
    unrelated = [dict(sample, **v) for v in [dict(origin='ho'), dict(missing=True),
                 dict(title='啟德2B11號地盤'), dict(title='啟德2B1號地盤（其他名稱）'),
                 dict(url='https://invalid.example/'), dict(label='九龍城區 · 公共租住房屋')]]
    housingnames.apply(unrelated)
    assert not any('nameNotice' in r for r in unrelated)
    renamed = [dict(sample, title='翱然', aliases=['HEMMA SKY'])]
    housingnames.apply(renamed)
    assert renamed[0]['nameNotice']['sourceTitle'] == '翱然'
    assert sample['title'] in renamed[0]['aliases']
    original = copy.deepcopy(renamed)
    housingnames.apply(renamed)
    assert renamed == original

    records = json.loads((base/'projects.json').read_bytes())['records']
    initial = json.loads((base/'start.json').read_bytes())['p']['records']
    assert len(records) == len(initial)
    for note in housingnames.NOTICES:
        matches = [r for r in records if r.get('nameNotice', {}).get('name') == note['name']]
        assert len(matches) == 1, note['name']
        row = matches[0]
        assert row['url'] == housingnames.HKHS and row['title'].startswith(note['name'])
        assert row['nameNotice']['url'] == housingnames.NEWS+str(note['ref'])
        assert note['site'] in row['title'] and note['english'] in row['aliases']
        assert [r for r in initial if r['pid'] == row['pid']] == [
            {k:v for k,v in row.items() if k not in ('url','publisher')}]
    print('PASS exact site and bilingual fallback, ambiguous and inactive records skipped, stable project IDs')
    return next(r for r in records if r.get('nameNotice', {}).get('name') == '翱然')


def verify(browser, url, row, width):
    errors = []

    def tab(href):
        t = browser.new_page(viewport=dict(width=width, height=825), service_workers='block')
        t.on('pageerror', lambda e: errors.append(str(e)))
        t.route('https://**/*', lambda r:r.abort())
        t.goto(href, wait_until='domcontentloaded')
        t.wait_for_function("searchReady&&!document.querySelector('#boot')")
        t.evaluate("chooseBase('simple');true")
        return t

    p = tab(url)
    p.click('#findAtlas')
    for query in ['Hemma Sky', '啟德第2B區1號用地', '啟德2B1', '3 Muk Lai Street',
                  '沐禮街3號', '啟德翱然', '房協 翱然', '翱然']:
        p.fill('#q', query)
        assert p.locator('#results .listitem').count() == 1, query
        assert row['title'] in p.inner_text('#results .listitem')
        assert '翱然' in p.locator('#results .placeItem').first.inner_text(), query
        assert p.evaluate("$('results').scrollWidth<=$('results').clientWidth+2")
    p.click('#results .listitem')
    assert p.evaluate('focusId') == row['pid']
    for txt in ['Hemma Sky','沐禮街3號','臨時門牌',row['period'],row['nameNotice']['date']]:
        assert txt in p.inner_text('#detail'), txt
    assert row['nameNotice']['url'] in p.locator('#detail a').evaluate_all('a=>a.map(b=>b.href)')
    p.click('#shareBtn')
    link = p.input_value('#linkText')
    q = tab(link)
    q.wait_for_function('id=>focusId===id', arg=row['pid'])
    assert row['title'] in q.inner_text('#detail')
    q.evaluate("closeD(); enabled.delete('ha'); tab(1); true")
    q.fill('#q','翱然')
    assert q.locator('#results .listitem').count() == 0
    q.click('.housingBeyond')
    assert q.evaluate('focusId') == row['pid'] and not q.evaluate("enabled.has('ha')")
    q.evaluate("closeD(); tab(1); true")
    q.fill('#q','Hemma Sky')
    q.locator('#results .placeItem').first.click()
    name,y,x = q.evaluate('anchor.slice(0,3)')
    assert name == '翱然' and [x,y] == row['g'][0]['coordinates']
    assert not errors, errors
    q.close()
    p.close()
    print('PASS HKHS name, address, original site, filter override, point and share',width)


if __name__ == '__main__':
    root = Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    row = checks(root)
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as http:
        threading.Thread(target=http.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),
                                             args=['--no-sandbox'])
                try:
                    for w in [320,390,1280]:
                        verify(browser,'http://127.0.0.1:'+str(http.server_port)+'/',row,w)
                finally:
                    browser.close()
        finally:
            http.shutdown()
