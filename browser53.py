"""End-to-end B/C search checks. Derive cases and collision pairs from this release."""
from collections import defaultdict
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, re, shutil, sys, threading
from playwright.sync_api import sync_playwright

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('dist')
def read(name):
 return json.loads((root/(name+'.json')).read_bytes())

items={r[0]:r for r in read('planning')['items']}
evidence=read('evidence53')['rows']
assert set(evidence)<=items.keys()
buckets=defaultdict(set)
index={'lot':defaultdict(set),'door':defaultdict(set)}
for ident,row in evidence.items():
 for kind,allowed in [('lot',{'single','multi'}),('door',{'exact'})]:
  rec=row.get(kind)
  if not rec:continue
  state=rec['status']
  buckets[kind,state].add(ident)
  if state not in allowed:
   assert not rec.get('keys')
   continue
  assert rec['keys']
  for key in rec['keys']:
   address=(items[ident][3],key) if kind=='door' else key
   index[kind][address].add(ident)

peers=defaultdict(set)
for groups in index.values():
 for ids in groups.values():
  if len(ids)>1:
   for ident in ids:peers[ident].update(ids-{ident})
filters={
 '':set(items),
 'lot':buckets['lot','single']|buckets['lot','multi'],
 'multi':buckets['lot','multi'],
 'history':buckets['lot','history'],
 'partial':buckets['lot','partial'],
 'door':buckets['door','exact'],
 'unclear':set().union(*(group for (kind,state),group in buckets.items() if kind=='door' and state!='exact')),
 'related':set(peers),
}
assert all(filters.values()),'missing reference evidence'
lots=index['lot']
# Pick short/long numeric collisions, e.g. different lots 7 and 70 in one D.D.
collisions=[]
for long,ids in lots.items():
 m=re.match(r'^((?:DD|SD) \d+ LOT )(\d+)',long)
 if not m:continue
 for i in range(1,len(m[2])):
  short=m[1]+m[2][:i]
  if short in lots and ids-lots[short]:collisions.append((short,ids-lots[short]))
assert collisions,'No same-series lot prefix pair in test data'
short,other=sorted(collisions,key=lambda pair:pair[0])[0]
urban=next(k for k in lots if re.fullmatch('[A-Z]+ [0-9]+',k) and not k.startswith(('DD ','SD ')))
door_id,street=next((i,evidence[i]['door']['aliases']) for i in sorted(filters['door'])
 if len(evidence[i]['door']['aliases'])>=2 and re.match(r'^[1-9][1-9]\d* [A-Z]',evidence[i]['door']['aliases'][1]))
door_typo=street[1][1:]
compact=short.replace('DD ','DD').replace('SD ','SD').replace('LOT ','LOT')
dotted=short[0]+'.'+short[1]+'.'+short[2:]
examples=[(label,lots[short])for label in (short,compact,dotted.lower())]
examples.extend([(urban,lots[urban]),(urban.replace(' ','').lower(),lots[urban])])
examples.extend((alias,{door_id})for alias in street)
# A second or subsequent Chinese lot may have no prefix in the original text.
next_id,next_lot=next((i,a)for i in sorted(filters['multi'])
 for a in evidence[i]['lot']['aliases'][3::2] if a not in items[i][1])
examples.append((next_lot,{next_id}))
for kind in index:
 assert any(len(ids)>1 for ids in index[kind].values())
print('Reference filters', {k:len(v)for k,v in filters.items()}, 'collision pairs',len(collisions))

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass

