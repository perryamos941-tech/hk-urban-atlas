import json,subprocess,concurrent.futures
def req(url):
 z=json.loads(subprocess.check_output(['curl','--disable','--max-time','25','--proto','=https','-fsS',url]))
 if 'error' in z:raise ValueError(str(z['error'])[:160])
 return z
def run(k):
 for svc in ['FeatureServer','MapServer']:
  u='https://portal.csdi.gov.hk/server/rest/services/common/'+k+'/'+svc
  try:
   a=req(u+'?f=json')
   print('CSDI',k,svc,a.get('layers'),a.get('tables'))
   for l in a['layers'][:4]:
    v=u+'/'+str(l['id'])
    d=req(v+'?f=json')
    print('CSDI',k,d.get('geometryType'),d.get('maxRecordCount'),[(f['name'],f['alias'],f['type'])for f in d.get('fields',[])])
    q=v+'/query?where=1%3D1&'
    print('CSDI',k,req(q+'returnCountOnly=true&f=json'))
    z=req(q+'outFields=*&resultRecordCount=2&outSR=4326&f=geojson')
    for f in z['features'][:2]:
     print('CSDI',k,{a:str(b)[:105] for a,b in f['properties'].items() if not any(m in a.lower()for m in ['name','owner','applicant','party','developer','person','holder','grantee','company'])},str(f.get('geometry'))[:85])
   return
  except Exception as e:print('CSDI',k,svc,str(e)[:145])
with concurrent.futures.ThreadPoolExecutor(3)as pool:list(pool.map(run,['landsd_rcd_1637225104335_55505','landsd_rcd_1637224372675_83413','cedd_rcd_1636520198665_14775']))
