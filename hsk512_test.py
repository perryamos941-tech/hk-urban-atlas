"""Repeat the 3 km Hung Shui Kiu report and simulate silent mobile Canvas failures."""
from collections import Counter, defaultdict
from functools import lru_cache, partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import base64
import hashlib
import json
import re
import shutil
import sys
import threading
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import sync_playwright
import pymupdf
from pyproj import Geod, Transformer
from shapely.geometry import Point, shape
from shapely.ops import transform
import zxingcpp

from browser58_test import Quiet, ready
from browser59_test import DAY, GENERATED, decoded


# Re-open the original public filter, including the as-of date and both tabs.
# No uploaded PDF or downloaded font is needed in the repository.
SCOPE = dict(a=['洪水橋', 22.43, 113.994], r=3000,
             s55=[2, 0, 3, 0, 255, 0, 10, DAY, '', '', 0, 225, 'm2kh05', 2,
                  ['全部', '', '', 2030], {}, 0])


def expected(root):
    """Compare every date occurrence, including equal dates on distinct road sections."""
    _, y, x = SCOPE['a']
    radius = SCOPE['r']
    project = Transformer.from_crs(4326, 2326, always_xy=True).transform
    origin = Point(project(x, y))
    sphere = Geod(a=6371000, b=6371000)

    def read(k):
        return json.loads((root/(k+'.json')).read_bytes())

    @lru_cache(None)
    def part(k):
        return dict(read(k)['items'])

    def included(r):
        return r['start'] <= '2027-01-16' and r['end'] >= DAY

    result = defaultdict(Counter)
    for row in read('permits')['groups']:
        if not included(row):
            continue
        w, s, e, n = row['bounds']
        if w>x+.1 or e<x-.1 or s>y+.1 or n<y-.1:
            continue
        if any(origin.distance(transform(project, shape(g))) <= radius
               for g in part(row['part'])[row['key']]):
            result[row['id']][(row['start'], row['end'])] += 1
    for kind in ('cnp', 'eia'):
        for row in read(kind)['rows']:
            if row.get('wide') or row.get('missing') or kind == 'cnp' and not included(row):
                continue
            if sphere.inv(x, y, row['x'], row['y'])[2] > radius:
                continue
            if kind == 'cnp':
                result[row['id']][(row['start'], row['end'])] += 1
            else:
                result[row.get('reg') or row['id']] = Counter()
    return dict(result)


def cover(page, topic):
    # Render the composited page, including soft masks. Inspecting an RGB
    # stream alone would miss a valid image hidden behind a zero alpha mask.
    box = pymupdf.Rect(page.get_image_info()[0]['bbox'])
    assert box.width > 350 and box.height > 400
    pix = page.get_pixmap(matrix=pymupdf.Matrix(2.5, 2.5), clip=box, alpha=False)
    image = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    sample = image.resize((160, 200))
    header = sample.crop((5, 3, 155, 14)).getcolors(2000)
    chart = sample.crop((25, 27, 135, 88)).getcolors(7000)
    assert sum(n for n, (r, g, b) in header if r < 50 and min(g,b) > r+15) > 700
    assert sum(n for n, rgb in chart if max(rgb)-min(rgb) > 55) > 55
    qr = zxingcpp.read_barcode(image)
    assert qr and any(urlsplit(link.get('uri', '')).fragment == urlsplit(qr.text).fragment
                      for link in page.get_links())
    params = decoded(qr.text)
    assert params['a'] == SCOPE['a'] and params['r'] == SCOPE['r']
    assert params['s55'][1] == topic and params['s55'][6:8] == [10, DAY]
    return params['s55'][11]


def inspect(raw, root, codes, projects):
    doc = pymupdf.open(stream=raw, filetype='pdf')
    refs = expected(root)
    assets = json.loads((root/'release.json').read_bytes())['files']
    old = all(assets[k+'.json'].startswith(prefix) for k, prefix in
              [('permits','47ea172f'),('cnp','251a1a6f'),('eia','943f77c9')])
    old_dev = assets['projects.json'].startswith('b59c5d7e')
    source = {r['pid']:r for r in json.loads((root/'projects.json').read_bytes())['records']}
    assert len(codes) == len(refs) and set(codes.values()) == set(refs)
    if old:
        # Fingerprint of the original 239 public report codes with their permit/registration IDs.
        assert hashlib.sha256(json.dumps(codes,sort_keys=True).encode()).hexdigest() == (
            '1bd5f44bd1b115e9f76731a7f4d8ee3b03c1ef1acad572b926b2ecab25cc9be3')
        assert Counter(k[0] for k in codes) == dict(X=101,N=124,E=14)
        assert sum(sum(c.values()) for c in refs.values()) == 282
    if old_dev:
        assert len(projects) == 62
        assert hashlib.sha256(json.dumps(projects, sort_keys=True).encode()).hexdigest() == (
            'e277f3b5cacbf0fbdbfe099a55880d1c4e24a902b9bf60d40e5927ab9e56b8ff')
    metrics, body, links = [], [], {}
    for p in doc:
        text = p.get_text()
        assert 'HKT' in text and '[U+' not in text and DAY in text
        if p.get_image_info():
            metrics.append(cover(p, len(metrics)))
            continue
        body.append(text)
        for link in p.get_links():
            url = link.get('uri', '')
            if '#atlas=' not in url:
                continue
            key = decoded(url).get('id')
            if key:
                code = p.get_text(clip=link['from']).strip()
                assert code not in links and re.fullmatch(r'D\d+',code), code
                links[code] = key
    assert metrics == [sum(k[0]!='E' for k in codes),len(projects)], metrics
    assert links == projects, (set(links.items()) ^ set(projects.items()))
    rows = {}
    for line in '\n'.join(body).splitlines():
        if re.fullmatch(r'[DNXE]\d+', line):
            assert line not in rows, line
            rows[line] = []
        elif rows:
            rows[next(reversed(rows))].append(line)
    assert set(rows) == codes.keys() | projects.keys()
    for code, token in codes.items():
        assert rows[code][0] == token, (code, rows[code][:2])
        pairs = Counter(re.findall(r'(?m)^(20[0-9-]{8}) 至 (20[0-9-]{8})$', '\n'.join(rows[code])))
        assert pairs == refs[token], (code, token, pairs, refs[token])
    for code, key in projects.items():
        r = source[key]
        times = [r.get('start'),r.get('period'),*r.get('schedule',[])]
        times.extend(t for t,_ in r.get('events',[]))
        assert all(not t or str(t) in ''.join(rows[code]) for t in times), (code, times)
    print('PASS both composited cover maps, QR,', len(codes), 'work/EIA IDs,',
          sum(sum(c.values()) for c in refs.values()), 'dates,',len(projects),'linked developments')

    # Verify bookmarks lead to visible group headings on the correct pages.
    children = defaultdict(list)
    for depth, name, number in doc.get_toc():
        assert 1 <= number <= len(doc)
        if depth == 1:
            parent = name
        elif depth == 2:
            group = name.split('·')[0].strip()
            assert group and group in doc[number-1].get_text(), (name, number)
            children[parent].append(group)
    for section, needle, baseline in [('挖掘准許證','水管',old),
                                       ('施工噪音許可證','撞擊式打樁',old),
                                       ('發展紀錄','樓宇',old_dev)]:
        if baseline:
            assert any(needle in entry for name, items in children.items() if section in name
                       for entry in items), (section, children)
    assert children
    print('PASS grouped report bookmarks and section destinations', len(doc), 'pages')


