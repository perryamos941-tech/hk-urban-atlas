import json,gzip,hashlib,re
from pathlib import Path
from shapely.geometry import shape,mapping
import shutil,rights52
from version53 import stamp_version
site=Path('dist')
site.mkdir(exist_ok=True)
if any(site.iterdir()):raise RuntimeError('Use a clean dist directory')
for f in Path('site').iterdir():shutil.copyfile(f,site/f.name)
# Bundle the controller into the versioned core, avoiding another startup request.
with (site/'atlas.js').open('a') as dest:
 for script in ('work59','geo510','fac511','deck','near54','future56','land511'):
  dest.write('\n;'+Path(script+'.js').read_text())
with (site/'plus.css').open('a') as dest:dest.write('\n'+Path('deck.css').read_text())
def read(n):return json.loads((site/(n+'.json')).read_bytes())
def enc(o):return json.dumps(o,ensure_ascii=False,separators=(',',':')).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def size(o):return len(gzip.compress(enc(o),6))
o=read('osm');m=o['map'];p=read('projects');j=read('changes')
import housingnames
housingnames.apply(p['records'])
(site/'projects.json').write_bytes(enc(p))
# print('sizes',size(p),size(p['meta']['north']),size([r['g'] for r in p['records']]),{k:str(v)[:44] for k,v in m.items()})
v={}
def put(name,d):
 d=rights52.public(name,d)
 b=enc(d);v[name]=digest(b)
 (site/(name+'.json')).write_bytes(b)
 print('asset',name,len(b),size(d))
import extra511,inventory511,recovery513
put('sources52',rights52.index())
import environment,works,ledger
ledger.pack(put)
extra511.pack(put)
inventory511.notices(read,put)
import planning,integrity5
planning.package(put)
import evidence53
evidence53.package(put)
(site/'planning.js').write_text('\n;'.join(Path(name+'.js').read_text() for name in ('evidence53','names54','clues57','local54','card56','planning')))
v['planning_ui']=digest((site/'planning.js').read_bytes())
import construction
worksites=json.loads(construction.DB.read_bytes())
construction.validate(worksites,{})
import occupancy
visible,op_period=occupancy.apply(worksites)
construction.validate(visible,{})
put('construction',visible)
archive=json.load(open('replay.json'))
assert archive['checked']==p['meta']['checked']
put('replay',archive)
works.pack(put)
environment.assets(p['records'],put)
roads={k:m.pop(k) for k in ('minor','park','extra')}
put('streets',dict(roads,licence=o['licence']))
# Keep the original low-zoom cartography available even on an offline build.
from collections import defaultdict
import math
from mobility import OUT,verify
tiles=defaultdict(list)
if OUT.exists():
 snap=json.loads(OUT.read_bytes())
 verify(snap,{})
 integrity5.clues(snap,put)
 shutil.copyfile(OUT,site/'mobility.json')
 # Keep only regional checksums in the initial document.
 regions=defaultdict(dict)
 for scale in (40,100,200):
  for i,row in enumerate(snap['paths']):
   xs,ys=zip(*row[-1])
   for a in range(math.floor(min(xs)*scale),math.floor(max(xs)*scale)+1):
    for b in range(math.floor(min(ys)*scale),math.floor(max(ys)*scale)+1):
     tiles[(a,b)].append([i,*row])
  for (a,b),lines in tiles.items():
   name=f'g{scale}_{a}_{b}'
   buf=enc(dict(lines=lines,licence=snap['licence']))
   (site/(name+'.json')).write_bytes(buf)
   regions[f'net{a*10//scale}_{b*10//scale}'][name]=digest(buf)
  tiles.clear()
 for name,hashes in regions.items():put(name,hashes)
 o['places']=snap['places'];o['licence']=snap['licence']
 m['roadDate']=snap['date']
 del tiles,snap
put('names',dict(places=o['places'],licence=o['licence']))
put('context',dict(land=m['land'],text=m['text'],licence=read('osm')['licence']))
m['land']=[mapping(shape(g).simplify(.0011,preserve_topology=True)) for g in m['land']]
m['text']=[t for t in m['text'] if t[3]<=10]

for k in ('minor','park'):m[k]=[]
m['extra']=[]
for r in p['records']:
 del r['url'],r['publisher']
