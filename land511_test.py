"""Published land/slope layers. Cross-check actual polygons using the local HK grid."""
import json
import sys
import threading
import shutil
from functools import partial
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from pyproj import Transformer
from shapely.geometry import Point, shape
from shapely.ops import transform
from map59_test import Quiet


def verify(browser, url, folder):
    errors = []

    def tab(link):
        t = browser.new_page(viewport=dict(width=360,height=790),service_workers='block')
        t.route('https://**/*',lambda r:r.abort())
        t.on('pageerror', lambda e: errors.append(str(e)))
        t.goto(link,wait_until='domcontentloaded')
        t.wait_for_function("searchReady&&!document.querySelector('#boot')")
        return t

    def read(name):
        return json.loads((folder/(name+'.json')).read_bytes())

    geo = Transformer.from_crs(4326,2326,always_xy=True).transform
    all_records = read('lands')['rows'] + read('extra511')['rows']
    shapes = {}
    case = None
    for r in all_records:
        geom = r.get('g') or dict(read(r['file'])['items'])[r['id']]
        shapes[r['id']] = transform(geo,shape(geom))
        if case is None and r['source']=='land_notice':
            w,s,e,n = r['bbox']
            if shapes[r['id']].distance(Point(*geo(w,s)))>110:
                case = [w,s,r['id']]
    assert case
    p = tab(url)
    assert p.evaluate("""Land511.valid(0)&&Land511.valid(1023)&&
        ![true,false,null,[],512,768,1024,-1,1.3,"1"].some(Land511.valid)""")
    assert p.evaluate("""async ([x,y,id])=>!(await Land511.nearby(514,['corner',y,x],100))
                      .some(r=>r.id===id)""",case)
    for y,x,m in [(22.448403,114.001168,1000),(22.3194,114.1694,3000),(22.4435,114.0279,5000)]:
        point = Point(*geo(x,y))
        expected = {uid:g.distance(point) for uid,g in shapes.items() if g.distance(point)<=m}
        result = p.evaluate("""async ([y,x,m])=>{
         const v=await Land511.nearby(1023,['site',y,x],m)
         if(!v.checked || v.some(r=>!r.asOf||!r.title||!r.url||!r.where||!r.dates||!r.code)) throw Error('missing details')
         if(v.some(r=>r.start&&(!r.dates.includes(r.start)||!r.dates.includes(r.period)))) throw Error('missing time')
         if(v.some(r=>r.day&&r.source!=='land_notice'&&!r.dates.includes(r.day))) throw Error('missing date')
         return v.map(r=>[r.id,r.distance])
        }""",[y,x,m])
        actual = dict(result)
        assert len(actual)==len(result) and actual.keys()==expected.keys(), (len(actual),len(expected),actual.keys()^expected.keys())
        assert all(abs(actual[k]-v)<0.5 for k,v in expected.items())
        print('PASS 511 independent point / polygon distances', y,x,m,len(expected))
    p.evaluate("chooseBase('simple');tab(0)")
    p.wait_for_selector('#landButtons511')
    assert p.evaluate("$('form').scrollWidth<=$('form').clientWidth+2")
    for k in ['land_notice','exchange','lease','res_pending','res_grant','slope']:
        p.click('[data-land511='+k+']')
    p.select_option('#years511','all')
    p.wait_for_function("!$('landStatus511').disabled&&!$('slopeStatus511').disabled")
    assert p.evaluate('Land511.mask()')==974
    p.click('#landStatus511')
    p.wait_for_selector('#records511 button')
    p.locator('#records511 button').first.click()
    assert '資料核對' in p.inner_text('.record511') or '沿用資料' in p.inner_text('.record511')
    p.click('#go511')
    p.wait_for_selector('.leaflet-popup-content')
    link=p.evaluate("share();$('linkText').value")
    q=tab(link)
    q.wait_for_function('Land511.mask()===974')
    q.evaluate("tab(0)")
    q.wait_for_selector('#years511')
    assert q.input_value('#years511')=='all'
    assert q.get_attribute('[data-land511=slope]','aria-checked')=='true'
    q.evaluate('window.reset()')
    q.wait_for_function("Land511.mask()===0&&!document.querySelector('.marker511')")
    assert not errors,errors
    print('PASS 511 mobile independent layers, popup, map URL, archive, reset and bbox exclusion')


if __name__=='__main__':
    folder=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=folder)) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
                try:
                    verify(b,'http://127.0.0.1:'+str(server.server_port)+'/',folder)
                finally:
                    b.close()
        finally:
            server.shutdown()
