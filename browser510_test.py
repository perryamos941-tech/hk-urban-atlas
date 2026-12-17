"""V0.5.10 downloaded reports checked against raw local sources, including dates."""
from functools import lru_cache, partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import io
import json
import re
import shutil
import sys
import threading
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from pypdf import PdfReader
from pyproj import Transformer
from shapely.geometry import Point, shape
from shapely.ops import transform

from browser58_test import Quiet, pdf, png, ready
from browser59_test import DAY, GENERATED, decoded, expected, fit, ids, stamps


def compact(text):
    return ''.join(text.split())


def intervals(root, centre, ref):
    """Keep only segments in this circle on this date, not all rows sharing an ID."""
    y, x = centre
    project = Transformer.from_crs(4326, 2326, always_xy=True).transform
    origin = Point(project(x, y))
    def read(k):
        return json.loads((root/(k+'.json')).read_bytes())
    @lru_cache(None)
    def part(k):
        return dict(read(k)['items'])
    dates = {}
    for r in read('permits')['groups']:
        if r['id'] not in ref['permits'] or not r['start'] <= DAY <= r['end']:
            continue
        if any(origin.distance(transform(project,shape(g))) <= 1000 for g in part(r['part'])[r['key']]):
            dates.setdefault(r['id'],set()).add((r['start'],r['end']))
    for r in read('cnp')['rows']:
        if r['id'] in ref['cnp'] and r['start'] <= DAY <= r['end']:
            dates.setdefault(r['id'],set()).add((r['start'],r['end']))
    assert set(dates)==ref['cnp']|ref['permits']
    return dates


def inspect_pdf(raw, ref, dates, source, projects, original, original_dev):
    doc = PdfReader(io.BytesIO(raw))
    assert doc.metadata.creation_date==GENERATED
    pages = []
    dest = []
    hrefs = []
    for pg in doc.pages:
        t = pg.extract_text()
        stamps(t, GENERATED)
        pages.append(compact(t))
        for ann in pg.get('/Annots', []):
            data = ann.get_object()
            action = data.get('/A', {})
            if action.get('/URI'):
                hrefs.append(str(action['/URI']))
            target = data.get('/Dest') or action.get('/D')
            if target:
                assert target[1]=='/XYZ' and 0<float(target[3])<=float(pg.mediabox.height)
                dest.append(target[0].idnum)
    text = ''.join(pages)
    assert 'NEVER_EXPORT' not in text and '[U+' not in text and not re.search('p-[a-f0-9]{24}',text)
    for reg in ref['eia']:
        assert reg in text
    # The same code can occur on the cover and in the table. Read only the
    # searchable table rows and require every retained date in its own row.
    detail = ''.join(t for t,pg in zip(pages,doc.pages) if not pg.images)
    codes = re.compile('|'.join(map(re.escape,sorted(dates,key=len,reverse=True))))
    found = list(codes.finditer(detail))
    assert len(found)==len(dates) and {s.group() for s in found}==set(dates)
    for n,match in enumerate(found):
        section = detail[match.end():found[n+1].start() if n+1<len(found) else None]
        for start,end in dates[match.group()]:
            assert start+'至'+end in section,(match.group(),start,end,section[:220])
    urls = [h for h in hrefs if '#atlas=' in h and 'id' in decoded(h)]
    assert {decoded(h)['id'] for h in urls}==set(projects)
    assert len(urls)==len(projects)
    for h in urls:
        rec = decoded(h)
        assert set(rec)=={'id'}
        row = source[rec['id']]
        if row.get('url','').startswith('https://') and urlsplit(row['url']).hostname.endswith('.gov.hk'):
            assert row['url'] in hrefs, row['url']
        for field in ('start','period'):
            if row.get(field):
                assert row[field] in detail, (rec['id'],field,row[field])
        for month,_ in row.get('events',[]):
            assert month in detail, (rec['id'],month)
    if original:
        assert len(dates)==50 and sum(map(len,dates.values()))==53
        assert len(dest)==2, dest
        for key,code,where in [('PP-RN0053-26','N24','東南約580米'),('1353492','X05','北約180米')]:
            assert any(key in t and code in t and where in t and pg.indirect_reference.idnum in dest
                       for t,pg in zip(pages,doc.pages)), (key,code,where,dest)
        for word in ['洪水橋','天河路','撞擊式打樁','AEIAR-027/1999','歷史環評']:
            assert word in text,word
    if original_dev:
        assert len(urls)==11
        for word in ['HY/2022/15','HY/2021/10','CE15/2017(HY)','2022-23','2027-28','2025-11','2024-07']:
            assert word in detail,word
        assert 'ProvisionofUniversalAccessibilityFacilities' not in detail
    print('PASS searchable report:',len(dates),'permits,',sum(map(len,dates.values())),
          'date ranges,',len(dest),'internal links and',len(urls),'project links')
    return urls


