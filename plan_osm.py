"""Independent named buildings and reference nodes from Geofabrik HK."""
from collections import defaultdict
from pathlib import Path
import re,json
OUT=Path('plan-osm.json')
def refresh(path,stamp):
 import osmium
 index=defaultdict(set)
 pinned={}
 class Scan(osmium.SimpleHandler):
  def node(self,o):
   if not o.location.valid():return
   p=(round(o.location.lat,7),round(o.location.lon,7))
   if o.id in (3064088746,3063938224):pinned[str(o.id)]=p
   if o.tags.get('addr:housenumber') or o.tags.get('building'):self.add(o,p)
  def way(self,o):
   if not o.tags.get('building') or not o.is_closed() or not all(n.location.valid()for n in o.nodes):return
   from shapely.geometry import Polygon
   if len(o.nodes)<4:return
   g=Polygon([(n.lon,n.lat)for n in o.nodes])
   if not g.is_valid or g.area>.000003:return
   a=g.representative_point()
   self.add(o,(round(a.y,7),round(a.x,7)))
  def add(self,o,p):
   if not(22.13<p[0]<22.59 and 113.75<p[1]<114.55):return
   t=o.tags
   n=t.get('name:zh')or t.get('name:zh-Hant')or t.get('name','').split(' ')[0]
   if re.fullmatch('[一-鿿A-Za-z0-9]{4,24}(?:大廈|中心|商場|廣場|工業樓|酒店|花園|大樓|工廠)',n):index[n].add(p)
 Scan().apply_file(str(path),locations=True)
 rows={k:next(iter(a))for k,a in sorted(index.items())if len(a)==1}
 if len(rows)<700 or len(pinned)!=2:raise ValueError('reference coverage loss')
 d=dict(date=stamp[:10],licence='© OpenStreetMap contributors · Geofabrik HK · ODbL 1.0 https://www.openstreetmap.org/copyright https://opendatacommons.org/licenses/odbl/1-0/',points=rows,nodes=pinned)
 if OUT.exists():
  old=json.loads(OUT.read_bytes())
  if d['date']<old['date']or len(rows)<len(old['points'])*.8:raise ValueError('OSM regression')
  for k,p in pinned.items():
   if max(abs(x-y) for x,y in zip(p,old['nodes'][k]))>.0004:raise ValueError('check moved reference')
 tmp=OUT.with_suffix('.next');tmp.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')));tmp.replace(OUT)
 print(len(rows),pinned)
