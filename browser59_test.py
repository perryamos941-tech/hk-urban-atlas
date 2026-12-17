"""V0.5.9 release checks. Dates, radius, category counts and recipients are independent of OS time."""
from datetime import datetime
from functools import lru_cache, partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import base64
import json
import re
import shutil
import sys
import threading

from playwright.sync_api import sync_playwright
from pypdf import PdfReader
from pyproj import Geod, Transformer
from shapely.geometry import Point, shape
from shapely.ops import transform

from browser58_test import Quiet, png, ready

DAY = '2026-12-17'
GENERATED = datetime.fromisoformat(DAY + 'T11:15:00+08:00')
REOPENED = datetime.fromisoformat('2026-12-18T00:12:00+08:00')
MIXED = {'1324517', '1324518'}


def expected(root, centre, radius, kinds=()):
    """Calculate reference IDs from source files before consulting the rendered UI."""
    y, x = centre
    project = Transformer.from_crs(4326, 2326, always_xy=True).transform
    origin = Point(project(x, y))
    sphere = Geod(a=6371000, b=6371000)
    def read(k):
        return json.loads((root/(k+'.json')).read_bytes())
    @lru_cache(None)
    def part(k):
        return dict(read(k)['items'])
    result = {k:set() for k in ('permits','cnp','eia')}
    for r in read('permits')['groups']:
        if not r['start'] <= DAY <= r['end']:
            continue
        w,s,e,n = r['bounds']
        if w>x+0.1 or e<x-0.1 or s>y+0.1 or n<y-0.1:
            continue
        # Include explicitly named compound jobs even if their primary code is utility.
        tags = {r['cat']}
        text = r['title'].upper()
        if 'WATERMAINS CONNECTION' in text or 'WATER MAINS CONNECTION' in text or 'WATER PIPE CONNECTION' in text:
            tags.add('water')
        if 'SEWERAGE' in text or 'DRAINAGE' in text:
            tags.add('drain')
        if kinds and not tags.intersection(kinds):
            continue
        if any(origin.distance(transform(project,shape(g)))<=radius for g in part(r['part'])[r['key']]):
            result['permits'].add(r['id'])
    for k in ('cnp','eia'):
        for r in read(k)['rows']:
            if r.get('wide') or r.get('missing'):
                continue
            if k=='cnp' and not r['start'] <= DAY <= r['end']:
                continue
            if sphere.inv(x,y,r['x'],r['y'])[2]<=radius:
                result[k].add(r['reg'] if k=='eia' and r.get('reg') else r['id'])
    return result


def ids(p):
    seq = [v.split('　')[0] for v in p.locator('#list41 b').all_text_contents()]
    assert len(seq)==len(set(seq)), 'Duplicate permit IDs'
    return set(seq)


def fit(p, selector='pop'):
    assert p.evaluate('''name=>{
      const el=name==='pop'?pop:document.querySelector(name)
      return el && el.scrollWidth<=el.clientWidth+2 &&
             document.documentElement.scrollWidth<=innerWidth+2
    }''',selector), (p.viewport_size,selector)


def radius(p, m):
    p.click(f'#radius59 [data-metres="{m}"]')
    return ready(p)


def decoded(url):
    return json.loads(base64.urlsafe_b64decode(url.split('#atlas=')[1]+'==='))


def stamps(text, generated):
    assert '生成' in text and 'HKT' in text and generated.strftime('%H:%M') in text,text[:320]
    assert generated.strftime('%Y-%m-%d') in text.replace('/','-').replace('.','-'),text[:320]


