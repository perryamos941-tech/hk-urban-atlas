"""Compare PNG, captions and PDF against a deterministic partial refresh."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import shutil
import sys
import threading

from playwright.sync_api import sync_playwright
import pymupdf

from browser58_test import Quiet, ready, png
from image57_test import TRACE

# Vary only the public metadata after the real data passed file validation.
# All record selection, report generation and downloads run as on the map.
FIXTURE = """()=>{
 const original=getAsset;
 const ok='2026-12-16T14:25:00+08:00', checked='2026-12-17T08:30:00+08:00'
 for(const s of Object.values(meta.sources))s.status='ok'
 Object.assign(meta.sources.bd,{status:'fallback',period:'2026-09',ok,check:checked})
 Object.assign(meta.sources.noise,{status:'fallback',ok,check:checked})
 getAsset=async (...args)=>{
   const d=await original(...args)
   if(args[0]==='cnp')Object.assign(d,{status:'fallback',ok:'2026-12-16',okAt:'2026-12-17T08:30:00+08:00',checked:'2026-12-17'})
   if(args[0]==='eia')d.status='ok'
   if(args[0]==='health5')d.recovery={sources:{
      cnp:{status:'fallback',ok,checked},
      bd:{status:'fallback',ok:'2026-12-15T12:34:00+08:00',checked}}}
   return d
 }
 chooseBase('simple');enabled=new Set(['bd','ha'])
 anchor=['天盛苑',22.448,114.003,'屋苑／地標'];around(1000);District.summary()
}"""


def test(browser, url):
    p=browser.new_page(viewport=dict(width=360,height=846),has_touch=True,
                       timezone_id='America/Los_Angeles', service_workers='block')
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.route('https://**/*',lambda r:r.abort())
    p.add_init_script("Date.now=()=>Date.parse('2026-12-17T15:02:00+08:00')")
    p.goto(url,wait_until='domcontentloaded')
    p.wait_for_function("searchReady&&!document.querySelector('#boot')")
    p.evaluate(TRACE)
    p.evaluate(FIXTURE)
    p.tap('#share41')

    def check(layer):
        caption=ready(p)
        labels=p.evaluate('drawn57.map(v=>v[0])')
        image=' '.join(labels)
        assert '生成 2026-12-17 15:02 HKT' in image
        for s in [caption,image]:
            assert layer in s and '沿用' in s and '最後成功 2026-12-16 14:25' in s,s[:320]
            assert '沿用 隔音屏障' not in s and '12:34' not in s and '08:30' not in s
            assert '© OpenStreetMap contributors' in s and 'DATA.GOV.HK' in s
        assert '沿用' in p.inner_text('#restore55')
        if layer=='樓宇':
            assert '樓宇資料期 2026-09' in image and '樓宇資料期 2026-09' in caption
        png(p)

    def report(mode):
        p.select_option('#pdfScope58',mode)
        with p.expect_download(timeout=60000) as download:
            p.click('#pdfMake58')
        doc=pymupdf.open(download.value.path())
        assert len(doc)==1 if mode=='brief' else len(doc)>1
        active='噪音許可證'
        for page in doc:
            text=page.get_text()
            if '未來發展總覽' in text:
                active='樓宇'
                assert '樓宇資料期 2026-09' in text
            assert '生成 2026-12-17 15:02 HKT' in text and '[U+' not in text
            assert '沿用 '+active in text and '最後成功 2026-12-16 14:25' in text,text[-350:]
            assert '08:30' not in text and '12:34' not in text
            if page.get_images():
                y=page.search_for('最後成功')[0].y0
                assert max(img['bbox'][3] for img in page.get_image_info())<y
        assert (active=='樓宇')==(mode=='all')
        doc.close()
        assert '沿用' in p.inner_text('#pdfStatus58')

    check('樓宇')
    p.tap('#work41')
    check('噪音許可證')
    # A failed attempt or conflicting timestamp must never replace success.
    assert p.evaluate("""async ()=>{
       const probe=async src=>{
        const ctx={center:['test',22.448,114.003],m:500,rows:[],local:async()=>[],
         load:async k=>k==='cnp'?src:{recovery:{sources:{cnp:{ok:'2026-12-17T08:30:00+08:00'}}}}}
        const d=await Poster41.collect(ctx,{dev:false,cnp:true,time:'now',asOf:'2026-12-17'},[])
        return d.sources.join(' ')+d.warnings.join(' ')
       }
       const base={status:'fallback',ok:'2026-12-16',checked:'2026-12-17'}
       const legacy=await probe(base)
       const restored=await probe({...base,okAt:'2026-12-16T07:19:43Z'})
       const missing=await probe({...base,ok:''})
       return legacy.includes('最後成功 2026-12-16')&&!legacy.includes(':')&&
          restored.includes('最後成功 2026-12-16 15:19')&&
          !missing.includes('2026-12-17')&&missing.includes('日期待核')
    }""")
    report('brief')
    report('current')
    report('all')
    p.click('#settings55 > summary')
    p.uncheck('#cnp41')
    assert '沿用 噪音許可證' not in ready(p)
    assert '沿用 噪音許可證' not in p.evaluate("drawn57.map(v=>v[0]).join(' ')")
    p.check('#cnp41')
    ready(p)
    p.select_option('#layout41','all')
    ready(p)
    p.select_option('#size41','w')
    caption=ready(p)
    assert '沿用 噪音許可證' in caption
    assert p.evaluate("$('img41').naturalWidth===1920&&drawn57.some(v=>v[0].includes('最後成功 2026-12-16 14:25'))")
    report('brief')
    assert not errors,errors
    p.close()
    print('PASS selected fallback, HK timestamp, period, authoritative date, PNG, text, each PDF scope and landscape')


if __name__=='__main__':
    root=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as http:
        threading.Thread(target=http.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                b=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),
                                     args=['--no-sandbox'])
                try:
                    test(b,'http://127.0.0.1:'+str(http.server_port)+'/')
                finally:
                    b.close()
        finally:
            http.shutdown()
