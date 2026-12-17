"""One version for the page, both menus, the release record and live checks."""
import re

VERSION='V0.5.10'
EDITION=r'(<small id="edition">)[^<]*(</small>)'
INFO=r'(<dialog id="info">[^<]*<div class="row"><b>HK Urban Atlas\s+)[^<]*(</b>)'

def stamp_version(html):
 if not re.fullmatch(r'V\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?',VERSION):
  raise ValueError('invalid Atlas version')
 for pattern in (EDITION,INFO):
  html,n=re.subn(pattern,lambda m:m[1]+VERSION+m[2],html)
  if n!=1:raise ValueError('missing or duplicate Atlas version label')
 return html

def verify_version(html,core,menu):
 # The generated header is also the only source read by the JS menu.
 assert stamp_version(html)==html, 'inconsistent header or credits'
 for script in (core,menu):
  assert not re.search(r'\bV\d+\.\d+\.',script),'hardcoded runtime version'
 assert not re.search(r"""\(['"]edition['"]\)\.(textContent|innerHTML)\s*=""",core),'header overwritten'
 assert 'versionTop' in menu and 'versionDetail' in menu

def check_panel(page):
 # Exercise the same controls on the packaged and publicly served sites.
 page.evaluate('moreMenu()')
 assert page.locator('#edition').text_content().strip()==VERSION
 assert page.locator('#versionTop').inner_text()=='HK Urban Atlas · '+VERSION
 assert page.locator('#versionDetail').inner_text()=='網站版本 · '+VERSION
 assert page.locator('#checkedDetail').inner_text()=='發展資料檢查 · '+page.evaluate("meta.checked.slice(0,16).replace('T',' ')")+'（香港時間）'
 assert page.locator('#osmDetail').inner_text()=='OSM 街道及地名 · '+page.evaluate("base.roadDate||'沿用原有概覽'")
 assert page.evaluate('pop.scrollWidth<=pop.clientWidth+2')
 page.get_by_role('button',name='資料說明及授權',exact=True).click()
 assert page.locator('#info').is_visible()
 assert page.locator('#info .row b').first.inner_text().split()==['HK','Urban','Atlas',VERSION]
 page.evaluate('info.close()')

def check_references(page):
 # Follow the visible coverage link. Compare what users see on both screens.
 page.evaluate('moreMenu()')
 page.get_by_role('button',name=re.compile('^資料日期及覆蓋')).click()
 page.wait_for_selector('#references53')
 article=page.locator('#health5 article').filter(has=page.locator('#references53')).inner_text()
 targets=[('lot','已配對地段 '),('door','單一門牌參考 ')]
 page.click('#references53')
 page.wait_for_selector('#evidenceFilter53')
 counts={}
 for kind,prefix in targets+[('related',None)]:
  page.select_option('#evidenceFilter53',kind)
  n=int(page.inner_text('#data44 h3').split()[0].replace(',',''))
  counts[kind]=n
  if prefix:assert prefix+str(n)+' 宗' in article,(kind,n,article)
  if n:
   page.locator('#data44 [data-case]').first.click()
   page.wait_for_selector('#evidenceDetail53')
   if kind=='related':assert page.locator('button[data-related53]').count()>0
   page.click('#back44')
   assert page.input_value('#evidenceFilter53')==kind
 assert page.evaluate('pop.scrollWidth<=pop.clientWidth+2')
 page.evaluate('pop.close()')
 print('PASS planning reference filters and linked records',counts)
