"""Verify automatic, reference-only discovery on the packaged map."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json, re, shutil, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('dist')
def read(name):
    return json.loads((root / (name + '.json')).read_bytes())

items = {r[0]:r for r in read('planning')['items']}
points = read('localities5')['points']
names = re.compile('|'.join(map(re.escape,sorted(points,key=lambda n:(-len(n),n)))))
def matching(name, use, district):
    return {k for k,r in items.items() if r[3]==district and use in r[2]
            and name in names.findall(re.sub(r'\s+','',r[1]))}

# Keep named regression fixtures out of the shipped JS. Calculate counts for
# this release so new applications can appear without freezing the snapshot.
examples = [('大旗嶺','安老','A/YL/263'),('十八鄉路','住宅','Y/YL/19')]
expected = {name:matching(name,use,'元朗區') for name,use,_ in examples}
assert {'A/YL/256','A/YL/289','A/YL/302','A/YL/263'} <= expected['大旗嶺']
assert {'Y/YL/19','Y/YL/20','A/YL/316'} <= expected['十八鄉路']
remote = matching('鞍駿街','住宅','沙田區')
assert 'Y/MOS/6' in remote
for filename in ('planning.js','atlas.js','plus.js'):
    code=(root/filename).read_text()
    assert not any(k in code for k in ['恆香','恒香','A/YL/263','Y/YL/19','Y/MOS/6']),filename

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def run(browser,url,width):
    touch = width < 1000
    p=browser.new_page(viewport=dict(width=width,height=844),has_touch=touch,
                       service_workers='block',color_scheme='dark' if width==320 else 'light')
    p.set_default_timeout(18000)
    errors=[];requests=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('request',lambda r:requests.append(r.url) if re.search(r'/(planning[.](?:json|js)|localities5[.]json)(?:[?]|$)',r.url) else None)
    p.route('https://**/*',lambda r:r.abort())
    ev=p.evaluate
    def ready():
        p.wait_for_function("searchReady && !document.querySelector('#boot')")
        ev("chooseBase('simple');true")
    def press(target):
        el=p.locator(target) if isinstance(target,str) else target
        if touch:el.tap()
        else:el.click()
    def visible(sel):
        p.wait_for_selector(sel,state='visible')
    def hidden(sel):
        p.wait_for_selector(sel,state='hidden')
    def fits():
        assert ev("""()=>document.documentElement.scrollWidth<=innerWidth+2 &&
            (!pop.open||pop.scrollWidth<=pop.clientWidth+2)"""),('horizontal overflow',width)
    def strip():
        visible('#clues54 button[data-use54="安老"]')
        assert ev("""()=>{
            const bar=$('clues54'),r=bar.getBoundingClientRect()
            return r.left>=-1 && r.right<=innerWidth+1 && r.top>=0 &&
              r.bottom<=innerHeight+1 && bar.scrollWidth<=bar.clientWidth+2
        }"""),('clue strip overflow',width)
        fits()
    def records():
        ids=p.locator('#list54 [data-case]').evaluate_all('els=>els.map(e=>e.dataset.case)')
        assert len(ids)==len(set(ids)),('duplicate application',width)
        return set(ids)
    def await_ids(want):
        p.wait_for_function("""ids=>{
            const a=[...document.querySelectorAll('#list54 [data-case]')].map(b=>b.dataset.case)
            return !!$('list54') && a.length===ids.length && ids.every(x=>a.includes(x))
        }""",arg=sorted(want))
        assert records()==want
    def select_text(selector,term):
        value=p.locator(selector+' option').evaluate_all("""(opts,t)=>{
            const o=opts.find(x=>x.value===t||x.textContent.trim()===t) ||
                    opts.find(x=>x.textContent.includes(t))
            return o?.value
        }""",term)
        assert value is not None,(selector,term)
        p.select_option(selector,value)

    p.goto(url);ready()
    assert not requests,('planning requested at national zoom',requests)
    hidden('#clues54');hidden('#expand54')
    press('#findAtlas')
    p.fill('#q','恆香餅廠')
    press(p.locator('button.placeItem').filter(has_text='工廠地標').first)
    hidden('#side.open');strip()
    assert ev('map.getZoom()')>=14
    centre=ev('()=>{const a=map.getCenter();return [a.lat,a.lng]}')
    original=ev('[shown.length,radiusM]')
    for name,use,k in examples:
        target=p.locator('#clues54 button[data-use54="'+use+'"]').filter(has_text=name).first
        label=target.inner_text()
        assert use in label and re.search(r'(?<!\d)'+str(len(expected[name]))+r'\s*宗',label),label
        # Tapping the chip, then the record, must suffice without any search,
        # location or filter changes. Playwright verifies actual hit targets.
        press(target)
        await_ids(expected[name]);fits()
        press('#list54 [data-case="'+k+'"]')
        visible('#back44')
        assert k in p.inner_text('#workspace h3')
        text=p.inner_text('#workspace')
        assert items[k][4][-1][0] in text and '不計入附近發展總數' in text,text[:160]
        assert not p.locator('#pin44').count()
        assert p.locator('.verify51 a').get_attribute('href')=='https://www.tpb.gov.hk/tc/application-search.html'
        fits()
        press('#back44');await_ids(expected[name])
        ev('pop.close()');strip()
        assert original==ev('[shown.length,radiusM]')

    press('#all54');visible('#list54 [data-case]')
    select_text('#use54','安老')
    visible('#list54 [data-case="A/YL/263"]')
    assert all('安老' in items[k][2] for k in records())
    press('#refine54 summary')
    visible('#since54')
    p.fill('#since54','2099-12-31')
    await_ids(set())
    p.fill('#since54','')
    visible('#list54 [data-case="A/YL/263"]')
    select_text('#zone54','大旗嶺')
    await_ids(expected['大旗嶺'])
    stamp=items['A/YL/263'][4][-1][0]
    p.fill('#since54',stamp)
    await_ids({k for k in expected['大旗嶺'] if items[k][4][-1][0]>=stamp})
    p.fill('#since54','')
    first=p.input_value('#state54')
    decision=items['A/YL/263'][4][-1][2]
    p.select_option('#state54',decision)
    await_ids({k for k in expected['大旗嶺'] if items[k][4][-1][2]==decision})
    p.select_option('#state54',first)
    p.select_option('#zone54',index=0)
    p.select_option('#use54',index=0)
    p.check('#exclude54')
    visible('#list54 [data-case]')
    assert all('小型屋宇' not in items[k][2] for k in records())
    if width==390:
        while p.locator('#more54').count():
            before=len(records())
            press('#more54')
            assert len(records())>before
        assert len(records())==int(p.inner_text('#list54 h3').split()[0])
        assert all('小型屋宇' not in items[k][2] for k in records())
    fits()
    ev('pop.close()')
    press('#findAtlas');visible('#side.open');hidden('#clues54')
    press('#drawerClose');strip()
    press('#collapse54');hidden('#clues54');visible('#expand54')
    p.reload();ready()
    ev('pt=>{map.setView(pt,15,{animate:false})}',centre)
    visible('#expand54');hidden('#clues54')
    press('#expand54');strip()

    # A pan to another district must not reuse stale Yuen Long hints.
    ev("""([old,pt])=>{clearArea();map.setView(pt,15,{animate:false})
       map.setView(old,15,{animate:false});map.setView(pt,15,{animate:false})}""",
       [centre,points['鞍駿街']])
    p.wait_for_function("""()=>!!$('clues54') && $('clues54').offsetWidth>0 &&
       !!$('all54') && !$('clues54').textContent.includes('大旗嶺') &&
       !$('clues54').textContent.includes('十八鄉路')""")
    press('#all54');visible('#zone54')
    select_text('#zone54','鞍駿街')
    select_text('#use54','住宅')
    await_ids(remote);fits()
    ev('pop.close();home();true')
    hidden('#clues54');hidden('#expand54')
    assert not errors,errors
    p.close()
    print('PASS map suggestions, two taps, dates, use, no inferred pins, collapsed reload, district switch',width)

with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
            for width in (390,320,1360):
                run(browser,'http://127.0.0.1:'+str(server.server_port)+'/',width)
            browser.close()
    finally:server.shutdown()
