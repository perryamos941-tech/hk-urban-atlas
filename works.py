"""Independent HyD / TD observations. No inferred start of construction."""
from pathlib import Path
import recovery513 as rec
import re,datetime as dt,json,subprocess,sys,hashlib,html,os
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree
from shapely.geometry import shape,mapping
from shapely import set_precision
ROOT='https://portal.csdi.gov.hk/server/rest/services/common/hyd_rcd_1629267205230_65124/MapServer/'
TD='https://www.td.gov.hk/datagovhk_tis/traffic-notices/Notices_on_Temporary_Road_Closure.xml'
HK=dt.timezone(dt.timedelta(hours=8))
now=dt.datetime.now(HK)
today=now.date().isoformat()
def require(v,msg):
 if not v:raise ValueError(msg)
def download(u):
 if u==TD:return rec.fetch(u,'closures','notices',timeout=60,limit=40000000,fmt='xml')
 layer=u[len(ROOT):].split('/')[0]
 kind='count' if 'returnCountOnly' in u else 'ids' if 'returnIdsOnly' in u else 'page'
 return rec.fetch(u,'permits',kind+layer,timeout=60,limit=40000000)
def fetch(i):
 url=ROOT+str(i)+'/query?where=1%3D1&'
 def get(args):
  u=url+args
  cache=os.getenv('WORKS_TEST_CACHE')
  if cache:
   f=Path(cache)/hashlib.sha256(u.encode()).hexdigest()
   if f.exists():return json.loads(f.read_bytes())
  raw=download(u);d=json.loads(raw)
  require('error' not in d,'service error')
  if cache:f.write_bytes(raw)
  return d
 count=get('returnCountOnly=true&f=json')['count']
 require(count>0,'empty layer')
 ids=set();rows=[]
 while len(rows)<count:
  r=get('outFields=*&outSR=4326&orderByFields=OBJECTID&resultOffset='+str(len(rows))+'&resultRecordCount=2000&f=geojson')
  require(r['features'],'partial layer')
  for item in r['features']:
   n=item['properties']['OBJECTID']
   require(n not in ids,'duplicate page')
   ids.add(n);rows.append(item)
  print('layer',i,len(rows),count,flush=True)
 require(len(rows)==count,'changed during sync')
 check=get('returnIdsOnly=true&f=json')
 require(len(check['objectIds'])==count and set(check['objectIds'])==ids,'incomplete IDs')
 return rows
def all_layers():
 with ThreadPoolExecutor(3) as pool:return list(pool.map(fetch,range(3)))
from collections import defaultdict,Counter
from shapely.geometry import box
import math
xpfile=Path('excavations.json')
notefile=Path('closures.json')
def save(path,value):
 b=json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
 require(len(b)<65000000,'oversize')
 t=path.with_suffix('.tmp');t.write_bytes(b);t.replace(path)
def load(path):return json.loads(path.read_bytes()) if path.exists() else {}
def category(text):
 s=text.upper()
 if re.search(r'GAS SUPPLY|GAS MAIN|GAS PIPE',s):return 'gas'
 if 'ELECTRICITY SUPPLY' in s:return 'power'
 if re.search('REINSTATEMENT DEFECT|RN DEFECT',s):return 'restore'
 if re.search('SLOPE |LANDSLIP PREVENTIVE',s):return 'slope'
 if re.search('GROUND INVESTIGATION|SITE INVESTIGATION',s):return 'survey'
 if re.search(r'\bSWD\b',s):return 'drain'
 if re.search(r'\bF/[WP]\b|PAVING BLOCK',s):return 'walk'
 if re.search(r'ROAD IMPROVEMENT|ROAD WIDENING|\bC/W\b',s):return 'road'
 if re.search('RESURF|COLD MILL|RE-PAV|REPA[V]|RECONSTRUCTION OF CARRIAGEWAY',s):return 'surface'
 if 'WATER' in s and ('SEWER' in s or 'DRAIN' in s):return 'utility'
 if re.search('LIGHTING|LAMP POST|LAMPPOST',s):return 'light'
 if re.search('FOOTPATH|FOOTWAY|PEDESTRIAN|PAVEMENT REPAIR',s):return 'walk'
 if re.search('PIT COVER|CHAMBER FRAME|M/H COVER|MANHOLE COVER',s):return 'cover'
 if re.search('SEWER|DRAIN|STORM ?WATER',s):return 'drain'
 if re.search('WATER|\\b(FW|SW) (PIPE|MAIN)',s):return 'water'
 if re.search('CABLE|DUCT|TELECOM|FIBRE',s):return 'cable'
 if re.search('ROAD ?WORK|CARRIAGEWAY|ROAD REPAIR|ROAD MAINTENANCE|ROAD RE-ALIGNMENT',s):return 'road'
 if re.search('TRIALS? (HOLE|PIT)',s):return 'trial'
 if re.search('PAVING BLOCKS|TACTILES WARNING',s):return 'walk'
 if 'LIFT' in s:return 'lift'
 if re.search(r'\b(MP|PE|LPB|LPA|PUMPING) MAIN\b|UNDERGROUND PIPES|PIPE LAYING',s):return 'pipe'
 return 'utility' if 'UTILIT' in s else 'other'
