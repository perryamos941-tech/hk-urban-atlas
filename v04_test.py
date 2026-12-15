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
for err in (subprocess.CalledProcessError(22,'curl'),subprocess.CalledProcessError(28,'curl'),b'{"error":{"code":429}}',b'{"error":{"code":403}}',b'{"error":{"code":500}}',b'bad'):
 with patch('subprocess.check_output',side_effect=[err,err,b'{"ok":true}'])as mock,patch('time.sleep'):
  assert request('https://example.org')=={'ok':True} and mock.call_count==3
