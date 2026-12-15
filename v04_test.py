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
