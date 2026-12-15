import environment as en,datetime as dt, json,copy,shutil,tempfile,subprocess
from journal import merge
from pathlib import Path
today=dt.date.fromisoformat('2026-12-15')
def day(i):return (today+dt.timedelta(days=i)).isoformat()
def stamp(i):return day(i)+'T12:00:00+08:00'
a=dict(pid='p1',origin='ho',category='ho',phase='plan',title='A',label='x',g=[],period='2027-28')
b=dict(a,pid='p2',title='B')
p,events=merge([a],[a,b],{},{},stamp(7),['ho'])
assert [v[2] for v in events]==['new']
p,es=merge(p,[a,dict(b,period='2028-29')],{},{},stamp(30),['ho'])
assert es[0][2]=='delay' and all(x in es[0][3] for x in ['2027-28','2028-29'])
p,es=merge(p,[a],{},{'p2':'done'},stamp(90),['ho'])
assert es[0][2]=='done' and p[-1]['phase']=='done'
assert merge([a],[],{},{},stamp(1),['ho'])[0][0]['phase']=='stale'
print('PASS +7 new +30 delay +90 done missing stale')
def c(n):
 return dict(properties=dict(PERMIT_TYPE_CHIN='一般建築工程',PERMIT_NO='GW-TEST-'+str(n),ISSUE_ON=day(0),VALIDITY=day(0)+' - '+day(n),SITE_ADDRESS_ENG='HY/2022/12',SITE_ADDRESS_CHIN=''),geometry=dict(type='Point',coordinates=[114.1,22.3]))
def e(n):
 return dict(properties=dict(Applicatio='EIA-'+str(n)+'/2026',Chinese_Ti='測試配對項目範圍',Title_of_t='Test exact title',Register_N='reg',EIA_Applic='Approved with conditions'),geometry=dict(type='MultiPoint',coordinates=[[114.1,22.3]]))
with tempfile.TemporaryDirectory() as t:
 root=Path(t)
 en.sync(root,lambda k:[c(1)] if k=='cnp' else [e(1)],day(0),True)
 en.sync(root,lambda k:[c(1),c(5)] if k=='cnp' else [e(1),e(2)],day(1),True)
 def get(k):return json.loads((root/(k+'.json')).read_bytes())
 assert get('cnp')['rows'][-1]['new'] and len(get('eia')['rows'])==2
 en.sync(root,lambda k:[c(5)] if k=='cnp' else [e(1),e(2)],day(2),True)
 assets={}
 en.assets([dict(title='Test exact title',label='HY/2022/12',pid='p')],lambda k,v:assets.update({k:v}),root)
 assert len(assets['cnp']['rows'])==1 and len(assets['cnp-2026-12']['rows'])==1
 assert len(assets['eia']['rows'])==2
 print('PASS +1 permit, EIA, expiry archive')
 for fault in [403,404,500,0,'blank','schema','drop','duplicate','coords','date']:
  def mock(k):
   if fault in (403,404,500):raise subprocess.CalledProcessError(22,'curl',stderr=str(fault))
   if fault==0:raise TimeoutError
   if fault=='schema':return [{'newKey':1}]
   if fault=='duplicate':return [c(4),c(4)] if k=='cnp' else [e(1),e(1)]
   if fault=='coords':return [dict(c(3),geometry=dict(type='Point',coordinates=[1,2]))] if k=='cnp' else []
   if fault=='date':return [dict(c(3),properties=dict(c(3)['properties'],ISSUE_ON='bad'))] if k=='cnp' else []
   return []
  prev={k:get(k)['rows'] for k in en.IDS}
  en.sync(root,mock,day(3),True)
  assert all(get(k)['status']=='fallback' and get(k)['rows']==prev[k] for k in en.IDS)
 old=en.update('cnp',[c(n) for n in range(5,25)],{},day(0))
 try:en.update('cnp',[c(5),c(6)],old,day(1))
 except ValueError:pass
 else:raise AssertionError
 print('PASS 403/404/500 timeout schema zero 90% drop duplicate invalid geometry and dates')
