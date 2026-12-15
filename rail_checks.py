from rail_sync import *
from rail_geo import validate_geo, build
from copy import deepcopy
s=dict(baseline='2026-12-15',rows=baseline())
n=s['rows']['nol']
def send(i,title,body=''):
 ingest(s,[('2026-12-16T00:00:00+08:00',f'https://www.info.gov.hk/gia/general/202612/16/P20261216000{i}.htm',normalize(title),normalize(body))])
send(1,'元朗南鐵路展開研究')
send(1,'元朗南鐵路展開研究')
assert len(s['rows'])==len(baseline())+1
send(2,'北環綫主綫延期至二〇三六年通車')
assert n['year']==2036 and len(n['history'])==1
for i,title in enumerate(['預計北環線主線明年通車','北環線主線部分今日正式通車','北環線主線凹頭站今日投入服務','北環線主線和北環線支線今日通車','北環線主線將於今日通車'],3):send(i,title)
send(8,'北環線主線今日通車','部分路段')
assert n['phase']=='build'
send(9,'北環線主線今日正式通車','北環線主線今日正式通車')
send(10,'古洞站今日正式投入服務','古洞站現已投入服務')
assert n['phase']==s['rows']['kt']['phase']=='open'
send(11,'北環線主線正式動工')
assert n['phase']=='open'
validate(s)
geo=load('geometry');validate_geo(geo)
a=geo['layers']
assert a['hsk']['points'][0]['ref']!=a['hswrl']['points'][0]['ref']
for fun in (lambda:parse(b'<rss/>'),lambda:parse(b'<!DOCTYPE bad>'),lambda:build([],s,geo,geo['stamp']),lambda:build([],s,geo,'2000')):
 try:fun()
 except ValueError:continue
 raise RuntimeError('bad feed accepted')
raw=[('node',i,{'proposed':'station','name':'測試站'},[[114.2,22.3]])for i in range(30)]
raw+=[('way',i,{'railway':'proposed','name':'測試線'},[[114.2,22.3],[114.21,22.32]])for i in range(30)]
raw.append(('way',1435932413,{'railway':'proposed','name':'北環線主線'},[[114.2,22.3],[114.21,22.32]]))
g=build(raw,s,deepcopy(geo),geo['stamp'])
assert g['review'] and g['layers']['nol']==a['nol']
print('PASS discovery / duplicates / delay / partial openings / station / regression / lost and shifted geometry')

# Separate safety negatives from unambiguous, corroborated announcements.
def regression():
 good=bad=0
 for row in baseline().values():
  name=normalize(row['name'])
  for tail in ['今日正式通車','正式通車','今天開通','現已投入服務','已正式開通','昨日正式投入服務']:
   assert event(name+tail,name+'今日正式通車。',row)[1]=='open',(name,tail)
   good+=1
  for tail in ['接駁巴士今日投入服務','今日正式通車典禮取消','明年通車','首段今日通車','首期已經通車','路面今日開通','部分通車','車站上蓋正式動工','月台今日投入服務','今日試車','尚未通車','配套工程今日動工','明日正式通車','正式通車前夕','測試今日投入服務','今日正式通車（更正）']:
   assert event(name+tail,name+tail,row)[1] is None,(name,tail)
   bad+=1
  for body in ['','擬於明年通車',name+'尚未通車',name+'接駁巴士投入服務',name+'今日部分路段通車',name+'今日正式通車典禮取消']:
   assert not event(name+'今日正式通車',body,row)[1]
   bad+=1
 s=dict(baseline='2026-12-15',rows=baseline())
 ingest(s,[('2026-12-17','url2',normalize('北環線主線提前至2032年通車'),'')])
 ingest(s,[('2026-12-16','url1',normalize('北環線主線延期至2035年通車'),'')])
 assert s['rows']['nol']['year']==2032
 print('PASS synthetic open confirmations',good,'safety negatives',bad)
regression()
def replay():
 import rail_recovery
 from tempfile import TemporaryDirectory
 live=[('2026-12-18T00:01:00+08:00','d','無','')]
 state={'baseline':'2026-12-15','through':'2026-12-15T09:00:00+08:00'}
 def fake(method,**p):
  if method.startswith('list'):return b'{"timestamps":["20261215-1030","20261216-1030","20261217-1030"]}'
  day=p['time'][6:8]
  if day=='16' and fail:raise TimeoutError()
  return [('2026-12-'+day+'T10:30:00+08:00',day,'無','')]
 fail=True
 assert len(rail_recovery.recover(state,live,'2026-12-18',lambda x:x,fake))==3 and state['missing']==['20261216']
 fail=False
 assert len(rail_recovery.recover(state,live,'2026-12-18',lambda x:x,fake))==2 and not state['missing']
 print('PASS bounded replay and missing date retry')
replay()
