"""Offline replay of the bounded TPB revision loop. No network or real case fixtures."""
import contextlib
import datetime as dt
import io
from unittest.mock import patch
import planning as p


def hearing(q, number=0, day='01', result='Deferred'):
 date=day+'/%02d/'%(3*int(q[-1])-2)+q[:4]
 return (f'<Application><ApplicationNo>A/TEST/{q}{number}</ApplicationNo>'
         f'<Decision_Date>{date}</Decision_Date><Address_Land_Lot_CHT>測試街</Address_Land_Lot_CHT>'
         f'<Applied_Use_Description_CHT>學校</Applied_Use_Description_CHT>'
         f'<Decision_ENG>{result}</Decision_ENG></Application>')


def resource(kind,q):
 day='01/%02d/%s'%(3*int(q[-1])-2,q[:4])
 if kind=='apps':
  body=''.join(hearing(q,i)for i in range(200))
  if q in p.LEGACY_16:
   # XML has no usable section 16 for these quarters.
   return '<Planning_Applications><S12A/><S17>'+hearing(q)+'</S17></Planning_Applications>'
  return '<Planning_Applications><S16>'+body+'</S16><S12A/><S17/></Planning_Applications>'
 return (f'<Statutory_Plans><Approved_Statutory_Plans_Gazetted><Statutory_Plan>'
         f'<Plan_Name>測試</Plan_Name><Plan_No>S/TEST/{q}</Plan_No><Exhibition_Date>{day}</Exhibition_Date>'
         '</Statutory_Plan></Approved_Statutory_Plans_Gazetted></Statutory_Plans>')


def reject(fn):
 try:fn()
 except ValueError:return
 raise AssertionError('invalid quarter accepted')


def run():
 q='20191'
 db=dict(credit=p.CREDIT,apps={},plans={},checked={'apps':'2026-07-01','plans':'2026-07-01'},issues=[])
 for _ in range(30):
  db['apps'][q]=p.apps(resource('apps',q),q,published_sections=True)
  db['plans'][q]=p.plans(resource('plans',q))
  if q in p.LEGACY_16:
   held=p.case('A/TEST/HELD'+q,'16','保留','', '住宅',db['apps'][q][0][2],'Approved')
   db['apps'][q]=sorted(db['apps'][q]+[held])
  q=p.nextq(q)
 through=max(db['apps'])
 old=sorted(db['apps'])[:-1]
 days=[dt.date(2026,7,2)+dt.timedelta(days=i)for i in range(len(old))]
 rotation={p.historical_checks(old,set(),d)[0]:d for d in days}
 assert set(rotation)==set(old)
 prior=p.dump(db)
 sample='20192'
 today=rotation[sample]
 requested=[]
 def revisions(kind,q):
  requested.append((kind,q))
  xml=resource(kind,q)
  if q==sample and kind=='apps':
   # Correct a decision, hold a second hearing with the same outcome, and discover a missed case.
   xml=xml.replace('Deferred','Withdrawn',1).replace('</S16>',hearing(q,1,'08')+hearing(q,250,'08')+'</S16>')
  if q==sample and kind=='plans':xml=xml.replace('測試','已更正')
  return xml
 after=p.sync(db,today,revisions)
 assert len(requested)==4 and len(set(requested))==4
 assert after['plans'][sample][0][3]=='已更正'
 assert after['checked']==dict.fromkeys(('apps','plans'),today.isoformat())
 history=p.group(after)
 assert history['A/TEST/'+sample+'0'][-1][2]=='withdraw'
 assert [e[:3]for e in history['A/TEST/'+sample+'1']]==[['2019-04-01','16','wait'],['2019-04-08','16','wait']]
 assert 'A/TEST/'+sample+'250' in history
 assert p.sync(after,today,revisions)==after and p.dump(db)==prior
 xml=resource('apps',sample)
 for bad in (xml.replace(hearing(sample),''),xml.replace('</S16>',hearing(sample)+'</S16>'),
             xml.replace('</S16>',hearing(sample,result='Approved')+'</S16>'),
             xml.replace('A/TEST/','Y/TEST/',1),xml.replace('<S17/>','<S17/><S17/>')):
  reject(lambda:p.verified_quarter('apps',sample,bad,db['apps'][sample]))
 for held in p.LEGACY_16:
  raw=resource('apps',held).replace('<S12A/>','<S16>'+hearing(held,214)+'</S16><S12A/>')
  assert p.verified_quarter('apps',held,raw,db['apps'][held])==db['apps'][held]
 def outage(k,q):
  requested.append((k,q))
  if q in (through,sample):raise TimeoutError()
  return resource(k,q)
 failure=p.sync(after,today+dt.timedelta(days=3),outage)
 assert failure['checked']==after['checked'] and failure['issues']==['apps'+through,'plans'+through]
 lost=p.sync(after,today,outage)
 assert lost['apps']==after['apps'] and lost['plans']==after['plans']
 assert 'apps'+sample in lost['issues']
 assert p.sync(lost,today+dt.timedelta(days=1),revisions)['issues']==[]
 # Many broken historical quarters must not trigger an unbounded catch-up loop.
 backlog=dict(db,issues=[k+v for k in ('apps','plans')for v in old])
 requested.clear()
 future=dt.date(2028,1,1)
 limited=p.sync(backlog,future,revisions)
 assert len(requested)==len(set(requested))==10 and max(limited['apps'])=='20264'
 assert all(k+'20271' in limited['issues'] for k in ('apps','plans'))
 assert '20271' not in limited['plans'] and len(limited['issues'])==2*(len(old)-2+1)
 # Changed catalogue identity freezes history. Unlisted/unfinished quarters stay closed.
 ledger={k:{q:k+q for q in db[k]}for k in ('apps','plans')}
 with patch.object(p.catalog,'read',return_value=ledger):
  changed={**ledger,'apps':{**ledger['apps'],sample:'changed'}}
  requested.clear()
  frozen,accepted=p.update(db,today,lambda:changed,revisions)
  assert not requested and accepted==ledger and frozen==dict(db,issues=['catalogue'])
  gone,accepted=p.update(db,future,lambda:ledger,revisions)
  # Both regular rotations plus a single, listed section 16 retry. A
  # collision with the regular slot must not issue a second download.
  regular=old[future.toordinal()%len(old)]
  expected={(kind,q) for kind in ledger for q in (through,regular)}
  expected.add(('apps',p.LEGACY_16[future.toordinal()%len(p.LEGACY_16)]))
  assert set(requested)==expected and len(requested)==len(expected)
  assert accepted==ledger and max(gone['apps'])==through
  assert sorted(gone['issues'])==['apps20263','plans20263']
  requested.clear()
  retry,accepted=p.update(gone,future+dt.timedelta(days=1),lambda:changed,revisions)
  assert not requested and accepted==ledger and retry==dict(gone,issues=['apps20263','catalogue','plans20263'])
  assert all(x['reason']!='unlisted' for x in p.public_gaps(retry['issues'],retry))
  assert not any(r[1]=='16'for q in p.LEGACY_16 for r in p.public_db(gone)['apps'][q])
 assert p.dump(db)==prior


if __name__=='__main__':
 with contextlib.redirect_stdout(io.StringIO()):run()
 print('PASS historical rotation, correction and repeat hearings, catalogue freeze, legacy holds and bounded retries')
