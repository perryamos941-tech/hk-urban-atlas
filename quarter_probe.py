"""Read-only check of catalogue and published XML integrity. Log counts only."""
import planning as p,catalogue52 as c,json,subprocess,collections
db=json.loads(p.DB.read_bytes())
for key in c.DATASETS:
 try:
  url='https://data.gov.hk/tc-data/api/3/action/package_show?id='+c.DATASETS[key]
  body=json.loads(subprocess.check_output(['curl','--disable','--proto','=https','-fsS','--compressed','--max-time','20','--max-filesize','5000000',url]))
  allowed=c.parse(key,body)
  print('QPROBE',key,'live',len(allowed),max(allowed),'known',max(c.read()[key]),'hidden',sorted(set(db[key])-allowed.keys()),'formats',dict(collections.Counter(r.get('format')for r in body['result']['resources'])),flush=True)
  for r in body['result']['resources']:
   if '2026' in str(r.get('url','')):print('QPROBE',key,r.get('format'),str(r.get('url',''))[:128],flush=True)
  for q in (['20212','20213','20263']if key=='apps'else['20263']):
   if q not in allowed:continue
   try:
    x=p.pull(key,q)
    if key=='apps':
     root=p.ET.fromstring(x)
     print('QPROBE',key,q,'sections',[(r.tag,len(r))for r in root],'old',dict(collections.Counter(r[1]for r in db[key][q])),flush=True)
     try:
      rows=p.apps(x,q)
      print('QPROBE',key,q,'whole xml',len(rows),'missing',len(set(tuple(z[:3])for z in db[key][q])-set(tuple(z[:3])for z in rows)))
     except Exception as exc:print('QPROBE whole xml',q,type(exc).__name__,str(exc)[:40])
    print('QPROBE',key,q,'verified',len(p.verified_quarter(key,q,x,db[key][q])))
   except Exception as exc:print('QPROBE',key,q,type(exc).__name__,str(exc)[:64])
 except Exception as exc:print('QPROBE',key,type(exc).__name__)
