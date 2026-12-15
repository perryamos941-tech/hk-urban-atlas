import build,verify,environment as env,json,time
from pathlib import Path
def read(s):return json.loads(Path(s).read_bytes())
def sync():
 prev=None;idset=None
 for i in range(1,4):
  build.run();verify.verify();env.sync(force=True)
  d=read('site/projects.json');j=read('site/changes.json')
  errors=[k for k,v in d['meta']['sources'].items() if v['status']!='ok']
  ids={r['pid'] for r in d['records']}
  for k in ['cnp','eia']:
   x=read('environment/'+k+'.json')
   assert len(set(r['id'] for r in x['rows']))==len(x['rows'])
   if x['status']!='ok':errors.append(k)
  print('ROUND',i,d['meta']['checked'],len(ids),'events',sum(map(len,j['months'].values())),'fallback',errors)
  if prev is not None:
   assert prev==j['months'] and idset==ids
  prev=j['months'];idset=ids
  assert not errors,errors
  if i!=3:time.sleep(120)
if __name__=='__main__':sync()