def run(browser,url,width):
 p=browser.new_page(viewport=dict(width=width,height=844),has_touch=width<1000,service_workers='block')
 p.set_default_timeout(14000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.route('https://**/*',lambda req:req.abort())
 if width==320:p.route('**/search5.js*',lambda req:req.abort())
 ev=p.evaluate
 def fits():
  assert ev("pop.scrollWidth<=pop.clientWidth+2"),('horizontal overflow',width)
 def ids():
  return set(ev("[...document.querySelectorAll('#data44 [data-case]')].map(e=>e.dataset.case)"))
 def cases():
  return int(p.inner_text('#data44 h3').split()[0].replace(',',''))
 def search(term):
  # Wait for the debounced render even if the result totals happen to be equal.
  if p.input_value('#query44')!=term:
   ev("window.old53=document.querySelector('#data44 h3')")
   p.fill('#query44',term)
   p.wait_for_function("!window.old53.isConnected && !!document.querySelector('#data44 h3')")
  return ids()
 def detail(ident):
  p.locator('#data44 [data-case="'+ident+'"]').click()
  p.wait_for_selector('#evidenceDetail53')
  assert ident in p.inner_text('#workspace h3')
  assert '不計入附近發展總數' in p.inner_text('#workspace')
  if not items[ident][5]:assert not p.locator('#pin44').count()
  fits()
  return p.inner_text('#evidenceDetail53')

 p.goto(url)
 p.wait_for_function("searchReady&&!document.querySelector('#boot')")
 ev("chooseBase('simple');true")
 initial=ev("shown.length")
 # Global search uses a worker. Also repeat with the worker disabled at narrow width.
 p.click('#findAtlas')
 p.locator('#q').press_sequentially(short,delay=8)
 p.wait_for_function("$('ps44')?.textContent.includes('宗')")
 preview=p.inner_text('#ps44')
 p.click('#ps44')
 p.wait_for_selector('#evidenceFilter53')
 assert p.input_value('#query44')==short
 assert lots[short]<=ids() and not other & ids()
 assert re.search(r'(?<!\d)'+str(cases())+r'\s*宗',preview.replace(',','')),('worker mismatch',width)
 search('')
 for value,want in filters.items():
  p.select_option('#evidenceFilter53',value)
  assert cases()==len(want) and ids()<=want,(value,cases(),len(want))
  fits()
 # Combine both filters with all 18 district selections, including zero results.
 districts=sorted({r[3]for r in items.values() if r[3].endswith('區')})
 assert len(districts)==18
 for value in ('lot','door'):
  p.select_option('#evidenceFilter53',value)
  for d in districts:
   p.select_option('#area44',d)
   want={i for i in filters[value] if items[i][3]==d}
   assert cases()==len(want) and ids()<=want,(d,value,cases(),len(want))
  p.select_option('#area44','')
 p.select_option('#evidenceFilter53','')
 for query,want in examples:
  assert want<=search(query),('missing search result',width)
 assert door_id not in search(door_typo),'street number substring matched'
 for query,other_ids in collisions:
  actual=search(query)
  assert lots[query]<=actual and not actual & other_ids,'lot number substring matched'
 # Every supported classification has a user-facing explanation.
 if width==390:
  for (kind,state),group in sorted(buckets.items()):
   if not group:continue
   ident=min(group)
   assert ident in search(ident)
   assert ('地段' if kind=='lot' else '門牌') in detail(ident),(kind,state)
   p.click('#back44')
   assert p.input_value('#query44')==ident and ident in ids()
  print('PASS B/C reference details',len(buckets),'observed cases by status')
 # Navigate between verified references without merging their favourites.
 for kind in ('lot','door'):
  group=next(group for group in index[kind].values() if len(group)>1)
  ident=min(group)
  p.select_option('#evidenceFilter53','related')
  assert ident in search(ident)
  detail(ident)
  links=set(ev("[...document.querySelectorAll('[data-related53]')].map(e=>e.dataset.related53)"))
  assert links and links<=peers[ident] and links & (group-{ident}),kind
  target=min(links & (group-{ident}))
  p.click('#follow44')
  assert ev("Object.keys(PlanEntry.follows())")==[ident]
  p.locator('[data-related53="'+target+'"]').first.click()
  assert target in p.inner_text('#workspace h3')
  assert ev("Object.keys(PlanEntry.follows())")==[ident]
  p.click('#back44')
  assert p.input_value('#evidenceFilter53')=='related' and p.input_value('#query44')==ident
  assert ident in ids()
  detail(ident)
  p.click('#follow44')
  assert not ev("Object.keys(PlanEntry.follows())")
  p.click('#back44')
 # Tap-through from a case to its canonical key should find the same case.
 for ident in (min(lots[urban]),door_id):
  p.select_option('#evidenceFilter53','')
  assert ident in search(ident)
  detail(ident)
  chip=p.locator('[data-refquery53]').first
  query=chip.get_attribute('data-refquery53')
  chip.click()
  p.wait_for_selector('#query44')
  assert p.input_value('#query44')==query and ident in ids()
  fits()
 assert initial==ev('shown.length') and not errors,errors
 p.close()
 print('PASS lot + door search, 18 districts, reference links and bookmarks',width)

with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path=shutil.which('google-chrome')or shutil.which('chromium'),args=['--no-sandbox'])
   for width in (390,320,1360):run(browser,'http://127.0.0.1:'+str(server.server_port)+'/',width)
   browser.close()
 finally:server.shutdown()
