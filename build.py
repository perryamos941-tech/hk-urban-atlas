from tracking import *
from journal import de_site_id, merge, sig
import recovery513 as rec
import csv,io,facilities,datetime,sys,os
from pathlib import Path
from shapely.geometry import box,mapping
from pyproj import Transformer
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
os.chdir(root)
site=root/'site'
reg=json.loads(Path('registry.json').read_text())
feeds=json.loads(Path('feeds.json').read_text())
approved={k:v for k,v in reg.items() if v.get('status')=='APPROVED'}
zones={k:shape(g) for k,g in json.loads((site/'zones.json').read_text()).items()}
require(len(zones)==18,'districts')
def obtain(k):
 url=feeds[k]
 require(url.startswith(('https://portal.csdi.gov.hk/server/','https://www.archsd.gov.hk/tc/psi/')),'unexpected endpoint')
 if '--fixture' in sys.argv:return Path('../raw',k).read_bytes()
 source=next(s for s in approved if k in inputs(s))
 stage=k if source=='bd' else ('count' if k.endswith('count') else 'data')
 return rec.fetch(url,source,stage,timeout=40,limit=20000000,
                  fmt='csv' if source=='bd' and k.startswith('bd') else 'json')
def inputs(k):
 if k=='bd':return [p+str(n) for n in range(53,57) for p in ('bd','cnt')]
 if k in ('work','plan'):return ['new'+k]
 return [k+'data',k+'count']
def total(raw,key):
 d=json.loads(raw[key]);n=d['count']
 require(type(n) is int and n>0 and 'error' not in d and not d.get('exceededTransferLimit'),'bad layer count')
 return n

def feature_rows(k,raw):
 data=json.loads(raw[k+'data'])
 rows=data['features']
 require('error' not in data and not data.get('exceededTransferLimit') and
         not (data.get('properties') or {}).get('exceededTransferLimit') and
         isinstance(rows,list) and len(rows)==total(raw,k+'count'),'incomplete layer')
 # Object IDs are local to one service. They can catch a duplicate page,
 # but are not foreign keys across the two different Housing Authority feeds.
 ids=[row.get('id',row['properties'].get('OBJECTID')) for row in rows]
 if any(i is not None for i in ids):
  require(None not in ids and len(set(ids))==len(rows),'duplicate or incomplete layer IDs')
 return rows

def sources(k,raw,old,zones):
 results={}
 if k in ['work','plan']:
  tr=Transformer.from_crs(2326,4326,always_xy=True)
  for a in json.loads(raw['new'+k]):
   p=a['listing'];code=p['projectCode'];pid='ac-'+code;t=clean(p['projectTitle'])
   require(t and re.fullmatch('[A-Za-z0-9-]+',code) and pid not in results,'invalid code')
   east,north=[[float(piece.strip().split()[0]) for piece in str(p[col]).split(';') if piece.strip()] for col in ('easting','northing')]
   require(len(east)==len(north)>0,'unpaired coordinates')
   geom=[];ds=[]
   for x,y in [tr.transform(a,b) for a,b in zip(east,north)]:
    names=[n for n,v in zones.items() if v.covers(Point(x,y))]
    require(names,'outside districts '+pid);ds.extend(names)
    geom.append(dict(type='Point',coordinates=[round(x,7),round(y,7)]))
   ds=sorted(set(ds))
   results[pid]=dict(pid=pid,title=t,category='ac',phase='build' if k=='work' else 'plan',url=approved[k]['url'],publisher='建築署',label=code+' · '+p['projectType'],period=p['scheduledProjectCompletion'],start=p['scheduledProjectStart'],g=geom,districts=ds,buildingType=clean(p['buildingType']))
 else:
  for item in feature_rows(k,raw):
   g=json.loads(encode(mapping(shape(item['geometry']))));s=shape(g);p=item['properties'];ds=sorted([n for n,z in zones.items() if z.intersects(s)])
   require(not s.is_empty and ds and box(113.7,22.1,114.6,22.61).covers(s),'bad geometry')
   template=approved[k];url=template['url'];period=units=None;phase='forecast';label='';alias=[]
   if k=='rd':
    id=p['URL'].split('/')[-2].replace('6087th','6087ti');pid='rd-'+id
    require(re.fullmatch('[a-zA-Z0-9_-]+',id),'bad road id')
    label=p['ProjectName'];title=label;phase={'1':'plan','2':'build','3':'done'}[str(p['Status'])]
    if pid in results:
     r=results[pid];require(r['phase']==phase,'road conflict');r['g'].append(g);r['districts']=sorted(set(r['districts']+ds));continue
   elif k=='ce':
    title=p['Traditional_Chinese_Title'];label=p['ProjectCode'].strip();alias=[p['English_Title']];phase={'Completed':'done','Under Construction':'build','Under Planning':'plan'}[p['CategoryID']]
   elif k in ['ho','ha']:
    title=p.get('PROJECT_TITLE_TC') or p['Project_Title_TC'];alias=[p.get('PROJECT_TITLE_EN') or p.get('Project_Title_EN')];period=p['COMPLETION_YEAR'];units=p['ESTIMATED_FLAT_NUMBER'];label=p['DISTRICT_COUNCIL_DISTRICTS_TC']+' · '+p['HOUSING_TYPE_TC']
   elif k=='de':
    title=p['Site_tc'];alias=[p['Site_en']];phase='plan';label=p['Status_tc'];period=p['Estimated_Land_Availability_Year_tc'];u=str(p['Estimated_Flat_Number_About']).replace(',','');units=int(u) if u.isdigit() else None
   elif k in ('walk','noise'):
    label=clean(p['ProjectName'])
    prefix={'UA':'無障礙通道','WC':'行人通道上蓋','DF':'地區行人設施','HEL':'斜坡扶梯及升降機'}[p['ProjectType']] if k=='walk' else '隔音屏障'
    title=prefix+' · '+label;phase={'1':'plan','2':'build','3':'done'}[str(p['Status'])]
   elif k=='water':
    title=clean(p['PROJECT'].split(' / ')[-1]);phase={'UC':'build','C':'done'}[p['PROGRESS']]
   else:raise ValueError('unregistered')
   if k=='de':
    # A repeated name at a separate site gets its own key, regardless of feed order.
    # Duplicate name and geometry are ambiguous, so reject this source snapshot.
    pid=de_site_id(clean(title),g)
   elif k!='rd':
    pid=k+'-'+digest(p['URL'] if k in ('walk','noise') else label if k=='ce' else [title,label])
    if pid in results:pid+='-'+digest(g)
   require(pid not in results and title,'conflict')
   results[pid]=dict(pid=pid,title=clean(title),label=clean(label),phase=phase,category=k,period=period,flats=units,g=[g],districts=ds,aliases=alias)
 return results
