"""Independent ODbL extract. Only OSM fields enter its downloadable database."""
import json, re, datetime as dt, hashlib
from pathlib import Path
from shapely.geometry import shape
DB=Path('construction.json')
credit='© OpenStreetMap contributors · Geofabrik Hong Kong · ODbL 1.0 https://www.openstreetmap.org/copyright https://opendatacommons.org/licenses/odbl/1-0/'
def validate(d,old):
 if set(d)!={'date','licence','features','schema'} or d['licence']!=credit or d['schema']!=1:raise ValueError('format or licence')
 stamp=dt.date.fromisoformat(d['date'])
 if not dt.date.fromisoformat(old.get('date','2026-12-01'))<=stamp<=dt.datetime.now(dt.timezone.utc).date():raise ValueError('snapshot date')
 seen=set();totals=[0,0]
 for ref,flag,c in d['features']:
  if not re.fullmatch('[wr][1-9][0-9]{0,11}',ref) or ref in seen or flag not in (1,2,3):raise ValueError('id/type')
  seen.add(ref)
  for i in range(2):totals[i]+=bool(flag&(1<<i))
  if any(not(113.75<x<114.55 and 22.13<y<22.59) for p in c for r in p for x,y in r):raise ValueError('bounds')
  if any(r[0]!=r[-1] for p in c for r in p):raise ValueError('ring')
  g=shape(dict(type='MultiPolygon',coordinates=c))
  if not g.is_valid or not 0<g.area<.002:raise ValueError('geometry')
 if len(seen)<max(1100,.8*len(old.get('features',[]))) or totals[0]<350 or totals[1]<700 or len(json.dumps(d))>4500000:raise ValueError('abnormal coverage')
 if old and len({r[0] for r in old['features']}&seen)<.7*len(old['features']):raise ValueError('excessive turnover')
def update(path,stamp):
 import osmium
 old=json.loads(DB.read_bytes()) if DB.exists() else {}
 factory=osmium.geom.GeoJSONFactory()
 items=[]
 class Sites(osmium.SimpleHandler):
  def area(self,a):
   flag=int(a.tags.get('building')=='construction')+2*int(a.tags.get('landuse')=='construction')
   if not flag:return
   try:c=json.loads(factory.create_multipolygon(a))['coordinates']
   except (osmium.InvalidLocationError,RuntimeError):return
   c=[[[[round(x,6),round(y,6)] for x,y in ring]for ring in p]for p in c]
   g=shape(dict(type='MultiPolygon',coordinates=c))
   if not g.is_valid or g.area<=0:return
   items.append([('w' if a.from_way() else 'r')+str(a.orig_id()),flag,c])
 Sites().apply_file(str(path),locations=True)
 data=dict(schema=1,date=stamp[:10],licence=credit,features=sorted(items))
 validate(data,old)
 # Never switch to a new weekly geometry set without clearing the permit check.
 import occupancy
 if not occupancy.REVIEW.exists() or json.loads(occupancy.REVIEW.read_bytes()).get('source')!=occupancy.signature(data):
  import build
  occupancy.apply(data,{k:build.download(k) for k in ('bd56','cnt56')})
 tmp=DB.with_suffix('.pending')
 tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
 tmp.replace(DB)
 print('Validated construction footprints',len(items),data['date'])
