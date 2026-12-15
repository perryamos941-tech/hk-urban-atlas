"""RC regression checks. Do not infer site precision from administrative districts or landmarks."""
from pathlib import Path
import sys,json
from integrity5 import guard,review,safe_token
from tracking import join
from build import scrub
def read(n):return json.loads(Path('dist',n+'.json').read_bytes())
def rejected(fn,*args):
 try:fn(*args)
 except ValueError:return
 raise AssertionError('Expected fail-closed guard')
def test():
 h=read('health5'); p=read('planning'); base=read('start')['p']
 assert h['count']==len(base['records']) and h['total']==len(p['items'])
 assert len(set(row['id']for row in h['sources']))==len(h['sources'])
 assert 'ODbL' in read('localities5')['licence']
 # Check output without including live addresses in CI logs.
 for i in base['records']:
  guard([], [i],set())
 assert sum(review(i,base['meta']['latest'])>=24 for i in base['records'])==h['age'].get('24',0)+h['age'].get('36',0)
 old=[dict(pid=str(i),g=[dict(type='Point',coordinates=[114.1,22.3])])for i in range(25)]
 guard(old,old,[])
 for x in (114.15,124.0):
  rejected(guard,old,[dict(pid='1',g=[dict(type='Point',coordinates=[x,22.3])])],[])
 rejected(guard,old,old,{'1','2','3','4'})
 rejected(guard,old,old+[old[0]],[])
 scrub(safe_token('2356789012abcdef'))
 rejected(scrub,'PRIVATE_CANARY')
 e=dict(addr='TEST',use='TEST',gfa=1000,op='',x=114.2,y=22.4)
 # Non-transitive match through a month without unit counts.
 def series(n):
  return {str(i):dict(e,units=u,date='2025-0'+str(i+1),n=53+i)for i,u in enumerate([100,0,n])}
 assert len(join(series(100),{})[0])==1
 groups,amb=join(series(99),{})
 assert len(groups)==len(amb)==2
 assert all(len(set(e['units'] for _,e in g if e['units']))<=1 for g in groups.values())
 print('PASS RC source protection, stale dates, cross-event conflicts and ownership checks')
 print('Landmark references only',h['refs'],'of',h['total'])
def release():
 # No applicant site coordinates are being released. The v5.0 acceptance target
 # requires independent spatial and lifecycle evidence, never the locality index.
 items=read('planning')['items']
 eligible=[r for r in items if set(r[2])&{'住宅','安老','學校','醫療','商場'} and r[4][-1][2] not in ('no','withdraw','expired')]
 print('Development-use applications excluding refusals/withdrawals/expiry:',len(eligible))
 data=read('health5')
 if not data.get('independentAudit'):raise SystemExit('HOLD V0.5 RC: no verified site layer or independent release audit. See README.')
 a=data['independentAudit']
 if not (a['districts']==18 and a['samples']>=2000 and a['coverage']>=.85 and a['precision']>=.98 and a['mergePrecision']>=.99 and a['completedLeakage']<=.01 and a['licensed'] is True):
  raise SystemExit('HOLD V0.5 RC: public acceptance threshold not met')
def reference_only():
 # Public RC deliberately excludes application coordinates, parcels and site boundaries.
 plan=read('planning'); pts=read('plan-points'); names=read('localities5')
 assert set(plan)=={'credit','items','plans','through','checked','issues'}
 assert set(pts)=={'nodes','points','date','licence'} and set(names)=={'points','date','licence'}
 assert pts['nodes']=={}
 assert read('health5')['refs']==sum(bool(r[5]) for r in plan['items'])
 for layer in [pts,names]:
  assert 'ODbL' in layer['licence']
  for p in list(layer['points'].values())+list(layer.get('nodes',{}).values()):
   assert len(p)==2 and 22.12<p[0]<22.60 and 113.75<p[1]<114.55
 for ident,address,uses,district,events,ref,history in plan['items']:
  assert all(isinstance(s,str) for s in (ident,address,district,ref,*uses))
  assert not ref or ref in pts['points']
  assert all(len(e)==4 and all(isinstance(v,str) for v in e) for e in events)
  assert all(len(e)==2 and isinstance(e[0],str) and e[1] in range(53,57) for e in history)
 assert set(pts['points'])=={r[5] for r in plan['items'] if r[5]}
 print('PASS public reference-only mode. Site positioning remains disabled.')
if __name__=='__main__':
 test()
 if '--reference-only' in sys.argv:reference_only()
 if '--public' in sys.argv:release()