allowed=set('title label phase category period flats start g districts events aliases units tags facilities'.split())
def project(k,r):
 require(k in approved,'unapproved')
 item={key:r[key] for key in allowed if r.get(key)!=None}
 if k=='bd':item['aliases']=[item['title'].split(' · ',1)[-1]]
 item.update(origin=k,pid='p-'+digest([k if k not in ('work','plan') else 'ac',r['pid']]),accuracy='B',publisher=approved[k]['provider'],url=approved[k]['url'])
 return item
def scrub(s):
 require(not re.search(r'@|[A-Za-z]{1,2}\d{6}\([\dAa]\)|(?<!\d)[2356789][0-9]{3}[ -]?\d{4}(?!\d)|<script|javascript:|\.pdf\b|HTTP 403|A/[A-Z]+-[A-Z]+/[0-9]+|PRIVATE_CANARY',s,re.I),'sensitive string')
from pyproj import Geod
geo=Geod(ellps='WGS84')
def points(geometries):
 pts=[]
 for g in geometries:
  require(g['type'] in ('Point','MultiPoint'),'unexpected housing geometry')
  pts.extend(g['coordinates'] if g['type']=='MultiPoint' else [g['coordinates']])
 require(pts,'empty housing geometry')
 return pts

def separation(geoms,other):
 return min(geo.inv(*a[:2],*b[:2])[2] for a in points(geoms) for b in points(other))

def associate(homes,spaces,previous=()):
 pairs={};claimed={}
 for lid,x in spaces.items():
  if x['phase']!='plan':continue
  opts=[h for h in homes.values() if not h.get('missing') and h.get('period')==x['year'] and ''.join(h['title'].split())==''.join(x['title'].split())]
  if len(opts)!=1:continue
  h=opts[0]
  d=separation(h['g'],[x['geo']])
  if d<=100:claimed.setdefault(h['pid'],[]).append((lid,d))
 for pid,cases in claimed.items():
  if len(cases)==1:
   lid,d=cases[0];pairs[pid]={**spaces[lid],'distance':round(d)}
 # LOS covers only a subset of homes. Unmatched new sites must not get
 # a facility by proximity alone. An established link that no longer
 # validates on a continuing home blocks the entire two-source replacement.
 linked=[r for r in previous if r['origin']=='ho' and 'openSpace' in r and
         r['phase'] not in ('done','withdrawn','stale')]
 require(pairs and sum(r['pid'] in pairs for r in linked)>=.8*len(linked),'missing housing links')
 confirmed={(''.join(homes[pid]['title'].split()),homes[pid]['period']):pid for pid in pairs}
 for old in linked:
  pid=old['pid']
  key=(''.join(old['title'].split()),old['period'])
  require(confirmed.get(key,pid)==pid,'reassigned housing link')
  if pid not in homes:continue
  require(pid in pairs and pairs[pid]['asof']>=old['openSpace']['asof'] and
          separation(old['g'],homes[pid]['g'])<=100,'housing link mismatch')
 return pairs