def report(p, button, generated=GENERATED, private=False):
    with p.expect_download(timeout=85000) as f:
        p.click(button)
    assert f.value.suggested_filename.endswith('.pdf')
    doc = PdfReader(f.value.path())
    assert doc.metadata.creation_date==generated, doc.metadata
    pages = [pg.extract_text() for pg in doc.pages]
    for text in pages:
        stamps(text,generated)
    text = '\n'.join(pages)
    assert DAY in text and 'NEVER_EXPORT' not in text+str(doc.metadata)
    links = []
    for pg in doc.pages:
        for annotation in pg.get('/Annots', []):
            action = annotation.get_object().get('/A')
            if action and action.get('/URI'):
                links.append(str(action['/URI']))
    assert 'NEVER_EXPORT' not in str(links)
    atlas = [decoded(u) for u in links if '#atlas=' in u]
    # A project link may carry only the opaque public record ID. All other
    # links must remain full share payloads with the original date and radius.
    projects = [d for d in atlas if 'id' in d]
    assert all(set(d)=={'id'} and re.fullmatch(r'p-[a-f0-9]{24}', d['id']) for d in projects)
    shared = [d for d in atlas if 'id' not in d]
    if private:
        assert not atlas and '22.434647' not in str(links) and '114.063414' not in str(links)
    else:
        assert shared and all(d['s55'][7]==DAY for d in shared)
    fit(p)
    return text, shared, len(pages)


