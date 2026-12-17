"""UI regression for grouped facility selections, legacy links and consent-safe watch filters."""
import json,shutil,sys,threading
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def run(root):
    source=json.loads((root/'projects.json').read_bytes())['records']
    def selected(tags):
        return sorted(r['pid'] for r in source if r['g'] and
            r.get('phase') not in ('withdrawn','stale','done') and set(r.get('facilities',{}))&tags)
    social={'安老院舍','長者中心','長者日間護理','長者居所','復康服務','社福','幼兒服務','青少年服務','社區設施'}
    schools={'學校','幼稚園','幼兒教育','學生宿舍'}
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))as server,sync_playwright()as pw:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            b=pw.chromium.launch(executable_path=shutil.which('google-chrome')or shutil.which('chromium'),args=['--no-sandbox'])
            url=f'http://127.0.0.1:{server.server_port}/'
            for w in [320,390,1280]:
                p=b.new_page(viewport=dict(width=w,height=844),has_touch=True,service_workers='block')
                p.set_default_timeout(10000)
                err=[]
                p.on('pageerror',lambda e:err.append(str(e)))
                p.route('https://**/*',lambda r:r.abort())
                def goto(u):
                    p.goto(u)
                    p.wait_for_function("window.Fac511&&!document.querySelector('#boot')")
                goto(url)
                ev=p.evaluate
                def check():
                    assert ev("$('form').scrollWidth<=$('form').clientWidth+1")
                    assert not err,err
                def ids():
                    return ev("shown.map(r=>r.pid).sort()")
                ev("chooseBase('simple');tab(0)")
                check()
                p.click('[aria-controls=fac511]')
                medical=p.locator('[data-fac511="2"] i').inner_text()
                p.click('[data-fac511="0"]')
                assert ids()==selected(social)
                p.click('[data-fac511="1"]')
                assert ids()==selected(social|schools)
                assert ev("Fac511.mask()===3 && Share55.filters().f==='f511-3'")
                assert ev("Fac511.tags({facilities:{'學校':[], '醫院':[]}},ft.value).join('')==='學校'")
                check()
                p.click('[aria-controls=planning511]')
                p.click('[data-land511=land_sale]')
                assert ev("Land511.mask()===1")
                ev("share()")
                link=p.input_value('#linkText')
                p.goto('about:blank')
                goto(link)
                assert ids()==selected(social|schools)
                assert ev("Land511.mask()===1")
                assert p.locator('[data-fac511="2"] i').text_content()==medical
                ev("editArea()")
                assert p.input_value('#wF')=='f511-3'
                assert p.locator('#wF option[value^=f511-]').count()==1
                ev("pop.close();tab(0)")
                p.click('#facDetail511')
                p.select_option('#ft','安老院舍')
                assert ids()==selected({'安老院舍'})
                ev("tab(0)")
                p.click('#facClear511')
                assert ev("scopeMode==='all' && ft.value==='' && !$('facChip511')")
                p.click('#facAll511')
                assert ev("shown.every(r=>!!r.facilities)&&new Set(shown.map(r=>r.pid)).size===shown.length")
                ev("reset()")
                assert ev("scopeMode==='all' && ft.value==='' && Fac511.mask()===0 && Land511.mask()===0")
                check()
                p.close()
                print('PASS',w,'facility unions, names, links, watchlist, layout and reset')
            b.close()
        finally: server.shutdown()

if __name__=='__main__': run(Path(sys.argv[1] if len(sys.argv)>1 else 'dist'))