def exercise(browser, root, url):
    p = browser.new_page(viewport=dict(width=390,height=844), has_touch=True,
                         service_workers='block', timezone_id='Asia/Hong_Kong')
    p.clock.set_fixed_time(GENERATED)
    p.set_default_timeout(45000)
    errors, downloads = [], []
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.on('download', lambda f: downloads.append(f.suggested_filename))
    p.route('https://**/*', lambda r:r.abort())
    payload = json.dumps(SCOPE, ensure_ascii=False, separators=(',',':')).encode()
    p.goto(url + '#atlas=' + base64.urlsafe_b64encode(payload).decode(), wait_until='domcontentloaded')
    p.wait_for_function("searchReady&&!document.querySelector('#boot')")
    p.evaluate("chooseBase('simple');true")
    assert '洪水橋' in ready(p) and p.input_value('#time41') == 'active'
    groups=p.locator('#list41 .category512')
    for i in range(groups.count()):
        group=groups.nth(i)
        assert group.locator('summary span').text_content()==str(group.locator('p').count())+' 筆'
    assert sum(group.locator('p').count() for group in groups.all())==p.locator('#list41 p').count()
    codes = dict(p.locator('#list41 p').evaluate_all("""rows=>rows.map(r=>[
        r.querySelector('span').textContent,r.querySelector('b').textContent.split('　')[0]])"""))
    visible = p.evaluate('shown.map(r=>r.pid)')
    p.evaluate("""()=>{
        const draw=Render55.draw
        const state=window.fault={work:0,development:0,badPNG:0,permanent:false}
        Render55.draw=function(...args){
            const c=draw(...args),o=args[1]
            if(!o.pdfCover)return c
            if(o.dev)state.selected=args[0].rows.map(r=>r.pid)
            if(!o.dev && (++state.work===1 || state.permanent)){
                c.width=c.width
            }
            if(o.dev && ++state.development===1){
                c.toBlob=(callback,type)=>{
                    state.badPNG++
                    const empty=document.createElement('canvas')
                    empty.width=c.width; empty.height=c.height
                    empty.toBlob(callback,type)
                }
            }
            return c
        }
    }""")
    with p.expect_download(timeout=85000) as download:
        p.click('#pdfMake58')
    raw = download.value.path().read_bytes()
    assert p.evaluate('fault.work>=2 && fault.badPNG===1'), p.evaluate('fault')
    # The district sorts its selection by distance before assigning D codes.
    projects = {f'D{n:02}':pid for n,pid in enumerate(p.evaluate('fault.selected'),1)}
    assert sorted(projects.values()) == sorted(visible)
    inspect(raw, root, codes, projects)
    # Even after a successful export, a failed retry must not expose a stale PDF.
    p.evaluate('fault.permanent=true')
    p.click('#pdfMake58')
    p.wait_for_function("!$('pdfMake58').disabled && !$('pdfStatus58').textContent.includes('製作中')")
    assert '圖像' in p.inner_text('#pdfStatus58'), p.inner_text('#pdfStatus58')
    assert not p.is_visible('#pdfSave58') and not p.get_attribute('#pdfSave58','href')
    assert len(downloads)==1 and not errors, (downloads,errors)
    p.close()
    print('PASS failed graphics retry, persistent failure blocks download and removes stale PDF')


if __name__ == '__main__':
    root = Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    with ThreadingHTTPServer(('127.0.0.1',0), partial(Quiet,directory=str(root))) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                b = pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),
                                       args=['--no-sandbox'])
                try:
                    exercise(b,root,'http://127.0.0.1:'+str(server.server_port)+'/')
                finally:
                    b.close()
        finally:
            server.shutdown()
