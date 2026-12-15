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
send(9,'北環線主線今日正式通車')
send(10,'古洞站今日正式投入服務')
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
