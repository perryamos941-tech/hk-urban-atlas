from build import *
def verify():
 require({p.name for p in site.iterdir()}==set('index.html rail.js works.js decoder.js atlas.js location.js environment.js lookup.js sw.js plus.js plus.css vendor.js vector.js changes.json manifest.json landmarks.json osm.json zones.json projects.json'.split()),'unexpected files')
 for p in site.iterdir():
  require(not p.is_symlink() and p.is_file(),'asset')
  t=p.read_text()
  require(not re.search(r'PRIVATE_CANARY|TPB_PRIVATE|@[^\s@<>"\']+\.(?:com|hk)\b|HTTP 403|\.sqlite|BEGIN PRIVATE KEY|ghp_[a-z0-9]{24}|A/[A-Z]+-[A-Z]+/[0-9]+',t,re.I),'leak')
 lm=json.loads((site/'landmarks.json').read_text())
 require(lm['source']=='https://www.als.gov.hk/data/ALS-GeoJSON.zip' and len(lm['places'])>10000,'landmarks')
 for n,y,x,k,en,*rest in lm['places']:
  for b,yy,xx in (rest[0] if rest else []):require(113.7<xx<114.6 and 22.13<yy<22.61 and len(b)<25 and not re.search(r'[<>@]|\d{8}',b),'tower')
  require(k=='屋苑／地標' and 113.7<x<114.6 and 22.13<y<22.61 and not re.search(r'[<>@]|\d{8}',n+en),'place')
 require(any(n=='朗天峰' and 'HAVA' in en and '十八鄉路39號' in en and abs(y-22.4377)<.0005 and abs(x-114.0301)<.0005 for n,y,x,k,en,*rest in lm['places']),'HAVA missing')
 out=json.loads((site/'projects.json').read_text())
 m=out['meta'];rows=out['records']
 require(set(out)=={'meta','records'} and set(m)==set('policies checked latest sales north sources decisions'.split()),'metadata')
 require(not m['sales'] and not m['decisions'] and m['policies']==approved and set(m['sources']) in (set(approved)-{'north','los'},set(approved)),'registry or source drift')
 require(('north' in approved)==bool(m['north']),'north')
 for obj in m['north']:require(set(obj)=={'title','geo','hectares','url'} and obj['url']==approved['north']['url'],'boundary')
 require(len({x['pid'] for x in rows})==len(rows)>0,'ids')
 for r in rows:
  k=r['origin']
  require(k in approved and r['url']==approved[k]['url'] and r['publisher']==approved[k]['provider'],'provenance')
  require(set(r)<=allowed|set('origin pid accuracy publisher url openSpace'.split()),'field')
  require(re.fullmatch('p-[a-f0-9]{24}',r['pid']) and r['g'] and r['districts'] and set(r['districts'])<=zones.keys(),'invalid record')
  require(r['phase'] in 'approved consent started build plan forecast stale done withdrawn'.split(),'status')
  require(all(set(g)=={'coordinates','type'} and box(113.7,22.1,114.6,22.61).covers(shape(g)) for g in r['g']),'location')
  scrub(encode({f:v for f,v in r.items() if f not in ('g','url','pid')}))
  if 'openSpace' in r:require(k=='ho' and 'los' in approved and r['openSpace']['url']==approved['los']['url'],'space')
 require('ODbL 1.0' in (site/'osm.json').read_text(),'licence')
 for x in ['Map from Lands Department','landsdlogo.jpg','mapapi.hkmapservice.gov.hk','label/hk/tc','DATA.GOV.HK','CSDI','OpenStreetMap contributors','ODbL 1.0','Volodymyr Agafonkin']:
  require(x in (site/'index.html').read_text()+(site/'atlas.js').read_text(),'credits')
 from journal import sig
 manifest=json.loads((site/'manifest.json').read_text())
 j=json.loads((site/'changes.json').read_text())
 require(manifest['checked']==m['checked']==j['checked'],'revision')
 for f in ('projects.json','changes.json'):require(sig((site/f).read_bytes())==manifest['hashes'][f],'checksum')
 ids={x['pid'] for x in rows}
 for mo,batch in j['months'].items():
  for at,pid,kind,note in batch:
   require(at[:7]==mo and pid in ids and at<=m['checked'] and kind in 'new update rename progress date delay early start done facility withdrawn missing'.split(),'event')
   scrub(note)
 print('PASS',len(rows),len(m['north']),sum('facilities' in r for r in rows))
def tests():
 for v in ('PRIVATE_CANARY','a@example.org','A123456(0)','9123 4567','HTTP 403'):
  try:scrub(v)
  except ValueError:continue
  raise ValueError('negative test')
 for k in ('unknown','tp','rail','mall','sales'):
  try:project(k,{'pid':'test'})
  except ValueError:continue
  raise ValueError('disallowed origin')
 for k in approved:
  require('applicant' not in project(k,dict(pid='x',title='example',applicant='PRIVATE_CANARY')),'field leak')
  break
 if 'work' in approved:
  obj={'listing':dict(projectCode='TEST-123',projectTitle='驗收測試',easting=835000,northing=820000,projectType='社福',scheduledProjectCompletion='2030',scheduledProjectStart='2027',buildingType='學校',contact='PRIVATE_CANARY')}
  r=sources('work',{'newwork':encode([obj])},{},zones)['ac-TEST-123']
  require('PRIVATE_CANARY' not in encode(project('work',r)),'new field')
 try:sources('ce',{'cedata':'{"features":[]}', 'cecount':'{"count":10}'},{},zones)
 except ValueError:return
 raise ValueError('incomplete feed')
if __name__=='__main__':tests();verify()
