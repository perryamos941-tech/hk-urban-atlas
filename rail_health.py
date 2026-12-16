"""Check the public deployment independently of local build state."""
from rail_sync import *
import os,time
from version53 import VERSION,stamp_version
base='https://perryamos941-tech.github.io/hk-urban-atlas/'
def get(path):
 return subprocess.check_output(['curl','-fsS','--max-time','25','--retry','2',base+path])
def check_roads(permits,closures,clock):
 # Friday is the scheduled refresh day. Allow all of Friday for retries.
 day=clock.astimezone(HK).date()
 prior_friday=day-dt.timedelta(days=(day.weekday()-5)%7+1)
 checked=dt.date.fromisoformat(permits['checked'])
 check(prior_friday<=checked<=day,'permits outside Friday refresh window '+str(checked))
 stamp=dt.datetime.fromisoformat(closures['checked'])
 check(stamp.tzinfo is not None,'missing closures timezone')
 age=(clock-stamp).total_seconds()/3600
 check(0<=age<24,'closures stale or future '+str(stamp))
 if age>=12:print('::warning::Closures last checked',stamp)
def verify_live():
 html=get('?railcheck='+str(int(time.time()))).decode()
 check(VERSION in html and stamp_version(html)==html and 'rail-news' in html,'missing release')
 def asset(n):
  h=re.search('"'+n+r'"\s*:\s*"([0-9a-f]{64})"',html)[1]
  raw=get(n+'.json?v='+h)
  check(hashlib.sha256(raw).hexdigest()==h,n+' hash mismatch')
  return json.loads(raw)
 data=asset('rail-news');g=asset('rail-osm')
 validate(data)
 for group,record in asset('lands')['info'].items():
  check((now().date()-dt.date.fromisoformat(record['checked'])).days<3,'stale land source '+group)
  if record.get('fallback'):print('::warning::Lands fallback',group)
 main=asset('start')['p']
 health=asset('health5')
 check(health['count']==len(main['records']),'health discrepancy')
 for issue in health['issues']:print('::warning::Planning fallback',issue)
 for a in health['sources']:
  if a['id']=='tpb':
   import re as regex
   match=regex.fullmatch(r'(\d{4}) Q([1-4])',a['period'] or '')
   check(match is not None,'unknown planning period')
   lag=now().year*4+(now().month-1)//3+1-int(match[1])*4-int(match[2])
   if lag>1:print('::warning::Quarterly planning release pending',a['period'])

 env=asset('environment-meta');road=asset('permits')
 check_roads(road,asset('closures'),now())
 records=main['records']
 check(len(records)>0 and len(set(r['pid'] for r in records))==len(records),'project count')
 check(all(r['g'] for r in records if r['phase'] not in ('done','stale','withdrawn')),'missing locations')
 print('Snapshot',main['meta']['checked'],len(records),'projects',road['total'],'permits')
 for date,days in [(main['meta']['checked'][:10],2),(env['cnp']['ok'][:10],3),(env['eia']['ok'][:10],10)]:
  check(0<=(now().date()-dt.date.fromisoformat(date)).days<days,'snapshot stale '+date)
 for key,source in main['meta']['sources'].items():
  if source['status']!='ok':print('::warning::Recorded fallback',key,source.get('ok'))
 if data.get('missing'):print('::warning::Missing archive snapshots',data['missing'])
 msg=f"Rail · {len(data['rows'])} projects · {len(g['layers'])} mapped · {sum(len(x['points']) for x in g['layers'].values())} stops · {sum(len(x['tracks']) for x in g['layers'].values())} ways · RSS {data['checked']} · OSM {g['stamp']} · pending {len(data['pending'])} · gap {data.get('gap','–')} · review {len(g['review'])}"
 print(msg)
 if os.getenv('GITHUB_STEP_SUMMARY'):
  with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out: print(msg,file=out)
 for stamp,hours in [(data['checked'],12),(g['stamp'],240),(data['through'],72)]:
  check(-1<(now()-dt.datetime.fromisoformat(stamp)).total_seconds()/3600<hours,'stale or invalid timestamp '+stamp)
if __name__=='__main__':verify_live()
