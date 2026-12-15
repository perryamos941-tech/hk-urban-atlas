"""Weekly independent ODbL layer, sourced from the HK regional extract."""
from pathlib import Path
import datetime as dt,hashlib,json,subprocess,re,sys,tempfile
OUT=Path('mobility.json')
url='https://download.geofabrik.de/asia/china/hong-kong/hong-kong-latest.osm.pbf'
def check(cond,name):
 if not cond:raise ValueError(name)
def factory(t):
 # Gazetteer only. Neither the name nor the OSM geometry identifies a planning site.
 if not (t.get('landuse')=='industrial' or t.get('building') in ('factory','industrial') or
         t.get('man_made')=='works' or t.get('industrial') in ('factory','manufacturing','works')):return
 if any(k in t for k in ('shop','office','highway','railway','public_transport','amenity','tourism')):return
 n=(t.get('name:zh-Hant') or t.get('name:zh') or t.get('name') or '').strip()
 if re.search(r'[@<>]|\d|電話|手機|分店|門市|專門店|商店',n):return
 # Some bilingual names include an English translation after the Chinese name.
 n=re.split(r'\s+(?=[a-zA-Z])',n,maxsplit=1)[0]
 if not re.fullmatch('[一-鿿]{2,28}(?:[廠厂]|製造中心|生產中心)(?:有限公司)?',n):return
 en=t.get('name:en','')
 if not re.fullmatch(r"[a-zA-Z .,&'()-]{2,64}",en) or re.search(r'www\.|\.com|\.hk',en,re.I):en=''
 short=re.sub('[製制](?!造|品)(?=[一-鿿]{1,3}[廠厂](?:有限公司)?$)','',n)
 alias='搜尋變體 '+short if short!=n else ''
 return n,' · '.join(x for x in (en,alias) if x)
def verify(new,old):
 check('ODbL 1.0' in new['licence'],'licence')
 check(new['date']>=old.get('date','2026-12-14'),'older snapshot')
 for k,floor in [('paths',50000),('places',30000)]:
  check(len(new[k])>=max(floor,.9*len(old.get(k,[]))),k+' loss')
 check(len(json.dumps(new,ensure_ascii=False).encode())<75000000,'size')