def test(browser, url, root):
    assets = json.loads((root/'release.json').read_bytes())['files']
    original = all(assets[k+'.json'].startswith(v) for k,v in
                   [('cnp','251a1a6f'),('permits','47ea172f'),('eia','943f77c9')])
    original_dev = assets['projects.json'].startswith('47044851')
    source = {r['pid']:r for r in json.loads((root/'projects.json').read_bytes())['records']}
    errors=[]
    def tab(width=390,link=url):
        p=browser.new_page(viewport={'width':width,'height':844},has_touch=True,
                           service_workers='block',timezone_id='Asia/Hong_Kong')
        p.clock.set_fixed_time(GENERATED)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.route('https://**/*',lambda route:route.abort())
        p.add_init_script("""(()=>{
          const paint=CanvasRenderingContext2D.prototype.fillText,save=HTMLCanvasElement.prototype.toBlob
          CanvasRenderingContext2D.prototype.fillText=function(s,x,y,...args){
            if(this.canvas.width===1200 || this.canvas.width===1920)
              (this.canvas.labels510??=[]).push([String(s),x,y])
            return paint.call(this,s,x,y,...args)
          }
          HTMLCanvasElement.prototype.toBlob=function(...args){
            if(this.labels510)window.draw510=this.labels510
            return save.apply(this,args)
          }
        })()""")
        p.set_default_timeout(45000)
        p.goto(link,wait_until='domcontentloaded')
        p.wait_for_function("searchReady&&!document.querySelector('#boot')")
        p.evaluate("chooseBase('simple');model.stars={demo:{note:'NEVER_EXPORT'}};true")
        return p

    def painted(p):
        labels=p.evaluate('draw510')
        text=' '.join(row[0] for row in labels)
        stamps(text,GENERATED)
        assert any('天盛苑' in s and y<180 for s,x,y in labels)
        assert any('天盛苑' in s and y>180 for s,x,y in labels)
        return compact(text)

    def settings(p):
        if not p.evaluate("document.getElementById('settings55').open"):
            p.click('#settings55 > summary')

    p=tab()
    p.click('#findAtlas')
    p.fill('#q','天盛苑')
    p.locator('button.placeItem').filter(has_text='天盛苑').first.tap()
    p.evaluate('pop.close();around(1000);District.summary();true')
    centre=p.evaluate('anchor.slice(1,3)')
    projects=p.evaluate('shown.map(r=>r.pid)')
    ref=expected(root,centre,1000)
    dates=intervals(root,centre,ref)
    p.tap('#share41')
    ready(p)
    dev=painted(p)
    if original_dev:
        assert all(term in dev for term in ['2022-23','2027-28','天水圍公眾街市']), dev
    p.tap('#work41')
    ready(p)
    assert ids(p)==set.union(*ref.values())
    assert p.input_value('#age510')=='all'
    assert '天盛苑' in p.get_attribute('#zoom41','aria-label')
    p.tap('#zoom41')
    p.wait_for_selector('#full55 img')
    p.tap('#fit55')
    p.tap('#close55')
    p.wait_for_selector('#full55',state='detached')
    assert p.get_attribute('#zoom41','aria-expanded')=='false'
    settings(p)
    for layout in ['p','w','p']:
        if layout!=p.input_value('#size41'):
            p.select_option('#size41',layout)
            ready(p)
        text=painted(p)
        if original:
            for term in ['N24','X05','打樁','180','580','2026-12-16至2027-06-15',
                         '2025-09-01至2026-12-31','歷史環評','1999']:
                assert term in text,(term,text)
    print('PASS visible callouts and full dates in portrait and landscape, centre names and zoom')
    count,text,links,raw=pdf(p,'all')
    hrefs=inspect_pdf(raw,ref,dates,source,projects,original,original_dev)
    q=tab(320)
    for href in hrefs:
        q.evaluate('s=>location.hash=s',urlsplit(href).fragment)
        q.wait_for_function('id=>focusId===id&&!detail.hidden',arg=decoded(href)['id'])
    q.close()
    count,brief,links,raw=pdf(p,'brief')
    assert count==1 and len(PdfReader(io.BytesIO(raw)).pages[0].images)==1
    assert not any('id' in decoded(u) for u in links if '#atlas=' in u)
    if original:
        assert '2026-12-16至2027-06-15' in compact(brief) and '2025-09-01至2026-12-31' in compact(brief)
    print('PASS project links actually open and one-page PDF')
    for age in ['5','10','all']:
        p.select_option('#age510',age)
        ready(p)
        fit(p)
        year=int(DAY[:4])
        eia={reg for reg in ref['eia'] if age=='all' or
             (reg[-4:].isdigit() and year-int(age)<int(reg[-4:])<=year)}
        assert ids(p)==ref['permits']|ref['cnp']|eia
        link=png(p)
        q=tab(320,link)
        ready(q)
        assert q.input_value('#age510')==age
        assert ids(q)==ids(p)
        q.close()
    print('PASS 5/10/all EIA filters and QR round trips')
    p.close()
    p=tab(360)
    p.on('dialog',lambda d:d.accept())
    p.evaluate("anchor=['NEVER_EXPORT',22.434647,114.063414,'關注地區'];around(1000);District.summary();true")
    p.tap('#share41')
    ready(p)
    assert not p.is_checked('#qr41')
    _,text,links,_=pdf(p,'all')
    assert '所選位置' in text
    assert not any('#atlas=' in u or '22.434647' in u or '114.063414' in u for u in links)
    p.close()
    assert not errors,errors
    print('PASS private report contains neither map nor project fragments')


if __name__=='__main__':
    root=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
                try:test(browser,'http://127.0.0.1:'+str(server.server_port)+'/',root)
                finally:browser.close()
        finally:
            server.shutdown()
