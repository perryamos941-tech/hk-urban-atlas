"""V0.5.3 C. In-memory 2D address experiment only. Never write points, units or source rows."""
from pathlib import Path
import sys, re, json, hashlib
from collections import defaultdict
from landmarks import features, validpoint
from research53bc import norm, RISK, ENDED, CORE, hits, zone_index, rebuild, lot, other_lot

def test(places, plan, zones):
 by_district=zone_index(zones)
 idx=defaultdict(set);no_geometry=0
 for f in features(places):
  st=f['properties']['Address']['PremisesAddress'].get('ChiPremisesAddress',{}).get('ChiStreet',{})
  n=norm(st.get('BuildingNoFrom')or'')
  rua=norm(st.get('StreetName')or'')
  m=norm(st.get('BuildingNoTo')or'')
  if not re.fullmatch(r'[0-9]{1,5}[A-Z]?',n)or (m and m!=n) or not re.fullmatch('[一-鿿][一-鿿A-Z-]{1,17}',rua):continue
  if (f.get('geometry')or{}).get('type')!='Point' or len(f['geometry'].get('coordinates') or [])<2:no_geometry+=1;continue
  x,y=f['geometry']['coordinates'][:2]
  if validpoint(x,y):idx[rua+n+'號'].add((x,y))
 res=defaultdict(list)
 for _,addr,t,district,events,*_ in plan['items']:
  a=norm(addr)
  found=hits(a,idx)
  s=len(found)==1 and len(idx[next(iter(found))])==1
  strict=s and not RISK.search(a) and not re.search('地段|丈量|地庫|樓層',a) and len(re.findall(r'[0-9]+[A-Z]?號',a))==1
  same=strict and by_district(*next(iter(idx[next(iter(found))])))=={district}
  b=bool(lot(a)[1] or other_lot(a))
  r=[True,bool(found),s,strict,same,same and not b,b or same]
  res['all'].append(r)
  if events[-1][2] in ENDED:continue
  if '福利' in t:res['welfare'].append(r)
  if not CORE.intersection(t):continue
  res['core'].append(r)
  if '小型屋宇' not in t:res['nonSmall'].append(r)
  for term in ('分層／私人住宅','安老','學校','醫療','小型屋宇'):
   if term in t:res[term].append(r)
  if all(e[3]==plan['through'][0]for e in events):res['latestNewCore'].append(r)
 fields=('cases','streetHit','uniquePoint','strict','district','outsideTextB','textBOrStreet')
 return dict(quarter=plan['through'][0],no_geometry=no_geometry,keys=len(idx),multiple=sum(len(v)>1 for v in idx.values()),groups={k:dict(zip(fields,map(sum,zip(*v))))for k,v in res.items()})
if __name__=='__main__':
 path=Path(sys.argv[1]);zone=json.load(open(sys.argv[2]+'/zones.json'))
 plan=rebuild(Path('.'),'q2-xml',{}) if '--historical' in sys.argv else json.load(open(sys.argv[2]+'/planning.json'))
 out=test(path,plan,zone.get('zones',zone))
 with path.open('rb')as f:out['archive']=hashlib.file_digest(f,'sha256').hexdigest()
 print(json.dumps(out,ensure_ascii=False))