put('regions',p['meta']['north'])
for r in p['meta']['north']:del r['geo']
bundle=dict(p=p,map=m,licence=o['licence'],zones=read('zones'),journal=j)
assert size(rights52.public('start',bundle))<=350000,'Initial data budget exceeded'
put('start',bundle)
import rail_pack
rail_pack.pack(put,site)
def put_health(name,data):
 if name=='health5':
  data['inventory']=inventory511.report(read)
  data['recovery']=recovery513.publish()
 put(name,data)
integrity5.report(p,put_health)
# Keep source hashes separate from the public distribution hashes.
manifest=read('manifest')
for n in ('projects','changes','zones','landmarks'):
 data=enc(rights52.public(n,read(n)))
 (site/(n+'.json')).write_bytes(data)
 if n+'.json' in manifest['hashes']:manifest['hashes'][n+'.json']=digest(data)
(site/'manifest.json').write_bytes(enc(manifest))
if 'localities5' not in v:put('localities5',dict(points={},date='',licence=o['licence']))
shutil.copyfile('search5.js',site/'search5.js')
v['search5']=digest((site/'search5.js').read_bytes())
core=site/'atlas.js'
core.write_text(Path('health513.js').read_text()+';'+Path('plan_entry.js').read_text()+';'+Path('footprint.js').read_text().replace('OP_PERIOD',op_period)+';'+Path('landview.js').read_text()+';'+Path('district.js').read_text()+'\n;'+core.read_text())
with (site/'plus.css').open('a') as out:out.write('\n'+Path('district.css').read_text()+'\n'+Path('footprint.css').read_text()+'\n'+Path('planning.css').read_text()+'\n'+Path('local54.css').read_text())
(site/'poster.js').write_text('\n;'.join(Path(name+'.js').read_text() for name in ('rail58','dev510','snapshot58','summary58','poster55','export58','poster')))
with (site/'plus.js').open('a') as out:out.write('\n;'+Path('share55.js').read_text())
with (site/'plus.css').open('a') as out:out.write('\n'+Path('poster.css').read_text()+'\n'+Path('future56.css').read_text()+'\n'+Path('card56.css').read_text()+'\n'+Path('district59.css').read_text()+'\n'+Path('work59.css').read_text())
with (site/'plus.css').open('a') as out:
 for name in ('fac511','land511'):out.write('\n'+Path(name+'.css').read_text())
shutil.copyfile('district_worker.js',site/'district_worker.js')
for n in ['poster','district_worker','landmarks','vector','vendor','plus','atlas','lookup','location','environment','works','decoder','rail']:
 f=site/(n+('.json' if n=='landmarks' else '.js'))
 if f.exists():v[n]=digest(f.read_bytes())
import pdf_assets58
v.update(pdf_assets58.prepare(site))
f=site/'index.html'
s=stamp_version(f.read_text())
if OUT.exists():
 s=s.replace('下載本站使用的 OSM 衍生地圖及地名資料庫</a>','下載全港概覽</a> · <a href="mobility.json" download>下載街道及地名資料庫（ODbL 1.0）</a>')
s=s.replace('/*ASSETS*/{}',json.dumps(v))
for n in ['vendor','plus','location','environment']:
 if n in v:s=s.replace('src="'+n+'.js"','src="'+n+'.js?v='+v[n]+'"')
s=s.replace('href="plus.css"','href="plus.css?v='+digest((site/'plus.css').read_bytes())+'"')
preloads=''.join(f'<link rel="preload" as="script" href="{n}.js?v={v[n]}">' for n in ['vendor','plus','location','environment','atlas'])
s=s.replace('</title>','</title>'+preloads)
f.write_text(s)
# Opt-in offline snapshot is atomic and scoped to the project path.
shell={'index.html':digest(f.read_bytes())}
for name in ['vendor','plus','location','environment','atlas','planning','search5','poster','lookup','district_worker']:
 h=v['planning_ui' if name=='planning' else name]
 shell[name+'.js?v='+h]=h
for name in ['start','planning','evidence53','localities5','plan-points','health5','sources52','names','landmarks','context']:
 h=v[name];shell[name+'.json?v='+h]=h
h=digest((site/'plus.css').read_bytes())
shell['plus.css?v='+h]=h
(site/'offline5.js').write_text(Path('offline5.js').read_text().replace('/*SHELL*/{}',json.dumps(shell)))