def assemble(layers,old,day):
 counts=list(map(len,layers))
 require(len(counts)==3 and all(counts),'missing layers')
 require(old.get('checked','')<=day,'clock rollback')
 for n,prev in zip(counts,old.get('counts',[])):require(n>=prev*.8,'unusual count drop')
 groups={};seen=set();perms=defaultdict(set);hist={k:list(v) for k,v in old.get('history',{}).items()}
 for i,layer in enumerate(layers):
  for row in layer:
   p=row['properties'];num=p['PLAN_ID'];sec=p['SECTION_ID'] or ''
   require(re.fullmatch('[A-Z0-9-]{1,24}',num) and re.fullmatch('[A-Z0-9-]{0,24}',sec),'invalid ID')
   ref=(i,p['REF_ID_1'],p['VERSION']);require(ref not in seen,'duplicate reference');seen.add(ref)
   first,last=[dt.datetime.strptime(p[k],'%Y%m%d').date().isoformat() for k in ['Start_Date','End_Date']]
   require(first<=last,'invalid work dates')
   purpose=' '.join((p['XP_Purpose'] or '').split())
   require(len(purpose)<300 and not re.search(r'@|https?://|\d{8}',purpose,re.I),'review description')
   kind=p['XP_TYPE']
   require(kind in ('Capital Works','Excavation','Emergency','Small Scale Works'),'new permit type')
   geom=shape(row['geometry']);w,s,e,n=geom.bounds
   require(not geom.is_empty and 113.7<w<=e<114.6 and 22.1<s<=n<22.62,'geometry')
   require(geom.geom_type in [('LineString','MultiLineString'),('Polygon','MultiPolygon'),('Point',)][i],'unexpected shape')
   if not geom.is_valid:geom=geom.buffer(0)
   require(not geom.is_empty,'invalid geometry')
   # Keep features with different dates or descriptions distinct even on one permit.
   key=(num,sec,first,last,kind,purpose,p['VERSION'])
   if key not in groups:groups[key]=dict(id=num,section=sec,start=first,end=last,kind=kind,title=purpose,cat=category(purpose),version=p['VERSION'],bounds=[w,s,e,n],geo=[])
   g=groups[key];a,b,c,d=g['bounds'];g['bounds']=[min(a,w),min(b,s),max(c,e),max(d,n)]
   g['geo'].append(mapping(geom))
   perms[num].add((sec,first,last,p['VERSION']))
 for num,periods in perms.items():
  h=hist.setdefault(num,[]);value=sorted([list(t) for t in periods])
  if not h or h[-1][1]!=value:h.append([day,value])
 require(len(perms)>.8*old.get('total',0),'permit loss')
 print('permits',len(perms),'sections',len(groups),'geometry',counts,Counter(g['cat'] for g in groups.values()))
 return dict(baseline=old.get('baseline',min((v[0][0] for v in hist.values()),default=day)),checked=day,counts=counts,total=len(perms),groups=list(groups.values()),history=hist)
def notices(raw):
 rows={}
 require(b'<!DOCTYPE' not in raw.upper(),'xml')
 for item in ElementTree.fromstring(raw).findall('Notice'):
  num=item.findtext('TNID');title=item.findtext('Title_TC') or item.findtext('Title_EN')
  require(num.isdigit() and title,'notice')
  date=dt.datetime.strptime(item.findtext('StartEffectiveDate'),'%d.%m.%Y').date().isoformat()
  body=html.unescape(re.sub('<[^>]+>',' ',item.findtext('Content_TC') or item.findtext('Content_EN') or ''))
  body=re.sub(r'\s+',' ',body).strip()
  body=re.sub(r'\b\d{4}[ -]?\d{4}\b|[\w.+-]+@[\w.-]+','…',body)
  rows[num]=[num,title,date,body]
 require(rows,'empty notices')
 return dict(checked=now.isoformat(timespec='minutes'),rows=sorted(rows.values(),key=lambda r:r[2],reverse=True))
def pack(put):
 d=load(xpfile)
 if d:
  d.setdefault('baseline',d['checked']);index=[];parts=defaultdict(list)
  zones={n:shape(g) for n,g in load(Path('site/zones.json')).items()}
  for j,g in enumerate(d.pop('groups')):
   w,s,e,n=g['bounds'];geom=g.pop('geo')
   g['zones']=[k for k,z in zones.items() if z.intersects(box(w,s,e,n)) and any(z.intersects(shape(r)) for r in geom)]
   g['cat']=category(g['title'])
   g['part']='xp'+str(int((w+e)*10))+'_'+str(int((s+n)*10))
   g['key']=j;g['bounds']=[round(x,7) for x in g['bounds']]
   parts[g['part']].append([j,geom]);index.append(g)
  for key,rows in parts.items():put(key,rows)
  put('permits',dict(d,groups=index))
 if notefile.exists():put('closures',load(notefile))
def sync(only=None):
 old=load(xpfile)
 due=not old or (now.date()-dt.date.fromisoformat(old['checked'])).days>=(now.weekday()-4)%7+1 or now.weekday()==4 and old['checked']!=today
 if (only is None and (due or '--force' in sys.argv)) or (only is not None and 'permits' in only):
  try:save(xpfile,assemble(all_layers(),old,today))
  except Exception as e:
   rec.note('permits',e)
   print('::warning::Retained last excavation snapshot',type(e).__name__)
   if not old:raise
  else:rec.note('permits')
 if only is not None and 'closures' not in only:return
 try:
  fresh=notices(download(TD))
  require(len(fresh['rows'])>=.5*len(load(notefile).get('rows',[])),'unusual notice loss')
  save(notefile,fresh)
 except Exception as e:
  rec.note('closures',e)
  print('::warning::Retained traffic notices',type(e).__name__)
  if not notefile.exists():raise
 else:rec.note('closures')
if __name__=='__main__':sync()
