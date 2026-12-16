"""Verified search references for current public planning decisions. No site geometry."""
from collections import Counter
from pathlib import Path
import datetime as dt, hashlib,json,os,re,shutil,tempfile
from concurrent.futures import ThreadPoolExecutor
import landmarks as als
import tpb53 as t
import registry53,lot53,street53
from planning import require, save

DB=Path('evidence53.json')
CREDIT='資料來源及知識產權歸香港特別行政區政府、城市規劃委員會、地政總署、數字政策辦公室、民政事務總署及相關機構 · DATA.GOV.HK 及空間數據共享平台 CSDI。配對由本站推算，只供搜尋及核對，並非官方地界。'
LINKS=dict(lot=registry53.CATALOG,door=als.catalog,zones='https://data.gov.hk/tc-data/dataset/hk-had-json1-hong-kong-administrative-boundaries',planning='https://data.gov.hk/tc-data/dataset/'+t.catalog.DATASETS['apps'])
KINDS={'lot':{'single','multi','history','partial','unknown','ambiguous'},'door':{'exact','conflict','range','unknown','ambiguous'}}
def read(p):return json.loads(p.read_bytes())
def stamp(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def fingerprints(visible):return {k:t.digest(v)[:24] for k,v in visible.items()}
def safe(s):
 return isinstance(s,str) and 0<len(s)<100 and re.fullmatch(r"[A-Z0-9一-鿿 .'-]+",s) and not re.search(r'\d{8}|PRIVATE|C[S]UID|PRN|https|\d+樓|室|單位',s,re.I)
def check_rows(kind,rows,visible):
 require(set(rows)<=visible.keys(),'unpublished input')
 for key,r in rows.items():
  fields={'status','aliases'}
  require(r['status'] in KINDS[kind],'unknown category')
  a=r['aliases']
  require(type(a)is list and len(a)<=(128 if kind=='lot' else 4) and all(safe(x) for x in a),'alias policy '+kind)
  if kind=='lot':
   fields.add('count')
   require(type(r['count'])is int and 0<=r['count']<10000,'lot count')
  if r['status'] in ('single','multi','exact'):
   fields.add('keys')
   ks=r['keys']
   require(type(ks)is list and len(set(ks))==len(ks)>0 and set(ks)<=set(a),'unverified key')
   if kind=='lot':
    require(ks==a[::2] and len(ks)==r['count'] and (len(ks)>1)==(r['status']=='multi'),'inconsistent lot set')
   else:
    require(ks==a[:1] and ks[0].endswith('號') and visible[key][-1]!='待核實','unverified address')
  elif kind=='door':require(not a,'unverified alias')
  require(set(r)==fields,'unexpected output')
def quality(kind,rows,visible,prev=None):
 check_rows(kind,rows,visible)
 n=sum(r['status'] in ('single','multi','exact')for r in rows.values())
 baseline=prev.get('matched',0) if prev else 0
 require((len(rows)>=4000 and n>=400 if kind=='lot' else len(rows)>=200 and n>=30),'reference coverage')
 require(not baseline or baseline*.75<=n<=baseline*1.5,'match count drift')
 return n
def current(layer,fp):
 return {k:v[1]for k,v in layer.get('entries',{}).items()if v[0]==fp.get(k)}
def status(kind,layer,visible,fp):
 rows=current(layer,fp)
 check_rows(kind,rows,visible)
 stats=dict(Counter(r['status'] for r in rows.values()))
 return rows,dict(checked=layer.get('checked'),attempt=layer.get('attempt'),total=len(rows),counts=stats,
    digest=layer.get('digest','')[:16],state='fallback' if layer.get('failed') or layer.get('scope')!=t.digest(fp) else 'ok')
def public(db,visible):
 fp=fingerprints(visible);meta={};out={}
 for kind in KINDS:
  rows,meta[kind]=status(kind,db.get(kind,{}),visible,fp)
  for k,r in rows.items():out.setdefault(k,{})[kind]=r
 return dict(credit=CREDIT,source=LINKS,terms=[als.terms,registry53.TERMS],meta=meta,rows=out)
def package(put):
 visible=t.snapshot()
 db=read(DB)if DB.exists()else {}
 data=public(db,visible)
 for k,v in data['meta'].items():
  print('BC53 public',k,v['state'],v['checked'],v['counts'])
 put('evidence53',data)
def due(kind,prev,scope,today,archive):
 if prev.get('scope')!=scope or prev.get('failed') or not prev.get('checked'):return True
 age=(today-dt.date.fromisoformat(prev['checked'])).days
 require(age>=0,'reference clock')
 return age>=30 or kind=='door' and prev.get('digest')!=archive

def build(kind,inputs,folder,archive,zones,today,local=False):
 if kind=='lot':
  data=(registry53.metadata if local else registry53.download)(folder)
  return lot53.match({k:a[:2]for k,a in inputs.items()},folder),data['digest']
 if not archive.exists():als.download(archive)
 digest=stamp(archive)
 if not local:require(digest==read(als.DEST).get('archive_sha256'),'address index version mismatch')
 return street53.match(inputs,archive,zones,today=today),digest

def update(db,visible,today,requested,inputs,produce):
 # A stale decision cannot inherit a previous event's matching keys.
 fp=fingerprints(visible);scope=t.digest(fp)
 result=dict(db)
 day=today.isoformat()
 def calculate(kind):
  previous=db.get(kind,{})
  try:
   rows,digest=produce(kind,inputs)
   count=quality(kind,rows,visible,previous)
   print('BC53 checked',kind,len(rows),'records',count,'matched',digest[:16])
   return dict(scope=scope,checked=day,attempt=day,digest=digest,matched=count,
               entries={k:[fp[k],r]for k,r in sorted(rows.items())})
  except Exception as exc:
   print('::warning::BC53 retained',kind,type(exc).__name__)
   if not previous.get('checked'):raise
   return dict(previous,attempt=day,failed=True)
 with ThreadPoolExecutor(2)as pool:
  result.update(zip(requested,pool.map(calculate,requested),strict=True))
 return result

def refresh(folder=None,xml=None,path=DB,force=False):
 today=dt.datetime.now(als.HK).date()
 visible=t.snapshot()
 db=read(path) if path.exists() else {}
 scope=t.digest(fingerprints(visible))
 zones=read(Path('site/zones.json'))
 zones=zones.get('zones',zones)
 with tempfile.TemporaryDirectory()as tmp:
  work=Path(tmp);local=folder is not None
  archive=folder/'als.zip' if local else work/'als.zip'
  if local:als_digest=stamp(archive)
  else:
   def retain(p):
    als.download(p)
    shutil.copyfile(p,archive)
   print('ALS',als.refresh(force=force,fetch=retain))
   als_digest=read(als.DEST).get('archive_sha256')
  requested=[k for k in KINDS if force or due(k,db.get(k,{}),scope,today,als_digest)]
  if not requested:
   print('BC53 verified reference content current')
   return
  try:inputs=t.pairs(visible,(lambda q:(xml/('q'+q)).read_bytes()) if xml else None)
  except Exception as exc:
   if not all(db.get(k,{}).get('checked') for k in requested):raise
   print('::warning::BC53 retained after bilingual source failure',type(exc).__name__)
   result={**db,**{k:dict(db[k],failed=True,attempt=today.isoformat())for k in requested}}
  else:
   def produce(k,apps):return build(k,apps,folder or work,archive,zones,today,local)
   result=update(db,visible,today,requested,inputs,produce)
  public(result,visible)
  save(path,dict(credit=CREDIT,source=LINKS,terms=[als.terms,registry53.TERMS],**{k:result[k] for k in KINDS}))

if __name__=='__main__':refresh(force=os.getenv('GITHUB_EVENT_NAME')=='workflow_dispatch')
