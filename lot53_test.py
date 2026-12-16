"""Offline lot-index regressions. Synthetic rows, plus optional replay of authorised local releases."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from collections import Counter
import json,sys
import lot53 as l

def test():
 samples={
  'single':('丈量約份第50約地段第125號A分段第1小分段餘段','Lot 125 S.A ss.1 RP in D.D. 50'),
  'main':('丈量約份第50約地段第125號','Lot 125 in D.D. 50'),
  'alpha':('丈量約份第50約地段第125A號','Lot 125A in D.D. 50'),
  'two':('丈量約份第50約地段第125號及第126號','Lots 125 and 126 in D.D. 50'),
  'urban':('新九龍內地段第１２３４號','NKIL 1234, 20 Demo Road'),
  'abbr':('新九龍內地段第1234號','New Kowloon Inland Lot No. 1234'),
  'wrong':('九龍內地段第1234號','NKIL 1234'),
  'partial':('丈量約份第50約地段第125號（部分）','Lot 125 (Part) in D.D. 50'),
  'adjacent':('丈量約份第50約地段第125號及毗連政府土地','Lot 125 in D.D. 50 and Adjoining Government Land'),
  'incomplete':('丈量約份第50約地段第125號及第127號','Lots 125 and 127 in D.D. 50'),
  'conflict':('丈量約份第50約地段第125號及第126號','Lot 125 in D.D. 50'),
  'missing_en':('丈量約份第50約地段第125號',''),
  'other':('測試道125號','125 Test Road'),
  'unsafe':('丈量約份第50約地段第88888888號','Lot 88888888 in D.D. 50'),
  'island':('大嶼山東涌丈量約份第1約地段第125號','Lot 125 in D.D. 1 TC, Lantau Island'),
  'survey':('測量約份第2約地段第125號','Lot 125 in S.D. 2'),
  'h1':('內地段第321號','Inland Lot No. 321'),
  'h2':('內地段第322號','IL 322'),
  'ambiguous':('內地段第323號','IL 323'),
  'unlinked':('內地段第324號','IL 324')}
 bare=l.match(samples)
 assert all('keys' not in r for r in bare.values()) and 'other' not in bare
 assert bare['single']['aliases']==['DD 50 LOT 125 S.A SS.1 RP',samples['single'][0]]
 assert bare['island']['aliases'][0]=='DD 1TC LOT 125'
 assert bare['survey']['aliases'][0]=='SD 2 LOT 125'
 assert bare['unsafe']['aliases']==[]
 # Representative CSDI rows with synthetic internal IDs, no geometry or addresses.
 rows=[(10,125,None,'A,1,RP'),(10,125,None,None),(10,125,'A',None),(10,126,None,None),
       (20,1234,None,None),(30,321,None,None),(30,322,None,None),(30,323,None,None),
       (30,323,None,None),(30,324,None,None)]
 data={
  'CT_LotCode':[dict(Code=k,Description=v)for k,v in [(10,'DEMARCATION DISTRICT 50 LOT'),(20,'NEW KOWLOON INLAND LOT'),(30,'INLAND LOT')]],
  'LandInformation':[dict(LotCode=c,LotNumber=n,LotNumberAlpha=a,SectionCode=s,LotCSUID='UID'+str(i))for i,(c,n,a,s)in enumerate(rows)],
  'PRNLotCSUID':[dict(PRN='REF'+str(i),LotCSUID='UID'+str(i))for i in range(9)],
  'Subdivision':[dict(ParentLotPRN='REF5',SubdividedLotPRN='OTHER',SubdivisionDate='01/01/2020')],
  'Amalgamation':[dict(ParentLotPRN='OTHER',ChildLotPRN='REF6',AmalgamatingDate='01/01/2021')]}
 with TemporaryDirectory() as tmp,patch.object(l,'TABLES',{k:(len(data[k]),f)for k,(_,f)in l.TABLES.items()}):
  for k,values in data.items():
   v=dict(type='FeatureCollection',name=k,features=[dict(type='Feature',geometry=None,properties=r)for r in values])
   (Path(tmp)/k).write_text(json.dumps(v))
  out=l.match(samples,tmp)
  check={'single':'single main alpha urban abbr','multi':'two','ambiguous':'wrong conflict ambiguous',
         'partial':'partial adjacent','history':'h1 h2','unknown':'incomplete missing_en unlinked survey island'}
  for status,keys in check.items():
   for k in keys.split():
    assert out[k]['status']==status,(k,out[k]['status'],status)
    assert ('keys' in out[k])==(status in ('single','multi'))
  assert out['urban']['keys']==out['abbr']['keys']==['NKIL 1234']
  assert out['two']['keys']==['DD 50 LOT 125','DD 50 LOT 126']
  assert len({out[k]['keys'][0]for k in ['single','main','alpha']})==3
  assert not any(t in json.dumps(out) for t in ('UID','REF','88888888','geometry'))
  f=Path(tmp)/'LandInformation'
  original=f.read_text()
  for bad in (original[:-8],original.replace('"geometry": null','"geometry": {}'),original.replace('LandInformation','LotRegister')):
   f.write_text(bad)
   try:l.match(samples,tmp)
   except ValueError:pass
   else:raise AssertionError('invalid source accepted')
 print('PASS DD, SD, urban, islands, subdivisions, amalgamations, bilingual conflicts, partial, ambiguity and loss')

def replay(registry,xml):
 import tpb53 as t,evidence53 as e
 visible=t.snapshot()
 inputs=t.pairs(visible,lambda q:(xml/('q'+q)).read_bytes())
 out=l.match({k:a[:2]for k,a in inputs.items()},registry)
 e.quality('lot',out,visible)
 verified=[v for v in out.values()if 'keys'in v]
 urban=sum(all(not k.startswith(('DD ','SD '))for k in r['keys'])for r in verified)
 assert urban and any(r['status']=='multi' for r in verified)
 print('PASS bilingual lots',len(out),'references',dict(Counter(r['status'] for r in out.values())),urban,'urban')
if __name__=='__main__':
 test()
 if len(sys.argv)>1:replay(Path(sys.argv[1]),Path(sys.argv[2]))
