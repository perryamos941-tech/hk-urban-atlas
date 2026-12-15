"""Refresh the map's 2D estate index from DPO ALS. Never export the raw archive."""
import collections
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unicodedata
import zipfile

source='https://www.als.gov.hk/data/ALS-GeoJSON.zip'
catalog='https://data.gov.hk/tc-data/dataset/hk-dpo-als_01-als/resource/badb05e2-864b-4ba3-876b-0bfec8fc8fb8'
terms='https://data.gov.hk/tc/terms-and-conditions'
credit='資料來源及知識產權屬香港特別行政區政府、數字政策辦公室及相關機構 · DATA.GOV.HK 地址搜尋服務，屋苑位置由本站概算'
DEST=Path(__file__).with_name('site')/'landmarks.json'
HK=dt.timezone(dt.timedelta(hours=8))
MAX_ZIP=300*1024**2
# Source contains public-housing Chi3dAddress / Eng3dAddress arrays. Never
# serialize premises objects, GeoAddress, building IDs or unfiltered labels.
UNSAFE=re.compile(r'[<>@]|PRIVATE_CANARY|TPB_PRIVATE|https?://|\d{8}|[A-Z]{1,2}\d{6}\([A0-9]\)|(?<!\d)[2356789]\d{3}[ -]\d{4}|(?:[0-9一二三四五六七八九十百零〇]{1,5}[樓室層]|單位|樓層|\b(?:flat|unit|floor|room|suite|rm)\b|\b\d+\s*/\s*F\b|[A-Z]室)',re.I)
TOWER=r'(?:第)?[A-Z0-9一二三四五六七八九十百東西南北-]{1,6}[座幢棟](?:\([0-9A-Z]{1,4}\))?'
PHASE=r'第?[一二三四五六七八九十0-9A-Z]{1,5}期'

def require(ok,msg):
 if not ok:raise ValueError(msg)

def tidy(s):
 if s is None:return ''
 require(isinstance(s,str),'text schema')
 return ' '.join(unicodedata.normalize('NFKC',s).split())

def validpoint(x,y):
 return all(type(n) in (float,int) and math.isfinite(n) for n in (x,y)) and 113.7<x<114.6 and 22.13<y<22.61

def features(path):
 require(0<Path(path).stat().st_size<=MAX_ZIP,'archive size')
 with zipfile.ZipFile(path) as z:
  members=[m for m in z.infolist() if m.filename.startswith('als_addresses_(') and m.filename.lower().endswith(('.json','.geojson'))]
  require(18<=len(members)<=500 and len({m.filename for m in members})==len(members),'archive coverage')
  require(sum(m.file_size for m in members)<=3*1024**3,'expanded size')
  for m in members:
   require('/' not in m.filename and chr(92) not in m.filename and 0<m.file_size<=400*1024**2,'archive member')
   # Read one district at a time. No ZIP entries are ever extracted to disk.
   doc=json.loads(z.read(m))
   require(doc.get('type')=='FeatureCollection' and type(doc.get('features')) is list and doc['features'],'district schema')
   for f in doc['features']:
    require(f.get('type')=='Feature','feature schema')
    yield f
   del doc

def build(path):
 towers=collections.defaultdict(set)
 groups=collections.defaultdict(set)
 for f in features(path):
  p=f['properties']['Address']['PremisesAddress']
  c=p.get('ChiPremisesAddress',{});e=p.get('EngPremisesAddress',{})
  name=tidy(c.get('ChiEstate',{}).get('EstateName'))
  if not name:continue
  en=tidy(e.get('EngEstate',{}).get('EstateName'))
  st=c.get('ChiStreet',{});se=e.get('EngStreet',{})
  num=tidy(st.get('BuildingNoFrom'))
  if not re.fullmatch('[0-9]{1,5}[A-Za-z]?',num):num=''
  street=tidy(st.get('StreetName'));eng=tidy(se.get('StreetName'))
  if not street or not re.search('[一-鿿]',name):continue
  if any(UNSAFE.search(v) for v in (name,en,street,eng)):continue
  g=f['geometry']
  require(g['type']=='Point' and type(g['coordinates']) is list and len(g['coordinates'])>=2,'point schema')
  x,y=g['coordinates'][:2]
  if not validpoint(x,y):continue
  key=name,en,street,num,eng
  groups[key].add((y,x))
  b=tidy(c.get('BuildingName'));ph=tidy(c.get('ChiEstate',{}).get('ChiPhase',{}).get('PhaseName',''))
  if re.fullmatch(TOWER,b):
   if not re.fullmatch(PHASE,ph):ph=''
   towers[key].add((ph+b,y,x))
 out=[]
 for key,pts in sorted(groups.items()):
  name,en,st,num,eng=key
  y,x=[sum(t)/len(t) for t in zip(*sorted(pts))]
  if any(math.hypot(a-y,b-x)>.008 for a,b in pts):continue
  alias=' · '.join(filter(None,[en,st+(num+'號' if num else ''),(num+' '+eng.title()).strip()]))
  row=[name,round(y,6),round(x,6),'屋苑／地標',alias]
  if towers[key]:row.append(sorted(towers[key]))
  out.append(row)
 return out

