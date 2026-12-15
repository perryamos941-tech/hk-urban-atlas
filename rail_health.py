"""Check the public deployment independently of local build state."""
from rail_sync import *
import os,time
base='https://perryamos941-tech.github.io/hk-urban-atlas/'
def get(path):
 return subprocess.check_output(['curl','-fsS','--max-time','25','--retry','2',base+path])
def verify_live():
 html=get('?railcheck='+str(int(time.time()))).decode()
 check('Beta 2D.11' in html or 'rail-news' in html,'missing release')
 def asset(n):
  h=re.search('"'+n+r'"\s*:\s*"([0-9a-f]{64})"',html)[1]
  raw=get(n+'.json?v='+h)
  check(hashlib.sha256(raw).hexdigest()==h,n+' hash mismatch')
  return json.loads(raw)
 data=asset('rail-news');g=asset('rail-osm')
 validate(data)
 msg=f"Rail · {len(data['rows'])} projects · {len(g['layers'])} mapped · {sum(len(x['points']) for x in g['layers'].values())} stops · {sum(len(x['tracks']) for x in g['layers'].values())} ways · RSS {data['checked']} · OSM {g['stamp']} · pending {len(data['pending'])} · gap {data.get('gap','–')} · review {len(g['review'])}"
 print(msg)
 if os.getenv('GITHUB_STEP_SUMMARY'):
  with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out: print(msg,file=out)
 for stamp,hours in [(data['checked'],12),(g['stamp'],240),(data['through'],72)]:
  check(-1<(now()-dt.datetime.fromisoformat(stamp)).total_seconds()/3600<hours,'stale or invalid timestamp '+stamp)
if __name__=='__main__':verify_live()