def refs(k,raw):
 out={}
 for i,f in enumerate(feature_rows(k,raw)):
  p=f['properties'];g=shape(f['geometry'])
  require(g.is_valid and box(113.7,22.1,114.6,22.61).covers(g),'bad reference')
  if k=='north':
   name=clean(p['Name_Chi']);scrub(name)
   area=float(p['Area_ha'])
   require(name and math.isfinite(area) and area>0,'invalid boundary')
   out[i]=dict(title=name,geo=mapping(g),hectares=round(area,1),url=approved[k]['url'])
  elif p['OS_STATUS']=='Planned':
   require(p['OS_TYPE'] in ('PUBLIC','ANCILLARY'),'unknown type')
   out[i]=dict(phase='plan',year=p['COMPLETION_YEAR'],title=clean(p['BLDG_CHTNM']),geo=mapping(g),usage=p['OS_TYPE'],url=approved[k]['url'],asof=datetime.datetime.fromtimestamp(p['LAST_UPDATE']/1000,datetime.timezone(datetime.timedelta(hours=8))).date().isoformat())
 return out
def download(k):
 try:return obtain(k)
 except Exception as exc:return exc

def groups():
 # Projects can move from plan to work. Public housing and its linked
 # open spaces also form one consistent snapshot. Retry these pairs together.
 paired=[('work','plan'),('ho','los')]
 return [tuple(k for k in g if k in approved) for g in paired]+[
  (k,) for k in approved if not any(k in g for g in paired)]

def verify_baseline(previous):
 m=json.loads((site/'manifest.json').read_bytes())
 j=json.loads((site/'changes.json').read_bytes())
 require(m['checked']==j['checked']==previous['meta']['checked'],'baseline date')
 for f in ('projects.json','changes.json'):
  require(sig((site/f).read_bytes())==m['hashes'][f],'baseline checksum')
 meta=previous['meta']
 require(meta['policies']==approved and set(meta['sources'])==set(approved),'baseline sources')
 require(previous['records'] and all(v.get('ok') for v in meta['sources'].values()),'missing baseline')

