import copy
from ledger import *
def reject(fn):
 try:fn()
 except (ValueError,KeyError):return
 raise AssertionError('unsafe input passed')
k='res_pending'
r={'source':k,'lot':'lot','name':'一期','address':'街道','eta':'2028-01-01','published':'2026-01-01','g':{'type':'Point','coordinates':[114,22.4]}}
a='2026-01-01';b='2026-01-02'
for i in range(125):
 x=dict(r,lot=str(i));y=dict(x,name='二期')
 def change(old,*items):return update(old,[k],[list(items)],b)
 db=update({},[k],[[x]],a)
 assert not db['events']
 assert not change(db,x)['events']
 more=change(db,x,y);assert more['events'][-1]['kind']=='new'
 assert len(change(more,y,x)['events'])==1
 assert change(db,dict(x,eta='2030'))['events'][0]['kind']=='delay'
 assert change(db,dict(x,eta='2027'))['events'][0]['kind']=='early'
 reject(lambda:change(db,x,x))
 reject(lambda:change(db,dict(x,published='2025-01-01')))
assert change(change({},x,y,dict(y,name='C'),dict(y,name='D')),y,dict(y,name='C'),dict(y,name='D'))['events'][-1]['kind']=='missing'
reject(lambda:batch(k,[1],[]))
reject(lambda:schema(k,{'fields':[]}))
reject(lambda:change(db))
print('PASS 1000 lifecycle assertions + partial, missing, zero, schema')
pair=[dict(r,id='1',source='res_grant',grant=a,units=10),dict(r,id='2',source='consent_cancel',grant=a,cancel=b,units=10),dict(r,id='3',source='res_grant',grant=a,units=11)]
relations(pair)
assert pair[0]['revoked']==b and 'revoked' not in pair[2]
print('PASS exact cancellation and different unit count')
from unittest.mock import patch
# Exercise the actual shared reader, including errors inside a 200 body.
url='https://portal.csdi.gov.hk/test'
for fault in ((28,0,b'',0),(0,504,b'',0),(0,200,b'{"error":{"code":500}}',0),(0,200,b'bad',0)):
 rec.start()
 with patch.object(rec,'request',side_effect=[fault,(0,200,b'{"ok":true}',0)]) as mock,patch.object(rec.time,'sleep'):
  assert request(url,'land_sale','ids')=={'ok':True} and mock.call_count==2
for fault in ((0,403,b'',0),(0,429,b'',60),(0,200,b'{"error":{"code":429}}',0),(0,200,b'{"error":{"code":403}}',0)):
 rec.start()
 with patch.object(rec,'request',return_value=fault)as mock,patch.object(rec.time,'sleep'):
  reject(lambda:request(url,'land_sale','ids'))
  assert mock.call_count==1
print('PASS bounded retry on transient errors and no immediate retry on 403 or 429')

# Original Gazette text remains part of the stable identifier. Date keys
# are derived when building public data, even on fallback snapshots.
assert latest_notice('23 July 2021and 30 July 2021')=='2021-07-30'
assert latest_notice('2 and 9 January 2026')=='2026-01-09'
assert latest_notice('29 February 2024 and 22 February 2024')=='2024-02-29'
assert latest_notice('2025年3月8日、2026-04-01')=='2026-04-01'
assert latest_notice('31 February 2025')==latest_notice('not known')==''
notice=dict(source='land_notice',notice='G.N. A',part='1',published='9 November 2018',g={})
fresh=dict(notice,notice='G.N. B',published='5 June 2026 and 12 June 2026')
rows=[notice,fresh]
old=update({},['land_notice'],[rows],'2026-12-15')
old['periods']['land_notice']=notice['published']
new=update(old,['land_notice'],[rows],'2026-12-16')
assert new['periods']['land_notice']=='2026-06-12' and old['rows']==new['rows'] and not new['events']
assert source_period('land_sale',[{'sold':''},{'sold':'2026-09-01'}])=='2026-09-01'
reject(lambda:update({},['land_notice'],[[dict(notice,published='?')]],'2026-12-16'))
print('PASS Gazette date variants, preserved observations, sale dates')

from rail_health import check_roads,HK
friday=dt.datetime(2026,12,11,12,tzinfo=HK)
def road_test(day,lag=0,checked='2026-12-11'):
 clock=friday+dt.timedelta(days=day)
 stamp=clock-dt.timedelta(hours=lag)
 check_roads({'checked':checked},{'checked':stamp.isoformat()},clock)
for day in range(8):road_test(day)
reject(lambda:road_test(8))
road_test(8,checked='2026-12-19')
reject(lambda:road_test(0,checked='2026-12-12'))
reject(lambda:road_test(0,lag=-1))
reject(lambda:road_test(0,lag=24))
with patch('builtins.print') as message:
 road_test(0,lag=12)
 assert message.call_count==1 and 'Closures' in message.call_args.args[0]
print('PASS Friday refresh grace, old and future snapshots, separate closure age limits')
