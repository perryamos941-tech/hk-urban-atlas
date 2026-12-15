"""Offline tests with a valid prior index, GeoJSON fixtures and simulated failures."""
import contextlib
import io
import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import zipfile
import landmarks as lm

def archive(path,bad=False):
 with zipfile.ZipFile(path,'w') as z:
  for i in range(18):
   c={'ChiEstate':{'EstateName':'測試屋苑'},'ChiStreet':{'StreetName':'測試街','BuildingNoFrom':str(i+1)},'BuildingName':'第1座','Chi3dAddress':[{'ChiUnit':'PRIVATE_CANARY','ChiFloor':'九樓'}]}
   en={'EngEstate':{'EstateName':'TEST HOUSE'},'EngStreet':{'StreetName':'TEST STREET'},'Eng3dAddress':[{'Room':'PRIVATE_CANARY'}]}
   p={'GeoAddress':'PRIVATE_CANARY','BuildingCsuInformation':{'CsuId':'PRIVATE_CANARY'},'ChiPremisesAddress':c,'EngPremisesAddress':en}
   f={'type':'Feature','geometry':{'type':'Point','coordinates':[114.16,22.3]},'properties':{'Address':{'PremisesAddress':p}}}
   d={'type':'Bad' if bad else 'FeatureCollection','features':[f]}
   z.writestr('als_addresses_('+str(i)+').geojson',json.dumps(d))

def run(index):
 today=dt.date(2026,12,16)
 with tempfile.TemporaryDirectory() as td:
  f=Path(td)/'test.zip';archive(f)
  fixture=lm.build(f)
  assert len(fixture)==18 and all(len(r)==6 for r in fixture)
  assert not any(t in json.dumps(fixture,ensure_ascii=False) for t in ['CANARY','九樓','CsuId','GeoAddress'])
  prev=json.loads(index.read_bytes())
  rows=prev['places'];lm.validate(rows,rows)
  original=dict(source=lm.source,credit=prev['credit'],places=rows)
  target=Path(td)/'landmarks.json'
  target.write_text(json.dumps(original))
  def refresh(day=today,**kw):
   with contextlib.redirect_stdout(io.StringIO()) as captured:
    status=lm.refresh(target,today=day,**kw)
   if status=='fallback':assert 'retaining previous verified snapshot' in captured.getvalue()
   return status
  def fail(path):raise OSError('fixture')
  before=target.read_bytes()
  for fetch in (fail,lambda path:archive(path,True),archive):
   assert refresh(fetch=fetch)=='fallback' and target.read_bytes()==before
  for row in (['測試屋苑',22.3,114.16,'屋苑／地標','Unit 302'],['測試屋苑',22.3,114.16,'屋苑／地標','測試大街9樓'],['測試屋苑',0,0,'屋苑／地標','TEST']):
   with patch.object(lm,'build',return_value=rows+[row]):
    assert refresh(fetch=archive)=='fallback' and target.read_bytes()==before
  with patch.object(lm,'build',return_value=rows+fixture):
   assert refresh(fetch=archive)=='refreshed'
  updated=json.loads(target.read_bytes())
  assert updated['places'][:len(rows)]==rows and len(updated['places'])==len(rows)+18
  assert updated['checked']==today.isoformat() and updated['source']==lm.source
  assert refresh(fetch=fail)=='current'
  assert refresh(day=today+dt.timedelta(days=7),fetch=fail)=='fallback'
  assert json.loads(target.read_bytes())==updated
  print('PASS ALS 2D index',len(rows),'existing rows, 18 added, zip schema, privacy, drift, rollback and cadence')

if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else lm.DEST)
