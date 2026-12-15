"""Acceptance gates for quarterly updates. No network, no private source fixtures."""
import planning as p
import io,contextlib
def simulate(*a):
 with contextlib.redirect_stdout(io.StringIO()):return p.sync(*a)
from datetime import date
def read(name):return p.json.loads(p.Path(name).read_bytes())
db=read('planning.json')
g=p.validate(db)
out=read('dist/planning.json')
by={r[0]:r for r in out['items']}
assert len(by)==len(g)==len(out['items'])
assert sum(len(r[4])for r in by.values())==sum(map(len,db['apps'].values()))
assert all(r[4]==[e[:4]for e in g[k]] for k,r in by.items())
assert by['A/YL/263'][3]==by['Y/YL/19'][3]=='元朗區'
assert '大旗嶺' in by['A/YL/263'][1] and '十八鄉路' in by['Y/YL/19'][1]
pts=read('dist/plan-points.json')
for k,y,x in [('3064088746',22.4382301,114.0294963),('3063938224',22.437477,114.0280039)]:
 assert max(abs(a-b)for a,b in zip(pts['nodes'][k],(y,x)))<.0005
assert 'ODbL' in pts['licence'] and not any(k.endswith('號')for k in pts['points'])
assert not p.reference('地段附近大旗嶺中心',{'大旗嶺中心':[0,0]})
assert p.decision('Expired')=='expired' and p.decision('Not agreed')=='no'
assert p.street('2 South Road')!=p.street('12 South Road')
assert p.tags('由住宅改劃為學校','12A')==['學校']
# Construct a completed quarter after the latest snapshot, including a follow-up.
q=p.nextq(max(max(db[k])for k in ['apps','plans']))
target=p.nextq(q)
now=date(int(target[:4]),int(target[-1])*3-2,1)
day='01/%02d/%s'%(int(q[-1])*3-2,q[:4])
def row(k):
 return f'<Application><ApplicationNo>{k}</ApplicationNo><Decision_Date>{day}</Decision_Date><Address_Land_Lot_CHT>測試街</Address_Land_Lot_CHT><Applied_Use_Description_CHT>安老院</Applied_Use_Description_CHT><Decision_ENG>Deferred</Decision_ENG></Application>'
xml='<Planning_Applications><S16>'+''.join(row('A/TEST/'+str(i)) for i in range(90))+row('A/YL/263')+'</S16><S12A/><S17/></Planning_Applications>'
plan=f'<Statutory_Plans><Approved_Statutory_Plans_Gazetted><Statutory_Plan><Plan_Name>測試</Plan_Name><Plan_No>S/TEST/8</Plan_No><Exhibition_Date>{day}</Exhibition_Date></Statutory_Plan></Approved_Statutory_Plans_Gazetted></Statutory_Plans>'
def fetch(k,n):
 if n!=q:raise TimeoutError()
 return xml if k=='apps' else plan
before=p.dump(db)
new=simulate(db,now,fetch)
after=p.group(new)
assert len(after)==len(g)+90 and len(after['A/YL/263'])==len(g['A/YL/263'])+1
assert new['plans'][q][0][0]=='S/TEST/8'
again=simulate(new,now,fetch)
assert again['apps']==new['apps'] and again['plans']==new['plans']
for bad in [xml[:200],xml.replace('Deferred','Unexpected'),xml.replace(row('A/TEST/1'),''),xml.replace('測試街','PRIVATE_CANARY'),xml.replace(day,'01/01/2000')]:
 safe=simulate(new,now,lambda k,n:bad)
 assert safe['apps']==new['apps'] and safe['plans']==new['plans'] and {'apps'+q,'plans'+q}<=set(safe['issues'])
assert p.dump(db)==before
print('PASS planning',len(by),'IDs, independent references, rollover, deduplication and recovery')
assert '分層／私人住宅' in p.tags('擬議分層住宅','16')
assert '小型屋宇' in p.tags('新界豁免管制屋宇（小型屋宇）','16')
assert '分層／私人住宅' not in p.tags('由私人住宅改劃為學校','12A')
assert set(['小型屋宇','分層／私人住宅']) <= {x for r in by.values() for x in r[2]}