def run(only=None,allow_verified=False):
 requested=set(approved) if only is None else set(only)
 require(requested<=set(approved),'unknown project source')
 if not requested:return
 selected={k for group in groups() if requested.intersection(group) for k in group}
 previous=json.loads((site/'projects.json').read_text())
 if allow_verified or only is not None:verify_baseline(previous)
 prior=previous['meta'];prev=[r for r in previous['records'] if r['phase'] not in ('done','withdrawn')]
 day=rec.stamp(rec.now())
 keys=[i for k in approved if k in selected for i in inputs(k)]
 with ThreadPoolExecutor(2) as pool:raw=dict(zip(keys,pool.map(download,keys)))
 records=[];completed={};states={};stats={};latest=prior['latest'];north=[]
 def health(k,ok,checked):
  old=prior['sources'].get(k,{})
  stats[k]=dict(status='ok' if ok else 'fallback',days=120,period=latest if k=='bd' else '',basis='月報' if k=='bd' else '官方資料期',check=checked,ok=checked if ok else old.get('ok',''))
 for group in groups():
  if not group:continue
  if selected.isdisjoint(group):
   records.extend(r for r in prev if r['origin'] in group and r['phase']!='stale')
   if 'north' in group:north=prior['north']
   for k in group:stats[k]=prior['sources'][k]
   continue
  start=len(records);oldstates=states.copy();oldcompleted=completed.copy();last=latest
  try:
   # Inspect the entire dependency group first. A parser error in an
   # earlier member must not hide Retry-After on the paired request.
   failures=[raw[i] for k in group for i in inputs(k) if isinstance(raw[i],Exception)]
   if failures:raise max(failures,key=lambda exc:getattr(exc,'delay',0))
   for k in group:
    require(all(raw.get(i) for i in inputs(k)),'empty source')
    if k=='north':
     north=list(refs('north',raw).values());require(len(north)>=max(1,len(prior['north'])*.8),'north count');continue
    if k=='los':
     # Resolve renames against the same public IDs that save() will write.
     merge(previous['records'],records[start:],{},{},day,{'ho'})
     homes={r['pid']:r for r in records[start:] if r['origin']=='ho'}
     paired=associate(homes,refs('los',raw),prev)
     for pid,v in paired.items():
      r=homes[pid];r['openSpace']={t:v[t] for t in ['usage','url','asof']}
      name='附屬休憩用地' if v['usage']=='ANCILLARY' else '公眾休憩用地'
      r['tags']=[name];r['facilities']={name:['房委會規劃用途',v['usage']]}
     continue
    if k=='bd':
     events={}
     for n in range(53,57):
      txt=raw['bd'+str(n)].decode('utf8')
      rows=csv.reader(io.StringIO(txt.lstrip('\ufeff')))
      header=[c.lower().replace('_','') for c in next(rows)]
      columns=set(header)
      required=set('domesticgfaen nondomesticgfaen gmlid yearen monthen longitude latitude addressen buildingtypeen noofblocksen'.split())
      if n!=53:required.add('noofdomesticunitsen')
      if required-columns:raise KeyError(sorted(required-columns)[0])
      index=header.index('gmlid')
      count=total(raw,'cnt'+str(n))
      require(len({row[index] for row in rows if row})==count,'incomplete BD identities')
      events.update(parse(n,txt,count))
     latest=max(e['date'] for e in events.values())
     rows=projects(*join(events,{}),{},zones,latest)
    else:rows=sources(k,raw,{},zones)
    if k=='bd':require(latest>=last,'period rollback')
    before=len(records)
    for r in rows.values():
     if k=='water' and ('WIN' in r['title'] or '智管' in r['title']):continue
     if not r['g']:continue
     if r['phase'] in ('done','stale','withdrawn'):
      inactive=project(k,r);states[inactive['pid']]=r['phase']
      if r['phase']=='done':completed[inactive['pid']]=inactive
      continue
     facilities.apply(r)
     if k=='walk':
      r['tags']=['行人交通'];r['facilities']={'行人交通':['工程類型',r['title'].split(' · ')[0]]}
     records.append(project(k,r))
    print(k,len(records)-before)
   chunk=records[start:]
   # Restore public IDs before validating, fingerprinting or writing the snapshot.
   if 'ho' not in group:merge(previous['records'],chunk,completed,states,day,group)
   for r in chunk:scrub(encode({n:v for n,v in r.items() if n not in ('g','url','pid')}))
   prior_active=[r for r in prev if r['origin'] in group and r['phase']!='stale']
   import integrity5
   integrity5.guard(prior_active,chunk,completed)
   require(len(chunk)+sum(r['pid'] in completed for r in prior_active)>=.8*len(prior_active),'abnormal count')
  except Exception as exc:
   print('FALLBACK',group,type(exc).__name__)
   latest=last;states=oldstates;completed=oldcompleted
   records[start:]=[r for r in prev if r['origin'] in group and r['phase']!='stale']
   if 'north' in group:north=prior['north']
   checked=rec.stamp(rec.now())
   for k in group:health(k,False,checked);rec.note(k,exc)
  else:
   checked=rec.stamp(rec.now())
   for k in group:health(k,True,checked);rec.note(k)
 require(allow_verified or any(v['status']=='ok' for k,v in stats.items() if k not in ('north','los')),'no valid project source')
 require(len({x['pid'] for x in records})==len(records),'duplicate')
 day=rec.stamp(rec.now())
 for k,src in stats.items():
  if k not in selected:continue
  current=sorted([r for r in records if r['origin']==k],key=lambda r:r['pid'])
  if k=='north':current=north
  if k=='los':
   current=sorted([r for r in records if 'openSpace' in r],key=lambda r:r['pid'])
   dates={r['openSpace']['asof'] for r in current}
   if len(dates)==1:src['period']=dates.pop()
  old=prior['sources'].get(k,{})
  if src['status']=='ok':
   import integrity5
   value=integrity5.safe_token(integrity5.digest(current))
   src.update(fingerprint=value,fields=integrity5.safe_token(integrity5.fields(current)),count=len(current),content_since=old.get('content_since',day) if old.get('fingerprint')==value else day)
  else:
   for field in ('fingerprint','fields','count','content_since'):
    if field in old:src[field]=old[field]
 out=dict(records=records,meta=dict(checked=day,latest=latest,sales=[],north=north,sources=stats,decisions={},policies=approved))
 payload=encode(out)
 scrub(encode(dict(out['meta'],north=[])))
 for r in records:scrub(encode({k:v for k,v in r.items() if k not in ('g','url','pid')}))
 print('total',len(records),day)
 from journal import save
 save(site,out,previous,completed,states)
 bd_ok='bd' in selected and stats['bd']['status']=='ok'
 if only is None:
  import planning
  planning.refresh(raw,bd_ok)
 elif bd_ok:
  # Rebuild dependent links locally. Do not query unrelated TPB services.
  import planning
  try:planning.links(planning.public_db(json.loads(planning.DB.read_bytes())),raw)
  except Exception as exc:print('::warning::Retained planning address history',type(exc).__name__)
 if bd_ok:
  import construction,occupancy
  occupancy.apply(json.loads(construction.DB.read_bytes()),raw)
if __name__=='__main__':run()
