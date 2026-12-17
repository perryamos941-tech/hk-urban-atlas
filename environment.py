"""EPD public facts only. A representative point never supplies a construction boundary."""
import datetime as dt, json, re, sys, hashlib, os
import recovery513 as rec
from pathlib import Path
from collections import defaultdict
from shapely.geometry import shape,Point
from journal import dump,sig
from tracking import require
ROOT=Path('environment')
IDS={'eia':'1694592602848_49157','cnp':'1664940858993_72368'}
CREDIT='© 香港特別行政區政府及相關機構 · 環境保護署 · 空間數據共享平台 CSDI · 本站整理'
TERMS='https://portal.csdi.gov.hk/csdi-webpage/doc/TNC'
def fetch(k):
 url='https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_'+IDS[k]+'/MapServer/0/query?where=1%3D1&'
 def get(params,stage):
  result=json.loads(rec.fetch(url+params,k,stage,timeout=55,limit=16000000,fmt='json'))
  require(isinstance(result,dict) and 'error' not in result,'error response')
  return result
 total=get('returnCountOnly=true&f=json','count')['count']
 fields=('PERMIT_NO,PERMIT_TYPE_CHIN,VALIDITY,ISSUE_ON,SITE_ADDRESS_ENG,SITE_ADDRESS_CHIN,DISTRICT_CHIN'
         if k=='cnp' else 'Applicatio,EIA_Applic,Title_of_t,Chinese_Ti,Register_N')
 d=get('outFields='+fields+'&outSR=4326&f=geojson','data')
 require(type(total) is int and not d.get('exceededTransferLimit') and not (d.get('properties') or {}).get('exceededTransferLimit') and total==len(d['features'])>0,'partial')
 for feature in d['features']:
  for name in fields.split(','):
   if name not in feature['properties']:raise KeyError(name)
 return d['features']
def text(s):
 v=re.sub(r'(?<!\d)\d{4}[ -]?\d{4}(?!\d)','…',s or '')
 v=' '.join(v.split())
 require(len(v)<1400 and not re.search(r'@|<script|javascript:|\b[0-9]{8}\b|https?://',v,re.I),'text')
 return v
def key(s):return re.sub(r'\W','',s.lower())
def iso(s):return dt.date.fromisoformat(s).isoformat()
def parse(k,f,today):
 a=f['properties'];g=f['geometry'];xy=g['coordinates']
 if k=='eia':
  require(g['type']=='MultiPoint' and len(xy)==1,'not single point')
  xy=xy[0]
 else:require(g['type']=='Point','not point')
 x,y=xy;require(113.7<x<114.6 and 22.1<y<22.61,'coordinates')
 r=dict(x=round(x,7),y=round(y,7))
 if k=='cnp':
  start,end=map(iso,a['VALIDITY'].split(' - '));issue=iso(a['ISSUE_ON'])
  require(start<=end,'dates')
  require(issue<=today,'futureIssue')
  require(issue<=start,'lateIssue')
  id=a['PERMIT_NO'];require(re.fullmatch('[A-Z]{2}-[A-Z0-9-]+',id),'permit')
  kind=a['PERMIT_TYPE_CHIN'];require(kind in ('一般建築工程','撞擊式打樁工程'),'kind')
  en=text(a['SITE_ADDRESS_ENG']);title=text(a['SITE_ADDRESS_CHIN']) or en
  require(title,'address')
  r.update(id=id,title=title,kind=kind,issue=issue,start=start,end=end)
  codes=set(re.findall(r'\b[A-Z]{1,4}/[0-9]{4}/[0-9]{2,3}\b',en+' '+title))
  if len(codes)==1:r['contract']=codes.pop()
  if re.search(r'various|territory.wide|throughout|new territories (east|west) and|全港|多處|不同地點',en+' '+title,re.I) or a.get('DISTRICT_CHIN')=='跨區域':r['wide']=True
 else:
  id=a['Applicatio'];require(re.fullmatch(r'EIA-\d+/\d{4}',id),'eia id')
  status=a['EIA_Applic'].lower()
  if status.startswith('quashed'):status='批准已撤銷'
  elif status in ['approved with condition','approved with conditions']:status='有條件批准'
  elif status=='approved without conditions':status='無條件批准'
  else:status='待核實'
  en=text(a['Title_of_t']);title=re.sub(r'(?<=[一-鿿]) +(?=[一-鿿])','',text(a['Chinese_Ti'])) or en
  require(title,'title')
  r.update(id=id,title=title,en=en,status=status,reg=text(a['Register_N']))
 return r
