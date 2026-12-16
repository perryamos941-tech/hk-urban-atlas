"""Integration checks against the assembled, current release, no external services."""
from functools import partial
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import shutil,sys,threading
from playwright.sync_api import sync_playwright
from smoke56 import check_future

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def run(p,url,width):
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.set_default_timeout(15000)
    p.goto(url,wait_until='domcontentloaded')
    p.wait_for_function("searchReady&&!document.querySelector('#boot')")
    ev=p.evaluate
    ev('chooseBase("simple");tab(0);true')
    p.click('#toggle56')
    p.wait_for_function("Future56.mask()===3")
    assert ev("$('form').scrollWidth<=$('form').clientWidth+2")
    p.click('#browse56')
    p.wait_for_selector('#areas56 [data-names56]:enabled')
    assert ev("pop.scrollWidth<=pop.clientWidth+2")
    ev('pop.close();hide();true')
    summary=ev("""async()=>{
       const groups=await Future56.ready(),points=(await asset('localities5')).points
       const keys=rs=>new Set(rs.map(r=>JSON.stringify(r.slice(0,3))))
       const valid={name:keys(Object.entries(points).map(([name,p])=>[name,...p])),place:keys(locs.filter(r=>r[3]==='地名')),estate:keys(estates)}
       if(groups.some(g=>!Object.hasOwn(base.zones,g.district)||!valid[g.kind]?.has(JSON.stringify([g.name,g.lat,g.lng]))||!g.rows.every(r=>r[3]===g.district)))throw Error('wrong locality')
       const ids=new Set(groups.flatMap(g=>g.rows.map(r=>r[0])))
       Local54.open56(groups)
       return [groups.length,new Set(groups.map(g=>g.district)).size,ids.size]
    }""")
    assert summary[1]==18 and summary[0]>0 and summary[2]>0
    num=lambda:int(p.inner_text('#list54 h3').split()[0])
    assert num()==summary[2]
    p.click('#early56');old=num();p.click('#recent56')
    assert num()+old==summary[2]
    ev("pop.close();map.setView([22.438075,114.028864],15,{animate:false});true")
    p.wait_for_selector('#map .project56')
    p.wait_for_selector('#map .name56')
    assert ev("$('bar56').getBoundingClientRect().right<=innerWidth+1")
    assert ev("""()=>{const a=[...document.querySelectorAll('.name56,.project56')].map(e=>e.getBoundingClientRect())
     return a.every((b,i)=>a.slice(i+1).every(c=>b.right<=c.left||c.right<=b.left||b.top>=c.bottom||c.top>=b.bottom))}""")
    n=ev("shown.length")
    ev("Future56.set(7);true")
    assert ev("normal56().every(r=>!['plan','forecast'].includes(r.phase))")
    ev("Future56.set(2);true")
    p.wait_for_selector('#map .name56')
    assert not p.locator('.project56').count() and ev('shown.length')==n
    ev("Future56.set(1);true")
    p.wait_for_selector('#map .project56')
    assert not p.locator('.name56').count() and ev('shown.length')==n
    p.click('#viewProjects56')
    keys=p.locator('[data-id56]').evaluate_all('xs=>xs.map(x=>x.dataset.id56)')
    assert len(keys)>0 and len(keys)==len(set(keys))
    p.locator('[data-id56]').first.click()
    assert ev("!detail.hidden&&focusId") in keys
    ev("closeD();Future56.set(3);map.setView([22.439,114.026],15,{animate:false});share();true")
    href=p.input_value('#linkText')
    ev('pop.close();reset();hide();true')
    assert ev('Future56.mask()===0&&normal56()===shown')
    p.goto(href,wait_until='domcontentloaded')
    p.wait_for_function("Future56.mask()===3 && document.querySelector('.name56') && map.getZoom()===15")
    p.reload(wait_until='domcontentloaded')
    p.wait_for_function("searchReady&&!document.querySelector('#boot')&&Future56.mask()===3&&document.querySelector('.name56')")
    for place in [[22.38,114.195],[22.303,114.18],[22.438,114.029]]:
        ev('v=>{map.setView(v,16,{animate:false})}',place)
    p.wait_for_function("document.querySelector('#quick56 button')")
    ev('Future56.set(0);true')
    assert not p.locator('#map .marker56').count()
    assert not errors,errors
    print('PASS viewport, no duplicates, toggles, lists, route and reload',width,summary)

if __name__=='__main__':
    root=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url='http://127.0.0.1:'+str(server.server_port)+'/'
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
            for w in [390,320,1360]:
                ctx=b.new_context(viewport=dict(width=w,height=844),has_touch=w<800,service_workers='block',color_scheme='dark' if w==320 else 'light')
                ctx.route('https://**/*',lambda r:r.abort())
                p=ctx.new_page()
                run(p,url,w)
                if w==390:check_future(p)
                ctx.close()
            b.close()
