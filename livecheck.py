from playwright.sync_api import sync_playwright
import json,time,shutil
from version53 import VERSION,check_panel,check_references
from smoke54 import check_clues
expected=json.load(open('site/manifest.json'))['checked']
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('google-chrome'),args=['--no-sandbox'])
 page=b.new_context(viewport=dict(width=390,height=844)).new_page()
 page.on('pageerror',lambda e:print('Error',e))
 for i in range(6):
  page.goto('https://perryamos941-tech.github.io/hk-urban-atlas/',wait_until='domcontentloaded')
  try:
   page.wait_for_function("typeof initFast==='function' && !document.querySelector('#boot')",timeout=15000)
   page.wait_for_function("searchReady",timeout=15000)
   assert page.evaluate("!!assets.lands && !!assets.replay && !!window.LandView")
   check_panel(page)
   check_references(page)
   check_clues(page)
   from smoke56 import check_future
   check_future(page)
   print('PASS public header, both menu versions and credits',VERSION)
   page.evaluate('LandView.open(false)')
   page.wait_for_selector('#rows04 .drow')
   page.evaluate("pop.close()")
   assert page.evaluate('meta.checked')==expected
   assert page.evaluate("searchPlaces(norm('HAVA'))[0][0]==='朗天峰' && data.length>0 && !$('gps').disabled")
   assert page.evaluate("typeof Env==='object' && !!assets.cnp && !!assets.eia && !!document.querySelector('#epLayers')")
   page.evaluate("document.getElementById('eC').checked=document.getElementById('eE').checked=true;Env.refresh()")
   page.evaluate("tab(0)")
   page.wait_for_selector('#landButtons511',state='attached')
   assert page.locator('[data-fac511]').count()==6
   assert page.locator('[data-land511]').count()==9
   counts=page.evaluate("""async ()=>{
    const extra=await asset('extra511'), inv=(await asset('health5')).inventory
    const local=await Land511.nearby(1023,['旺角站',22.3194,114.1694],3000)
    if(!local.length||!inv||!extra.rows.length||!local.every(r=>r.dates&&r.title&&r.where))throw Error('inventory mismatch')
    return [inv.sources,extra.rows.length,local.length]
   }""")
   page.evaluate("hide();PlanEntry.health()")
   page.wait_for_selector('#inventory511')
   assert page.locator('#inventory511 a').count()==9
   page.evaluate('pop.close()')
   print('PASS public community filters, layer dates and land/slope queries',counts)
   assert page.evaluate("!document.getElementById('eStatus').textContent.includes('未能')")
   page.click('#findAtlas')
   page.fill('#q','HAVA')
   page.locator('.nearCount').first.click()
   page.wait_for_selector('#district32')
   assert page.evaluate("Number(document.querySelector('.dnums b').textContent)===shown.length && radiusM===1000")
   page.click('#share41')
   page.wait_for_selector('#save41',timeout=45000)
   page.wait_for_function("document.querySelector('#img41')?.naturalWidth===1200")
   page.click('#work41')
   page.wait_for_selector('#save41',timeout=45000)
   assert '工程影響圖' in page.input_value('#caption41')
   from smoke55 import check_recipient
   check_recipient(page)
   assert page.input_value('#layout41')=='summary' and not page.is_visible('#pages41')
   assert page.is_checked('#rail41')
   assert page.input_value('#pdfScope58')=='all'
   with page.expect_download(timeout=60000) as dl:
    page.click('#pdfMake58')
   raw=dl.value.path().read_bytes()
   assert raw.startswith(b'%PDF-') and b'%%EOF' in raw[-120:] and len(raw)>10000
   assert page.is_visible('#pdfSave58')
   print('PASS public summary PNG, same filters and full local PDF',len(raw))
   page.click('#back41')
   page.wait_for_selector('#district32')
   for sel in ('#directPdf59','#share41'):
    assert page.is_visible(sel)
   with page.expect_download(timeout=60000) as dl:
    page.click('#directPdf59')
   raw=dl.value.path().read_bytes()
   assert raw.startswith(b'%PDF-') and b'%%EOF' in raw[-120:]
   assert 'HKT' in page.inner_text('#pdfStatus58')
   page.click('#work41')
   page.wait_for_selector('#save41')
   page.select_option('#workKind59','water')
   page.click('#radius59 [data-metres="500"]')
   page.wait_for_selector('#save41',timeout=45000)
   assert '500 m' in page.input_value('#caption41') and '水管' in page.input_value('#caption41')
   assert page.evaluate('radiusM===1000&&Work59.keys.length===18')
   assert page.input_value('#age510')=='all'
   if not page.evaluate("document.getElementById('settings55').open"):
    page.click('#settings55 > summary')
   page.select_option('#age510','5')
   page.wait_for_selector('#save41',timeout=45000)
   assert page.input_value('#age510')=='5' and '近 5 年' in page.input_value('#caption41')
   print('PASS public report registration-year filter')
   print('PASS public direct PDF, Hong Kong time, water and independent 500 m scope')
   page.click('#back41')
   page.wait_for_selector('#district32')
   print('PASS public post cards')
   print('PASS public 1 km',page.inner_text('#district32 .dhead'))
   page.evaluate("pop.close();clearArea();render();true")
   page.evaluate("location.hash='rail=nol.0'")
   page.wait_for_selector('#railAround',timeout=15000)
   assert page.evaluate("!!document.querySelector('#railCard [data-rstop]') && !!assets['rail-osm']")
   print('PASS public rail',page.inner_text('#railCard h2'))
   print('PASS public' ,page.evaluate("[meta.checked,shown.length,gazette.length,performance.getEntriesByName('atlas-ready')[0].startTime]"))
   break
  except Exception:
   if i==5:raise
   time.sleep(8)
 b.close()