def update(k,features,old,today):
 seen={};bad=defaultdict(int);prior={r['id']:r for r in old.get('rows',[])}
 for f in features:
  try:r=parse(k,f,today)
  except (ValueError,TypeError,AttributeError) as exc:
   bad[str(exc) if str(exc) in ('dates','lateIssue','futureIssue','coordinates','kind','text','permit') else 'schema']+=1;continue
  i=r['id'];require(i not in seen,'duplicate')
  v=prior.get(i,{})
  r['first']=v.get('first',today)
  r['new']=v.get('new',bool(old) and k=='cnp')
  seen[i]=r
 require(len(seen)>=max(1,.9*len(features),.8*sum(1 for r in prior.values() if not r.get('missing') and r.get('end',today)>=today)),'abnormal')
 if k=='eia':require(max(i[-4:] for i in seen)>=max([i[-4:] for i in prior] or ['0000']),'rollback')
 n=len(seen)
 for i,r in prior.items():
  if i not in seen:seen[i]=dict(r,missing=r.get('missing',False) or r.get('end',today)>=today)
 print(k,'received',len(features),'valid',n,'quarantine',dict(bad))
 return dict(source=IDS[k],baseline=bool(old.get("ok") and old.get("rows")),credit=CREDIT,terms=TERMS,ok=today,checked=today,received=len(features),bad=dict(bad),status='ok',rows=sorted(seen.values(),key=lambda x:x['id']))
def sync(root=ROOT,get=fetch,today=None,force=False,only=None):
 today=today or dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date().isoformat()
 if only is not None and IDS.keys().isdisjoint(only):return
 root.mkdir(exist_ok=True)
 for k in ("cnp","eia"):
  if only is not None and k not in only:continue
  p=root/(k+'.json');old=json.loads(p.read_bytes()) if p.exists() else {}
  require(today>=max(old.get('ok',''),old.get('checked','')),'clock')
  if only is None and k=='eia' and old and not force and old['status']=='ok' and 0<=(dt.date.fromisoformat(today)-dt.date.fromisoformat(old['ok'])).days<7:continue
  try:
   out=update(k,get(k),old,today)
  except Exception as exc:
   rec.note(k,exc)
   if not old:raise
   print('FALLBACK',k,type(exc).__name__)
   out=dict(old,status='fallback',checked=today)
  else:rec.note(k)
  p.with_suffix('.tmp').write_bytes(dump(out));p.with_suffix('.tmp').replace(p)
def assets(records,put,root=ROOT):
 names=defaultdict(set);codes=defaultdict(set)
 for r in records:
  for a in [r['title']]+r.get('aliases',[]):
   if a and len(key(a))>=7:names[key(a)].add(r['pid'])
  for c in re.findall(r'\b[A-Z]{1,4}/[0-9]{4}/[0-9]{2,3}\b',r['title']+' '+r.get('label','')):codes[c].add(r['pid'])
 zones={n:shape(g) for n,g in json.load(open('site/zones.json')).items()}
 m={};links={};archive=defaultdict(list)
 for k in IDS:
  d=json.loads((root/(k+'.json')).read_bytes());rows=d.pop('rows')
  m[k]=d;require(d['credit']==CREDIT and d['source']==IDS[k],'credit')
  live=[]
  for r in rows:
   require('PERMITTEE' not in str(r) and r.keys()<=set('x y id title en status reg kind issue start end wide contract missing first new'.split()),'unsafe')
   r['zone']=next((n for n,z in zones.items() if z.covers(Point(r['x'],r['y']))),'')
   if k=='cnp' and r['end']<d['checked'] and not r.get('missing',False):
    archive[r['end'][:7]].append(r);continue
   if r.get('missing'):continue
   hits=names[key(r['title'])]|names[key(r['en'])] if k=='eia' else codes.get(r.get('contract'),set())
   if len(hits)==1 and not r.get('wide') and r.get('status') not in ['批准已撤銷','待核實']:
    r['pid']=next(iter(hits));links[r['id']]=r['pid']
   live.append(r)
  put(k,dict(d,rows=live))
 for month,rs in archive.items():put('cnp-'+month,dict(rows=rs,credit=CREDIT,terms=TERMS))
 put('environment-meta',dict(m,months=sorted(archive,reverse=True),links=links))
 print('links',len(links))
if __name__=='__main__':
 if '--local' in sys.argv:
  sync(get=lambda k:json.load(open('/tmp/eia4/'+k[0]+'4'))['features'],force=True)
 else:sync(force='--force' in sys.argv)
