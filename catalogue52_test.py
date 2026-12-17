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
 for extra in (dict(data[0],format='xlsx'),dict(data[0],url=data[0]['url'].replace('/api/','/changed/'))):
  rejects(lambda:parse(data+[extra]))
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
for q in p.LEGACY_16:
 approved=p.verified16(db,ledger,q)
 published=[r for r in p.public_db(db)['apps'][q] if r[1]=='16']
 assert published==([r for r in db['apps'][q] if r[1]=='16']if approved else [])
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

# Missing catalogue, broken feed and transport failure must remain distinct.
import copy
def run(source,download,initial=clean,day=today):
 with contextlib.redirect_stdout(io.StringIO()):return p.update(initial,day,source,download)
def reason(d):
 return next(x['reason'] for x in p.public_gaps(d['issues']+['withheld:apps'+q],d) if x['q']==q and x['kind']=='apps')
recorded=[]
def trap(k,s):
 recorded.append((k,s))
 raise TimeoutError
missing,_=run(lambda:ledger,trap)
assert reason(missing)=='unlisted' and ('apps',q) not in recorded
broken,_=run(lambda:candidate,lambda k,n:'<wrong/>')
offline,_=run(lambda:candidate,trap)
assert reason(broken)=='validation' and reason(offline)=='offline'
catalogue,_=run(fail,trap,missing)
assert reason(catalogue)=='withheld' and 'catalogue'in catalogue['issues']
assert p.public_gaps(['apps'+q,'withheld:apps'+q,'legacy16:20213'],missing)==[
 dict(kind='apps',q=q,reason='unlisted'),dict(kind='apps',q='20213',reason='section16')]

# A previously quarantined quarter needs a fresh, verified XML replay.
cached=copy.deepcopy(clean)
cached['apps'][q]=[list(row) for row in added['apps'][q]]
cached['apps'][q][0][4]='PRIVATE_CANARY'
held,unchanged=run(lambda:candidate,trap,cached)
assert unchanged==ledger and q not in p.public_db(held)['apps']
reloaded,allowed=run(lambda:candidate,future,cached)
assert allowed['apps'][q]==candidate['apps'][q] and reloaded['apps'][q]==added['apps'][q]
print('PASS quarter reasons and verified replacement of quarantined import')

# Replay corrected XML independently of any old spreadsheet values. One
# incomplete/previously unknown hearing must prevent the entire promotion.
oldq='20212'
legacy=copy.deepcopy(clean)
legacy.pop('verified16',None)
def xml16(n,extra=''):
 body=''.join(f'<Application><ApplicationNo>A/TEST/{i}</ApplicationNo><Decision_Date>03/04/2021</Decision_Date><Address_Land_Lot_CHT>測試街</Address_Land_Lot_CHT><Decision_ENG>Deferred</Decision_ENG></Application>' for i in range(n))
 return '<Planning_Applications><S16>'+body+extra+'</S16><S12A/><S17/></Planning_Applications>'
legacy['apps'][oldq]=p.apps(xml16(260),oldq)
legacy['apps'][oldq][0][4]='PRIVATE_CANARY'
for stamp in (today,today+p.dt.timedelta(days=1)):
 if stamp.toordinal()%2==0:break
def replay(raw,d=legacy):
 def sample(k,quarter):
  if k!='apps' or quarter!=oldq:raise TimeoutError
  return raw
 return run(lambda:ledger,sample,d,stamp)[0]
assert not p.public_db(legacy)['apps'][oldq]
for bad in [xml16(259),xml16(260).replace('A/TEST/0<','A/TEST/999<'),xml16(260,'<Application/>')]:
 rejected=replay(bad)
 assert not p.verified16(rejected,ledger,oldq) and not p.public_db(rejected)['apps'][oldq]
fixed=replay(xml16(260))
assert p.verified16(fixed,ledger,oldq)
newrows=p.public_db(fixed)['apps'][oldq]
assert len(newrows)==260 and all(r[4]=='測試街' for r in newrows)
assert 'legacy16:'+oldq not in p.public_db(fixed)['issues']
for fault in ['resource','rows']:
 changed=copy.deepcopy(fixed)
 if fault=='rows':changed['apps'][oldq][0][4]='PRIVATE_CANARY'
 else:changed['verified16'][oldq]['resource']='invalid'
 assert not p.public_db(changed)['apps'][oldq]
fixed['issues']=['apps'+oldq]
regression=replay(xml16(0),fixed)
assert p.public_db(regression)['apps'][oldq]==newrows and 'apps'+oldq in regression['issues']
print('PASS authorised XML-only S16 repair, integrity, tampering and rollback')
