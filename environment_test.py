from environment import *
from tempfile import TemporaryDirectory
from copy import deepcopy
from facilities import identify
from collections import Counter
from math import radians,sin,cos,sqrt,asin
from pathlib import Path
def run():
 d=json.load(open('dist/cnp.json'));e=json.load(open('dist/eia.json'))
 day=d['checked']
 # A verified snapshot can outlive the current upstream response.
 # Never count a fallback as a live refresh. Check every retained field.
 for source,layer in [('cnp',d),('eia',e)]:
  raw=json.load(open('environment/'+source+'.json'))
  assert layer['status']==raw['status'] and layer['status'] in ('ok','fallback')
  assert layer['ok']==raw['ok']<=raw['checked']==layer['checked']
  expected={r['id']:r for r in raw['rows'] if not r.get('missing') and r.get('end',raw['checked'])>=raw['checked']}
  assert expected and len(expected)==len(layer['rows']) and set(expected)=={r['id'] for r in layer['rows']}
  assert all(all(row[key]==v for key,v in expected[row['id']].items()) for row in layer['rows'])
 rows=d['rows'];events=e['rows']
 assert all(r['issue']<=r['start']<=r['end'] and r['issue']<=day<=r['end'] for r in rows)
 assert not any(r['new'] for r in events)
 assert len(rows)==len(set(r['id'] for r in rows))
 assert all(not r.get('pid') for r in events if r['status']=='批准已撤銷')
 assert not any(z in str(d) for z in ['PERMITTEE','execution=','PERMITTEE_NAME','SITE_ADDRESS_ENG'])
 def nearby(r,km):
  y=radians(r['y']);a=radians(22.437707)
  return 12742*asin(sqrt(sin((y-a)/2)**2+cos(y)*cos(a)*sin(radians(r['x']-114.030117)/2)**2))<=km
 print('official validated',len(rows),len(events),'HAVA reference',[(sum(nearby(r,k) and r['start']<=day for r in rows),sum(nearby(r,k) for r in events)) for k in [1,3,5]])
 pp=json.load(open('dist/projects.json'))['records'];p={r['pid']:r for r in pp}
 total=right=0
 for r in rows+events:
  if not r.get('pid'):continue
  project=p[r['pid']];total+=1
  if 'issue' in r:
   right+=any(r['contract'] in t for t in [project['title'],project.get('label','')]) and not r.get('wide')
  else:
   right+=bool({key(r['title']),key(r['en'])}&{key(t) for t in [project['title']]+project.get('aliases',[]) if t})
 print('Evidence checks',right,total)
 assert total and total==right
 for phrase,want in [('安老院','安老院舍'),('青少年服務中心','青少年服務'),('shopping mall','商場'),('senior citizen residence','長者居所'),('elderly service centre','長者中心'),('clinical block','社區醫療大樓'),('retail (phase 2)','零售店舖')]:
  assert want in identify(phrase)
 for s in ['near hospital','demolition of school','鄰近商場','不包括安老院','shopping mall road']:
  assert not identify(s),s
 c=dict(geometry=dict(type='Point',coordinates=[114.1,22.3]),properties=dict(PERMIT_TYPE_CHIN='一般建築工程',PERMIT_NO='GW-T001-26',ISSUE_ON='2026-01-01',VALIDITY='2026-01-01 - 2026-01-04',SITE_ADDRESS_ENG='Test 12345678',SITE_ADDRESS_CHIN='',PERMITTEE_NAME_ENG='blocked'))
 other=deepcopy(c);other['properties']['PERMIT_NO']='GW-T002-26';other['properties']['VALIDITY']='2026-01-02 - 2026-01-10'
 first=update('cnp',[c],{},'2026-01-01')
 assert not first['rows'][0]['new'] and '12345678' not in str(first) and 'blocked' not in str(first)
 second=update('cnp',[other,c],first,'2026-01-02')
 assert sum(r['new'] for r in second['rows'])==1
 assert second==update('cnp',[other,c],second,'2026-01-02')
 gone=update('cnp',[other],second,'2026-01-05')
 assert not gone['rows'][0]['missing']
 with TemporaryDirectory() as tmp:
  store=Path(tmp)
  for k in IDS:shutil.copyfile(ROOT/(k+'.json'),store/(k+'.json'))
  def fail(k):raise TimeoutError()
  sync(store,fail,today=day,force=True)
  for k in IDS:
   data=json.load(open(store/(k+'.json')))
   assert data['status']=='fallback' and data['rows']==json.load(open(ROOT/(k+'.json')))['rows']
 for x in [[c,c],[],[dict(c,geometry=dict(type='Point',coordinates=[22.2,114.2]))]]:
  try:update('cnp',x,first,'2026-01-02')
  except ValueError:pass
  else:raise AssertionError('unsafe generation')
 print('PASS integrity, expiry, duplicate, outage, classification')
if __name__=='__main__':
 import shutil
 run()
