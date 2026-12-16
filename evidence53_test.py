"""Reconciliation, isolation of failed sources and release schema checks."""
import json,datetime as dt,contextlib,io,sys
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
import evidence53 as e
import tpb53 as t

def fail(*a):raise TimeoutError()
def rejects(fn):
 try:fn()
 except (KeyError,ValueError,TypeError,TimeoutError):return
 raise AssertionError('reference guard missing')
def tests():
 today=dt.date(2026,12,16)
 visible={'A/TEST/1':('20262','16','2026-05-02','cond','測試街8號','元朗區')}
 xml='<Planning_Applications><S16><Application><ApplicationNo>A/TEST/1</ApplicationNo><Decision_Date>02/05/2026</Decision_Date><Decision_ENG>Approved with conditions</Decision_ENG><Address_Land_Lot_CHT>測試街8號</Address_Land_Lot_CHT><Address_Land_Lot_ENG>8 TEST STREET</Address_Land_Lot_ENG></Application></S16></Planning_Applications>'
 x=t.pairs(visible,lambda q:xml)
 assert x['A/TEST/1'][1]=='8 TEST STREET'
 for v in ('測試街9號','02/05/2024','A/TEST/2','Deferred'):
  src=xml.replace({'測試街9號':'測試街8號','02/05/2024':'02/05/2026','A/TEST/2':'A/TEST/1','Deferred':'Approved with conditions'}[v],v)
  rejects(lambda:t.pairs(visible,lambda q:src))
 rejects(lambda:t.pairs({'A/TEST/1':('20001',*visible['A/TEST/1'][1:])},lambda q:xml))
 row=dict(aliases=['測試街8號','8 TEST STREET'],status='exact',keys=['測試街8號'])
 rows={'A/TEST/1':row}
 e.check_rows('door',rows,visible)
 for change in [dict(x=114.2),dict(geometry=[]),dict(keys=['新地段']),dict(aliases=['測試街8號','4樓3室']),dict(aliases=['測試街8號','PRIVATE_CANARY']),dict(status='range')]:
  rejects(lambda:e.check_rows('door',{'A/TEST/1':dict(row,**change)},visible))
 rejects(lambda:e.check_rows('door',{'A/OTHER/123':row},visible))
 with patch.object(e,'quality',return_value=1):
  old=e.update({},visible,today,['door'],x,lambda k,a:(rows,'abc'))
  assert not e.due('door',old['door'],old['door']['scope'],today,'abc')
  assert e.due('door',old['door'],old['door']['scope'],today,'other')
  assert e.due('door',old['door'],old['door']['scope'],today+dt.timedelta(days=30),'abc')
  with contextlib.redirect_stdout(io.StringIO()):new=e.update(old,visible,today,['door'],x,fail)
  assert new['door']['failed'] and not old['door'].get('failed')
  assert e.public(new,visible)['rows']['A/TEST/1']['door']==row
  changed={'A/TEST/1':(*visible['A/TEST/1'][:4],'測試街9號','元朗區')}
  assert e.public(new,changed)['rows']=={} and e.public(new,{})['rows']=={}
  assert e.due('door',new['door'],old['door']['scope'],today,'abc')
 print('PASS bilingual event identity, new address, withdrawn rows, retry and no private fields')
def release(root):
 d=e.read(root/'evidence53.json')
 plan=e.read(root/'planning.json')
 h=e.read(root/'health5.json')
 assert set(d)=={'credit','source','terms','meta','rows'} and d['credit']==e.CREDIT and d['source']==e.LINKS and d['terms']==[e.als.terms,e.registry53.TERMS]
 assert d['meta']==h['evidence']
 visible={v[0]:(*v[4][-1],v[1],v[3])for v in plan['items']}
 assert set(d['rows'])<=visible.keys() and all(set(v)<=e.KINDS.keys() for v in d['rows'].values())
 for kind in e.KINDS:
  v=d['meta'][kind];assert set(v)=={'state','counts','total','checked','digest','attempt'}
  rows={k:r[kind]for k,r in d['rows'].items()if kind in r}
  e.check_rows(kind,rows,visible)
  assert e.Counter(r['status'] for r in rows.values())==v['counts']
  assert v['total']==len(rows) and v['state']in ('ok','fallback')
  if v['state']=='ok':e.quality(kind,rows,visible)
  if '--fresh' in sys.argv:assert v['checked'] and v['state']=='ok',kind
  print('PASS release references',kind,v)
 assert not any(q in (root/'planning.js').read_text()for q in ('A/YL/263','Y/YL/19','恆香','恒香'))
 assert (root/'evidence53.json').stat().st_size<4_000_000
if __name__=='__main__':
 tests()
 if '--unit' not in sys.argv:release(Path('dist'))
