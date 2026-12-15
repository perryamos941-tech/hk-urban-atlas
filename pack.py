import json,gzip,hashlib,re
from pathlib import Path
from shapely.geometry import shape,mapping
import shutil
site=Path('dist')
site.mkdir(exist_ok=True)
if any(site.iterdir()):raise RuntimeError('Use a clean dist directory')
for f in Path('site').iterdir():shutil.copyfile(f,site/f.name)
def read(n):return json.loads((site/(n+'.json')).read_bytes())
def enc(o):return json.dumps(o,ensure_ascii=False,separators=(',',':')).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def size(o):return len(gzip.compress(enc(o),6))
o=read('osm');m=o['map'];p=read('projects');j=read('changes')
# print('sizes',size(p),size(p['meta']['north']),size([r['g'] for r in p['records']]),{k:str(v)[:44] for k,v in m.items()})
v={}
def put(name,d):
 b=enc(d);v[name]=digest(b)
 (site/(name+'.json')).write_bytes(b)
 print('asset',name,len(b),size(d))
import environment
environment.assets(p['records'],put)
roads={k:m.pop(k) for k in ('minor','park','extra')}
put('streets',dict(roads,licence=o['licence']))
put('names',dict(places=o['places'],licence=o['licence']))
for k in ('minor','park'):m[k]=[]
m['extra']=[]
for r in p['records']:
 del r['url'],r['publisher']
put('regions',p['meta']['north'])
for r in p['meta']['north']:del r['geo']
bundle=dict(p=p,map=m,licence=o['licence'],zones=read('zones'),journal=j)
assert size(bundle)<=350000,'Initial data budget exceeded'
put('start',bundle)
for n in ['landmarks','vector','vendor','plus','atlas','lookup','location','environment']:
 f=site/(n+('.json' if n=='landmarks' else '.js'))
 if f.exists():v[n]=digest(f.read_bytes())
f=site/'index.html'
s=f.read_text().replace('/*ASSETS*/{}',json.dumps(v))
for n in ['vendor','plus','location','environment']:
 if n in v:s=s.replace('src="'+n+'.js"','src="'+n+'.js?v='+v[n]+'"')
s=s.replace('href="plus.css"','href="plus.css?v='+digest((site/'plus.css').read_bytes())+'"')
f.write_text(s)
