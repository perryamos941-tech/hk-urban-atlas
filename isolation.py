import build,verify,json
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
orig=build.obtain
cache={}
def memo(k):
 if k not in cache:cache[k]=orig(k)
 return cache[k]
build.obtain=memo
build.run()
verify.verify()
old=build.site
sources=json.loads((old/'projects.json').read_bytes())['meta']['sources']
print('Actual fallback sources',sorted(k for k,v in sources.items() if v['status']!='ok'))
print('Beginning synthetic outages')
with TemporaryDirectory() as temp:
 d=Path(temp)/'site'
 shutil.copytree(old,d)
 build.site=verify.site=d
 before=json.loads((d/'projects.json').read_bytes())
 def failure(k):
  if k=='rddata':raise TimeoutError()
  if k=='bd53':return b'{}'
  return memo(k)
 build.obtain=failure
 build.run()
 verify.verify()
 after=json.loads((d/'projects.json').read_bytes())
 for k in ['rd','bd','work','plan','ho','los','north']:
  print('sync',k,after['meta']['sources'][k]['status'])
 for k in ['rd','bd']:
  assert after['meta']['sources'][k]['status']=='fallback'
  def rows(data):return {r['pid']:r for r in data['records'] if r['origin']==k}
  assert rows(after)==rows(before)
 build.obtain=lambda k:None
 try:build.run()
 except Exception as e:assert 'no valid project source' in str(e)
 else:raise AssertionError('outage not blocked')
 assert after==json.loads((d/'projects.json').read_bytes())
 print('PASS isolation')
