"""Withhold conflicting community features. No official geometry or address in the published database."""
from pathlib import Path
from shapely import STRtree
from shapely.geometry import Point,shape
import json,hashlib,re
from tracking import parse
REVIEW=Path('occupancy-check.json')
def signature(db):
 return hashlib.sha256(json.dumps(db['features'],separators=(',',':')).encode()).hexdigest()
def review(db,raw,total,places,prior):
 events=parse(56,raw.decode('utf8'),total).values()
 period=max(e['date'] for e in events)
 if period<prior.get('period','2026-09') or len(events)<max(2000,.9*prior.get('count',0)):raise ValueError('permit rollback')
 rows=db['features']
 geos=[shape({'type':'MultiPolygon','coordinates':c})for _,_,c in rows]
 index=STRtree(geos)
 # Require the exact street number and street as well as spatial containment.
 towers={}
 for r in places:
  if len(r)<6:continue
  addr=r[4].split(' · ')[-1].strip().casefold()
  if re.match(r'^\d+[a-z]? ',addr):
   towers.setdefault(addr,[]).extend(Point(x,y)for _,y,x in r[5])
 withheld=set()
 for e in events:
  if e['date']<'2023-01' or e['units']<10 or not re.fullmatch('[A-Z]+[0-9]+/20[0-9]{2}/OP',e['op']):continue
  pt=Point(e['x'],e['y'])
  for i in index.query(pt,predicate='within'):
   ref,flag,_=rows[i];g=geos[i]
   if g.area*1.15e10>15000:continue
   # A conflict suppresses the outline only. Never label an estate complete by proximity.
   withheld.add(ref)
   if not flag&2:continue
   for tower in towers.get(e['addr'].split(',')[0].strip().casefold(),[]):
    if not g.contains(tower):continue
    for j in index.query(tower,predicate='within'):
     if rows[j][1]&1 and g.covers(geos[j]):withheld.add(rows[j][0])
 if prior.get('source')==signature(db):
  withheld.update(prior['omit'])
 if len(withheld)>.25*len(rows):raise ValueError('abnormal omissions')
 return dict(period=period,source=signature(db),count=len(events),omit=sorted(withheld))
def apply(db,raw=None):
 prior=json.loads(REVIEW.read_bytes()) if REVIEW.exists() else {}
 result=prior
 if raw:
  try:
   checked=review(db,raw['bd56'],json.loads(raw['cnt56'])['count'],json.loads(Path('site/landmarks.json').read_bytes())['places'],prior)
   if checked!=prior:
    tmp=REVIEW.with_suffix('.pending')
    tmp.write_text(json.dumps(checked,separators=(',',':')))
    tmp.replace(REVIEW)
   result=checked
  except Exception as exc:print('::warning::Retaining previous occupancy check',type(exc).__name__)
 if result.get('source')!=signature(db):raise ValueError('Unscreened geometry')
 seen=set(result['omit'])
 return {**db,'features':[r for r in db['features'] if r[0] not in seen]},result['period']
