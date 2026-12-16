"""Exercise integrated search, independent district counts and safe query links."""
from collections import Counter
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, shutil, sys, threading
from playwright.sync_api import sync_playwright
from smoke57 import check_explore, check_link


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass


def run(browser,url,width,items,shots=None):
    ctx=browser.new_context(viewport=dict(width=width,height=844),has_touch=width<700,service_workers='block',color_scheme='dark' if width==320 else 'light')
    requests=[];errors=[]
    ctx.route('https://**/*',lambda r:r.abort())
    p=ctx.new_page()
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('request',lambda r:requests.append(r.url))
    p.set_default_timeout(25000)
    p.goto(url,wait_until='domcontentloaded')
    p.wait_for_function("searchReady&&!document.querySelector('#boot')")
    p.evaluate("chooseBase('simple');true")
    check_explore(p)
    ev=p.evaluate
    ev("Future56.set(3);Future56.districts();true")
    def shot(key):
        if shots:p.screenshot(path=str(shots/(key+str(width)+'.png')))
        assert ev("pop.scrollWidth<=pop.clientWidth+2")
    shot('areas')
    p.click('#allClues57')
    count=lambda:int(p.inner_text('#list54 h3').split()[0])
    types=ev("Array.from(Clues57.current().byID.entries()).map(([id,c])=>[id,c.kind])")
    assert len(types)==len(items)
    t=dict(types)
    for k,n in Counter(t.values()).items():
        p.select_option('#source57',k)
        assert count()==n
    p.select_option('#source57','')
    districts=ev("Object.keys(base.zones)")
    assert len(districts)==18
    for district in districts:
        p.select_option('#scope57',district)
        group=[r for r in items if r[3]==district]
        assert count()==len(group)
        assert int(p.inner_text('#found57').split()[0])==sum(t[r[0]] not in ('unknown','ambiguous') for r in group)
    p.select_option('#scope57','')
    p.select_option('#use54','安老')
    p.locator('#refine54 summary').click()
    p.check('#hideEnded56')
    care=[r for r in items if '安老' in r[2] and r[4][-1][2] not in ['expired','withdraw','no']]
    assert count()==len(care)
    p.locator('#refine54 summary').click()
    shot('care')
    p.select_option('#source57','ambiguous')
    assert count()==sum(t[r[0]]=='ambiguous' for r in care)
    p.click('#backAreas57')
    p.click('#allClues57')
    for ident,section in [('A/YL/263','16'),('Y/YL/19','12A'),(next(r[0] for r in items if r[4][-1][1]=='17'),'17')]:
        p.fill('#search57',ident)
        p.locator('#list54 [data-case="'+ident+'"]').click()
        check_link(p,ident,section)
        shot('case'+section)
        p.click('#back44')
        assert p.input_value('#search57')==ident
    assert not any('tpb.gov.hk' in x for x in requests)
    assert not errors,errors
    print('PASS',width,'18 districts, filters, elderly, section 17 fallback and no TPB autofetch')
    ctx.close()


if __name__=='__main__':
    root=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    rows=json.loads((root/'planning.json').read_bytes())['items']
    shots=Path(sys.argv[2]) if len(sys.argv)>2 else None
    if shots:shots.mkdir(exist_ok=True)
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
            for w in (390,320,1360):run(b,'http://127.0.0.1:'+str(server.server_port)+'/',w,rows,shots)
            b.close()
