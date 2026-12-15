"""A successful download alone must not enable an unlisted quarter."""
import contextlib,io,json
from datetime import date
import catalogue52 as c,planning as p
ledger=c.read()
def rejects(fn):
 try:fn()
 except (ValueError,KeyError):return
 raise AssertionError('catalogue guard failed')
for k,qs in ledger.items():
 data=[dict(format='XML',id=v,url=c.endpoint(k,q)) for q,v in qs.items()]
 def parse(rows):return c.parse(k,dict(success=True,result=dict(name=c.DATASETS[k],resources=rows)))
 assert parse(data)==qs
 for bad in [dict(data[0],url=data[0]['url']+'&year=2025'),dict(data[0],url=data[0]['url'].replace('www.ozp.tpb.gov.hk','example.org')),dict(data[0],id=data[1]['id']),dict(data[0],state='deleted')]:
  rejects(lambda: c.refresh(lambda t:parse([bad]+data[1:]) if t==k else ledger[t]))
 rejects(lambda:parse(data+data[:1]))
db=json.loads(p.DB.read_bytes())
old=p.dump(db)
calls=[]
def fail(*args):raise TimeoutError()
def fetch(k,q):
 calls.append((k,q))
 return fail()
def test(source):
 with contextlib.redirect_stdout(io.StringIO()):
  return p.update(db,date(2027,1,2),source,fetch)
for source in [fail,lambda:ledger]:
 saved,approved=test(source)
 assert (source==fail)==('catalogue' in saved['issues'])
 assert approved==ledger and all(saved[k]==db[k] for k in ledger)
 assert all(q in ledger[k] for k,q in calls) and p.dump(db)==old
assert all(s!='16' for q in ('20212','20213') for _,s,*rest in p.public_db(db)['apps'][q])
# A catalogued but broken new quarter must never activate a cached import.
candidate={k:dict(v) for k,v in ledger.items()}
for i,k in enumerate(ledger):candidate[k][p.nextq(max(ledger[k]))]='00000000-0000-0000-0000-00000000000'+str(i)
assert test(lambda:candidate)[1]==ledger
print('PASS CKAN activation, withheld history, malformed / missing and changed resources')

# A successful rollover with a genuinely new ID. Test from the last confirmed
# quarter independently of the raw pre-catalogue cache.
clean=p.public_db(db)
clean['issues']=[]
q=p.nextq(max(clean['apps']))
n=p.nextq(q)
today=date(int(n[:4]),3*int(n[-1])-2,1)
day='01/%02d/%s'%(int(q[-1])*3-2,q[:4])
def future(k,quarter):
 if quarter!=q:raise TimeoutError()
 body=''.join(f'<Application><ApplicationNo>A/TEST/{i}</ApplicationNo><Decision_Date>{day}</Decision_Date><Address_Land_Lot_CHT>測試街</Address_Land_Lot_CHT><Decision_ENG>Deferred</Decision_ENG></Application>'for i in range(90))
 return '<Planning_Applications><S16>'+body+'</S16><S12A/><S17/></Planning_Applications>' if k=='apps' else f'<Statutory_Plans><Approved_Statutory_Plans_Gazetted><Statutory_Plan><Plan_Name>測試</Plan_Name><Plan_No>S/TEST/1</Plan_No><Exhibition_Date>{day}</Exhibition_Date></Statutory_Plan></Approved_Statutory_Plans_Gazetted></Statutory_Plans>'
with contextlib.redirect_stdout(io.StringIO()):
 added,activated=p.update(clean,today,lambda:candidate,future)
assert activated['apps'][q]==candidate['apps'][q] and len(added['apps'][q])==90
print('PASS catalogue rollout from checked baseline',q)