def validate(rows,previous=None):
 require(type(rows) is list and 10000<len(rows)<=100000,'index size')
 ids={}
 for r in rows:
  require(isinstance(r,list) and len(r) in (5,6),'place schema')
  name,y,x,kind,alias=r[:5]
  require(kind=='屋苑／地標' and validpoint(x,y),'place coordinates')
  require(0<len(name)<=100 and 0<len(alias)<=320 and re.search('[一-鿿]',name) and not UNSAFE.search(name) and not UNSAFE.search(alias),'place text')
  require((name,alias) not in ids,'duplicate alias')
  ids[name,alias]=(y,x)
  for b,yy,xx in (r[5] if len(r)==6 else []):
   require(len(b)<25 and re.fullmatch('(?:'+PHASE+')?'+TOWER,b) and validpoint(xx,yy) and math.hypot(yy-y,xx-x)<.009,'tower')
 require(any(n=='朗天峰' and 'HAVA' in a and '十八鄉路39號' in a and abs(y-22.4377)<.0005 and abs(x-114.0301)<.0005 for (n,a),(y,x) in ids.items()),'landmark regression')
 if previous:
  require(.95*len(previous)<=len(rows)<=1.25*len(previous),'count drift')
  groups=collections.Counter();kept=collections.Counter()
  for name,y,x,_,alias,*_rest in previous:
   key=(round(y,1),round(x,1))
   groups[key]+=1
   pos=ids.get((name,alias))
   if pos:
    require(math.hypot(pos[0]-y,pos[1]-x)<.01,'position jump')
    kept[key]+=1
  require(sum(kept.values())>=.95*len(previous),'alias drift')
  require(all(kept[k]>=.80*n for k,n in groups.items() if n>=20),'regional loss')

def download(path):
 # Fixed government host. Bound retries, size, elapsed time and temporary storage.
 subprocess.run(['curl','--proto','=https','--proto-redir','=https','--max-redirs','2','-fsSL','--max-filesize',str(MAX_ZIP),'--max-time','105','--retry','1','--output',str(path),source],check=True,timeout=220)

def refresh(dest=DEST, *, today=None, force=False, path=None, fetch=download):
 automated=path is None
 today=today or dt.datetime.now(HK).date()
 old=json.loads(dest.read_bytes()) if dest.exists() else {}
 if old:
  require(old['source']==source,'unexpected address source')
  validate(old['places'])
  if old.get('checked') and not force and path is None:
   age=(today-dt.date.fromisoformat(old['checked'])).days
   require(age>=0,'clock rollback')
   if age<7:return 'current'
 try:
  with tempfile.TemporaryDirectory() as tmp:
   if path is None:
    path=Path(tmp)/'als.zip'
    fetch(path)
   rows=build(path)
   validate(rows,old.get('places'))
   with open(path,'rb') as f:checksum=hashlib.file_digest(f,'sha256').hexdigest()
  # Round-trip through JSON so the exact public content is checked before replace.
  day=today.isoformat()
  payload=dict(source=source,credit=credit,catalog=catalog,terms=terms,checked=day,archive_sha256=checksum,places=rows)
  data=json.loads(json.dumps(payload,ensure_ascii=False,allow_nan=False))
  data['content_since']=(old.get('content_since') or day) if data['places']==old.get('places') else day
  buf=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
  validate(json.loads(buf)['places'],old.get('places'))
  with tempfile.TemporaryDirectory(dir=dest.parent) as td:
   candidate=Path(td)/'landmarks.json'
   candidate.write_bytes(buf)
   os.replace(candidate,dest)
  print('ALS verified',day,len(rows),'estates',checksum[:16])
  return 'refreshed'
 except Exception as exc:
  if not old or not automated:raise
  print('::warning::ALS refresh failed, retaining previous verified snapshot',old.get('checked','legacy'),type(exc).__name__)
  return 'fallback'

if __name__=='__main__':
 if sys.argv[1:]==['--refresh']:
  print('ALS',refresh(force=os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch'))
 elif len(sys.argv)==2:refresh(path=Path(sys.argv[1]))
 else:raise SystemExit('Use landmarks.py --refresh or landmarks.py ALS-GeoJSON.zip')