def test(browser, url, root):
    assets = json.loads((root/'release.json').read_bytes())['files']
    sample = assets['permits.json'].startswith('47ea172f')
    original = sample and assets['cnp.json'].startswith('251a1a6f') and assets['eia.json'].startswith('943f77c9')
    errors = []
    def tab(width,link=url,generated=GENERATED):
        p = browser.new_page(viewport={'width':width,'height':844},has_touch=width<600,
            timezone_id='America/Los_Angeles', service_workers='block',
            color_scheme='dark' if width==320 else 'light')
        p.clock.set_fixed_time(generated)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.route('https://**/*', lambda r:r.abort())
        p.add_init_script("""(()=>{
          const paint=CanvasRenderingContext2D.prototype.fillText,save=HTMLCanvasElement.prototype.toBlob
          CanvasRenderingContext2D.prototype.fillText=function(s,...args){
            if(this.canvas.width===1200 && this.canvas.height===1500)(this.canvas.printed??=[]).push(String(s))
            return paint.call(this,s,...args)
          }
          HTMLCanvasElement.prototype.toBlob=function(...args){
            if(this.printed)window.posterText59=this.printed.join(' ')
            return save.apply(this,args)
          }
        })()""")
        p.set_default_timeout(45000)
        p.goto(link,wait_until='domcontentloaded')
        p.wait_for_function("searchReady&&!document.querySelector('#boot')")
        p.evaluate("chooseBase('simple');model.stars={demo:{note:'NEVER_EXPORT'}};true")
        return p

    def summary(p, place='天盛苑',m=1000):
        p.click('#findAtlas')
        p.fill('#q',place)
        p.locator('button.placeItem').filter(has_text=place).first.click()
        p.evaluate('m=>{pop.close();around(m);District.summary()}',m)
        fit(p)
        for selector in ('#share41','#directPdf59'):
            assert p.locator(selector).evaluate('''el=>{
              const rect=el.getBoundingClientRect()
              return rect.top>=0 && rect.bottom<innerHeight &&
                rect.top<document.querySelector('#coverage52').getBoundingClientRect().top
            }'''),(p.viewport_size,selector)
        return p.evaluate('anchor.slice(1,3)')

    p = tab(320)
    centre = summary(p)
    p.evaluate('pop.close();tab(0);true')
    p.wait_for_selector('#types59 [data-kind59="water"]')
    p.click('#moreKinds59 > summary')
    assert p.locator('#types59 [data-kind59]:visible').count()==18
    fit(p,'#deck0')
    p.click('#allKinds59')
    assert p.is_checked('#xpOn')
    p.click('#clearKinds59')
    assert not p.is_checked('#xpOn')
    p.click('#types59 [data-kind59="water"]')
    p.wait_for_function("window.Works && $('xpOn').checked && Work59.selected()!==0")
    p.evaluate("""()=>{const t=$('xpTime');t.value='now';t.dispatchEvent(new Event('change',{bubbles:true}))}""")
    p.click('#types59 [data-kind59="drain"]')
    assert p.evaluate("['water','drain'].every(k=>Work59.selected()&(1<<Work59.keys.indexOf(k)))")
    if sample:
        p.wait_for_function("document.querySelector('[data-kind59=water] i').textContent==='2' && $('matches59').textContent==='5 張'")
    assert '天盛苑' in p.text_content('#scope59')
    p.click('#showAtlas')
    p.evaluate('District.summary();true')
    p.click('#share41')
    ready(p)
    p.click('#work41')
    ready(p)
    both = expected(root,centre,1000,{'water','drain'})
    if sample:
        assert len(both['permits'])==5 and MIXED <= both['permits']
    assert ids(p)==set.union(*both.values()),ids(p)^set.union(*both.values())
    both_url=png(p)
    assert decoded(both_url)['r']==1000
    print('PASS 320px layer multi-select, mixed tags, same-ID dedup and PNG')
    p.close()

    p=tab(360,both_url,REOPENED)
    ready(p)
    assert ids(p)==set.union(*both.values())
    stamps(p.evaluate('posterText59'),REOPENED)
    if not p.is_visible('#workKind59'):
        p.click('#settings55 > summary')
    p.select_option('#workKind59','water')
    ready(p)
    for m,n in [(1000,2),(3000,23),(5000,29),(500,1)]:
        if m!=1000:
            radius(p,m)
        ref=expected(root,centre,m,{'water'})
        if sample:
            assert len(ref['permits'])==n,(m,ref['permits'])
        want=set.union(*ref.values())
        assert ids(p)==want,(m,ids(p)^want)
        assert '水管 '+str(len(ref['permits']))+' 張' in p.inner_text('#msg41')
        assert decoded(p.input_value('#caption41').splitlines()[-1])['r']==m
    # A pending larger radius must never win against the most recent selection.
    p.evaluate('''()=>{for(const m of [1000,5000,500])document.querySelector('#radius59 [data-metres="'+m+'"]').click()}''')
    ready(p)
    assert ids(p)==want and decoded(png(p))['r']==500
    p.click('#dev41')
    ready(p)
    assert decoded(png(p))['r']==500
    p.click('#work41')
    ready(p)
    assert ids(p)==want
    txt,links,_=report(p,'#pdfMake58',REOPENED)
    assert all(d['r']==500 for d in links) and all(i in txt for i in want)
    if sample:
        assert '1324517' in txt and '1324518' not in txt
    radius(p,1000)
    assert not p.is_visible('#pdfSave58')
    print('PASS 360px historical QR, current HKT, 4 radii, rapid changes, both PDF covers')
    p.close()

    for width,place,m in [(390,'天盛苑',1000),(1280,'旺角站',3000)]:
        p=tab(width)
        point=summary(p,place,m)
        txt,links,pages=report(p,'#directPdf59')
        assert {v['s55'][1] for v in links}=={0,1} and all(v['r']==m for v in links)
        ref=expected(root,point,m)
        want=set.union(*ref.values())
        missing=[i for i in want if i not in txt]
        assert not missing,(place,missing[:12])
        if original:
            assert len(want)==(51 if m==1000 else 740),len(want)
        if sample and m==1000:
            assert '水管' in txt and '污水' in txt
        print('PASS direct PDF',width,place,m,len(want),'IDs',pages,'pages, missing 0')
        p.close()

    p=tab(412)
    consent=[]
    def accept(dialog):
        consent.append(dialog.message)
        dialog.accept()
    p.on('dialog',accept)
    p.evaluate("anchor=['NEVER_EXPORT',22.434647,114.063414,'關注地區'];around(1000);District.summary();true")
    txt,links,_=report(p,'#directPdf59',private=True)
    assert consent and not links and '所選位置' in txt
    assert not errors,errors
    print('PASS 412px one-click PDF honours private-area consent and no coordinates in links')
    p.close()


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
