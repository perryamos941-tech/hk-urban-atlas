"""Public distribution checks on every transport segment and planning event."""
import hashlib,json,re
from pathlib import Path
import catalogue52 as cat
import planning as tpb
def read(n):return json.loads(Path('dist',n+'.json').read_bytes())
reg=read('sources52')['sources']
assert all(r['provider'] and r['url'].startswith('https://') and r['terms'] for r in reg.values())
for k,r in cat.read().items():assert reg[k]['resources']==r
for file,h in read('manifest')['hashes'].items():
 assert hashlib.sha256(Path('dist',file).read_bytes()).hexdigest()==h
for name in ('regions','permits','closures','projects','changes','replay','start','health5','zones','environment-meta','landmarks'):
 d=read(name)
 assert d['credit'] and d['source'] and d['terms'],name
for n in ('planning','rail-news','landlog','lands','cnp','eia'):assert read(n)['credit']
for n in ('names','plan-points','localities5','construction','rail-osm','context','streets'):assert 'ODbL' in read(n)['licence'],n
for f in Path('dist').glob('xp*.json'):
 seg=read(f.stem)
 assert seg['items'] and seg['source']==reg['permits']['url'] and seg['terms'] and '路政署' in seg['credit']
assert len(read('zones')['zones'])==18 and len(read('regions')['items'])==len(read('start')['p']['meta']['north'])
plan=read('planning')
raw=json.loads(tpb.DB.read_bytes())
ledger=cat.read()
repaired={q for q in tpb.LEGACY_16 if tpb.verified16(raw,ledger,q)}
actual=set()
for r in plan['items']:
 for day,s,status,q in r[4]:
  assert q in reg['apps']['resources']
  if s=='16' and q in tpb.LEGACY_16:
   assert q in repaired,'uncertified legacy observation'
   actual.add((q,r[0],day,status))
expected={(q,item[0],item[2],item[3]) for q in repaired for item in raw['apps'][q] if item[1]=='16'}
assert actual==expected
assert all((('legacy16:'+q) in plan['issues'])==(q not in repaired) for q in tpb.LEGACY_16)
for *_,q in plan['plans']:assert q in reg['plans']['resources']
for n in ('planning.js','atlas.js','search5.js'):
 assert not re.search('A/YL/263|Y/YL/19|恆香|恒香|3064088746|3063938224',Path('dist',n).read_text()),n
print('PASS distribution attribution, scope, hashes, front end without case overrides',len(reg),'source entries',len(plan['items']),'IDs',sum(len(r[4])for r in plan['items']),'events',read('health5')['visible'],'visible')