def refresh(local=None):
 import osmium
 old=json.loads(OUT.read_bytes()) if OUT.exists() else {}
 now=dt.datetime.now(dt.timezone.utc)
 with tempfile.TemporaryDirectory() as tmp:
  f=Path(tmp)/'hk.osm.pbf'
  def get(suffix,dest):
   subprocess.run(['curl','--proto','=https','--proto-redir','=https','-fsSL','--retry','1','--max-time','100','--max-filesize','140000000',url+suffix,'-o',str(dest)],check=True)
  md=Path(tmp)/'digest'
  if local:
   f=Path(local);md=f.with_suffix('.md5')
  else:get('.md5',md)
  expected=md.read_text().split()[0].lower()
  check(re.fullmatch('[a-f0-9]{32}',expected),'digest')
  import construction
  same_source=expected==old.get('md5')
  same=same_source and old.get('factoryIndex')==1
  if same and construction.DB.exists() and json.loads(construction.DB.read_bytes())['date']==old.get('date'):return
  if not local:get('',f)
  check(hashlib.md5(f.read_bytes()).hexdigest()==expected,'MD5 mismatch')
  r=osmium.io.Reader(str(f));stamp=r.header().get('osmosis_replication_timestamp');r.close()
  check(stamp and (old.get('stamp','')<stamp or same_source and old.get('stamp')==stamp) and dt.datetime.fromisoformat(stamp.replace('Z','+00:00'))<=now+dt.timedelta(hours=1),'timestamp')
  try:construction.update(f,stamp)
  except Exception as exc:print('::warning::Retaining previous OSM construction snapshot',str(exc)[:120])
  if same:return
  roads=[];names={}
  def name(t):
   def clean(s):
    return s if s and len(s)<=65 and not re.search(r'[<>@]|\d{8}|https?://|[\x00-\x1f]',s,re.I) else ''
   n=clean(t.get('name:zh-Hant') or t.get('name:zh') or t.get('name'))
   en=clean(t.get('name:en'))
   return n,en if en!=n else ''
  def inside(x,y):return 113.8<x<114.47 and 22.14<y<22.57
  def point(t,x,y,way=False):
   if not inside(x,y):return
   k=('車站' if t.get('railway') in ('station','halt','tram_stop') or (t.get('railway')=='stop' and t.get('subway')=='yes') else '道路' if way and 'highway' in t else '地名' if 'place' in t else '屋苑' if t.get('landuse')=='residential' else '公園' if t.get('leisure')=='park' else '商場' if t.get('shop')=='mall' else '設施' if t.get('amenity') in ('university','school','hospital','library','community_centre','clinic','college') else '建築' if 'building' in t else '')
   industrial=factory(t)
   if industrial:
    k='工廠地標'
    n,e=industrial
   elif k:n,e=name(t)
   else:return
   if not n:return
   if k=='車站' and not n.endswith('站') and re.search('[一-龥]',n):n+='站'
   key=(n,e,k)
   if key not in names:names[key]=[]
   names[key].append((round(y,6),round(x,6)))
  class Extract(osmium.SimpleHandler):
   def node(self,n):
    if n.location.valid() and ('name' in n.tags or 'name:zh' in n.tags or 'name:zh-Hant' in n.tags):point(n.tags,n.location.lon,n.location.lat)
   def way(self,w):
    t=w.tags;h=t.get('highway');rail=t.get('railway') in ('rail','tram','light_rail','subway')
    if not (h or rail or 'name' in t or 'name:zh' in t or 'name:zh-Hant' in t) or len(w.nodes)<2:return
    if any(not q.location.valid() for q in w.nodes):return
    xy=[(round(q.lon,5),round(q.lat,5)) for q in w.nodes]
    mid=xy[len(xy)//2]
    if w.is_closed() and not h:mid=tuple(sum(c)/len(c) for c in zip(*xy[:-1]))
    point(t,*mid,True)
    if not (rail or h in ('footway','path','steps','pedestrian','cycleway','service','residential','living_street','unclassified','track','primary','secondary','tertiary','trunk','motorway')) or t.get('area')=='yes':return
    if not all(inside(*p) for p in xy):return
    level=t.get('layer','0');level=max(-6,min(6,int(level))) if re.fullmatch(r'-?\d{1,2}',level) else 0
    kind=1 if rail else 2 if h in ('footway','path','steps','pedestrian','cycleway','track') else 3 if h in ('service','residential','living_street','unclassified') else 4
    grade=1 if t.get('bridge','no') not in ('no','0') else -1 if t.get('tunnel','no') not in ('no','0') else 0
    roads.append([kind,level or grade,grade,name(t)[0],xy])
  Extract().apply_file(str(f),locations=True)
  places=[]
  for (n,e,k),arr in names.items():
   if k=='道路':
    y,x=[sum(c)/len(c) for c in zip(*arr)]
    arr=[min(arr,key=lambda p:(p[0]-y)**2+(p[1]-x)**2)]
   used=[]
   for y,x in arr:
    if any(abs(y-a)+abs(x-b)<.004 for a,b in used):continue
    used.append((y,x));places.append([n,y,x,k,e])
  print('Indexed factory landmarks',sum(r[3]=='工廠地標' for r in places))
  new=dict(factoryIndex=1,stamp=stamp,date=stamp[:10],md5=expected,paths=roads,places=places,licence='© OpenStreetMap contributors · Geofabrik HK · ODbL 1.0 https://opendatacommons.org/licenses/odbl/1-0/ https://www.openstreetmap.org/copyright')
  verify(new,old)
  try:
   import plan_osm
   plan_osm.refresh(f,stamp)
  except Exception as exc:print('::warning::Retained planning references',str(exc)[:80])
  print(stamp,len(roads),len(places))
  try:
   import rail_geo
   rail_geo.refresh(f,stamp)
  except Exception as exc:
   print('::warning::Rail geometry retained',str(exc)[:120])
  tmpfile=OUT.with_suffix('.tmp')
  tmpfile.write_text(json.dumps(new,ensure_ascii=False,separators=(',',':')))
  tmpfile.replace(OUT)
if __name__=='__main__':refresh(*sys.argv[1:])
