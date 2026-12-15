"""Lands Department public facts. Never persist full government responses."""
import json, datetime as dt, hashlib, re, subprocess, time, os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
REG=json.loads(Path('lands.json').read_text())
GROUPS={'housing':list(REG)[:4],'lots':['land_sale'],'notices':['land_notice']}
CREDIT='© 香港特別行政區政府・地政總署，資料來自 CSDI 及 DATA.GOV.HK，相關知識產權屬政府及提供機構。本站整理及簡化，非官方。'
def check(v,key):
 if not v:raise ValueError(key)
def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def digest(x):return hashlib.sha256(encode(x).encode()).hexdigest()[:24]
def request(url):
 for i in range(3):
  try:
   raw=subprocess.check_output(['curl','--proto','=https','-fsS','--max-filesize','90000000','--max-time','95',url])
   a=json.loads(raw);check('error' not in a,'error response');return a
  except (ValueError,subprocess.CalledProcessError):
   if i==2:raise
   time.sleep(2**(i+1))
def schema(k,s):
 v=REG[k];fields={f['name']:f['alias']for f in s['fields']}
 check(all(fields.get(n)==v['aliases'][n]for n in v['fields'].values()),'field drift')
 check(s['geometryType']=='esriGeometry'+('Polygon' if k=='land_notice' else 'Point'),'geometry')
def date(v):
 m=re.fullmatch(r'(\d{4})年(\d+)月(\d+)日',v)
 return dt.date(*map(int,m.groups())).isoformat() if m else ''

# Publication_Date can contain multiple Gazette days. Keep the original
# text in the journal/identity and derive a separate ISO key for display.
_months={m:i for i,m in enumerate('january february march april may june july august september october november december'.split(),1)}
_gazette=re.compile(r'(?<!\d)(?:(\d{1,2})\s*(?:and|&)\s*)?(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})(?!\d)',re.I)
def latest_notice(raw):
 days=[]
 for extra,day,month,year in _gazette.findall(raw):
  for d in (extra,day):
   if not d:continue
   try:days.append(dt.date(int(year),_months[month.lower()],int(d)))
   except (KeyError,ValueError):continue
 for y,m,d in re.findall(r'(?<!\d)(\d{4})[-年](\d{1,2})[-月](\d{1,2})日?(?!\d)',raw):
  try:days.append(dt.date(int(y),int(m),int(d)))
  except ValueError:continue
 return max(days).isoformat() if days else ''

def source_period(k,rows):
 if k=='land_notice':return max((latest_notice(r['published']) for r in rows),default='')
 field='sold' if k=='land_sale' else 'published'
 return max((r.get(field,'') for r in rows),default='')

def normalize(k,feature):
 import shapely
 from shapely.geometry import shape, mapping, box
 v=REG[k];p=feature['properties']
 a={f:re.sub(r'<br */?>',' ',str(p[n] or '')).strip()for f,n in v['fields'].items()}
 check(not re.search(r'@|PRIVATE_CANARY|<[^>]+>|\b[0-9]{8}\b',encode({n:t for n,t in a.items()if n!='part'})),'private')
 if k!='land_notice':
  for n in ('published','eta','exit','cancel','effective','grant','sold'):
   if n in a:
    raw=a[n];a[n]=date(raw)
    check(a[n] or n=='sold' or (raw in ('N.A.','') and n in ('effective','eta')),'date')
  if 'units' in a:
   a['units']=int(a['units'].replace(',',''));check(0<a['units']<50000,'units')
 g=shape(feature['geometry'])
 check(not g.is_empty and box(113.7,22.1,114.6,22.62).covers(g),'bounds')
 if k=='land_notice':
  check(g.geom_type in ('Polygon','MultiPolygon'),'notice')
  if not g.is_valid:g=g.buffer(0)
  original=g;g=shapely.set_precision(g.simplify(.000012),.000001)
  if g.is_empty or abs(g.area-original.area)>original.area*.02:g=original
  check(g.is_valid and not g.is_empty,'polygon')
 else:check(g.geom_type=='Point','point')
 a.update(source=k,g=json.loads(json.dumps(mapping(g))))
 return a
def batch(k,ids,features):
 check(ids and len(set(ids))==len(ids)==len(features) and set(ids)=={t['properties']['OBJECTID']for t in features},'partial')
 return sorted([normalize(k,f)for f in features],key=digest)
def fetch(k):
 v=REG[k];check(re.fullmatch('landsd_rcd_[0-9_]+',v['id']),'id')
 url='https://portal.csdi.gov.hk/server/rest/services/common/'+v['id']+'/FeatureServer/0'
 s=request(url+'?f=json');schema(k,s)
 q=url+'/query?where=1%3D1&'
 ids=sorted(request(q+'returnIdsOnly=true&f=json')['objectIds'])
 fields='OBJECTID,'+','.join(v['fields'].values())
 size=min(80 if k=='land_notice' else 400,s['maxRecordCount'])
 rows=[]
 for i in range(0,len(ids),size):
  b=request(q+'objectIds='+','.join(map(str,ids[i:i+size]))+'&outFields='+fields+'&outSR=4326&f=geojson')
  check(not b.get('exceededTransferLimit'),'limit');rows+=b['features']
 check(request(q+'returnCountOnly=true&f=json')['count']==len(ids),'count')
 return batch(k,ids,rows)
def sync():
 from ledger import update
 path=Path('observations.json')
 db=json.loads(path.read_bytes()) if path.exists() else {}
 today=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date().isoformat()
 for group,keys in GROUPS.items():
  try:
   with ThreadPoolExecutor(4)as pool:rows=list(pool.map(fetch,keys))
   prior=db.get(group,{})
   if not prior or os.getenv('DOUBLE_READ'):
    with ThreadPoolExecutor(4)as pool:check(rows==list(pool.map(fetch,keys)),'unstable')
   db[group]=update(prior,keys,rows,today)
   print(group,list(map(len,rows)))
  except Exception as e:
   print('::warning::'+group+' retained '+type(e).__name__)
   if group in db:db[group]['fallback']=today
   if os.getenv('DOUBLE_READ'):raise
 check('housing'in db,'no residential baseline')
 tmp=path.with_suffix('.tmp');tmp.write_text(encode(db));tmp.replace(path)
if __name__=='__main__':sync()
