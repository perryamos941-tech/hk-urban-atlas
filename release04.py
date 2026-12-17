"""Verify packaged assets before upload and check immutable public release identity."""
import hashlib,json,sys,time,subprocess,os
from pathlib import Path
from version53 import VERSION,verify_version
def sha(b):return hashlib.sha256(b).hexdigest()
PDF_FILES=['pdf-lib58.js','fontkit58.js','report58.js','pdf58.ttf','pdf58-licences.txt']
def stamp():
 p=Path('dist')
 files={x.name:sha(x.read_bytes())for x in p.iterdir()if x.name!='release.json'}
 assert sum(x.stat().st_size for x in p.iterdir())<349000000
 assert all(n in files for n in ['poster.js','construction.json','search5.js','health5.json','sources52.json','localities5.json','planning.js','planning.json','evidence53.json','plan-points.json','lands.json','extra511.json','notices511.json','replay.json','start.json','index.html','rail-news.json'])
 html=(p/'index.html').read_text()
 assert all(files[n] in html for n in PDF_FILES)
 assert 'offline5.js' in files
 verify_version(html,(p/'atlas.js').read_text(),(p/'plus.js').read_text())
 assert all(files[n]in html for n in ['poster.js','construction.json','search5.js','health5.json','sources52.json','localities5.json','planning.js','planning.json','evidence53.json','plan-points.json','lands.json','extra511.json','notices511.json','replay.json','start.json'])
 meta=json.loads((p/'lands.json').read_bytes())['info']
 assert meta['housing']['counts']['res_pending']>0
 (p/'release.json').write_text(json.dumps(dict(version=VERSION,schema=4,files=files,source=meta,commit=os.getenv('GITHUB_SHA','local')),sort_keys=True))
def get(name):
 return subprocess.check_output(['curl','-fsS','--max-time','25','https://perryamos941-tech.github.io/hk-urban-atlas/'+name+'?check='+str(time.time_ns())])
def live():
 for attempt in range(7):
  try:
   r=json.loads(get('release.json'))
   assert r['commit']==os.environ['GITHUB_SHA'] and r['schema']==4 and r['version']==VERSION
   for n in ['index.html','start.json','environment.js','environment-meta.json','cnp.json','lands.json','extra511.json','notices511.json','atlas.js','plus.js','offline5.js','poster.js','construction.json','search5.js','health5.json','sources52.json','localities5.json','planning.js','planning.json','evidence53.json','plan-points.json','replay.json']+PDF_FILES:
    assert sha(get(n))==r['files'][n],n
   print('PASS public RC',r['commit']);return
  except Exception:
   if attempt==6:raise
   time.sleep(12)
if __name__=='__main__':live() if '--live' in sys.argv else stamp()
