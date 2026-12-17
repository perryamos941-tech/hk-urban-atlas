import json,pathlib,subprocess,concurrent.futures
def req(url):
 return json.loads(subprocess.check_output(['curl','--disable','--retry','1','--max-time','60','--max-filesize','16000000','--proto','=https','-fsS','--compressed',url]))
d=pathlib.Path('preview')
d.mkdir(exist_ok=True)
def run(pair):
 k,r=pair
 u='https://portal.csdi.gov.hk/server/rest/services/common/'+r+'/FeatureServer/0'
 s=req(u+'?f=json')
 fields='OBJECTID,LPMWORKS_SLOPE_NUM,LPMWORKS_LOCATION,LPMWORKS_C_LOCATION,LPMWORKS_D_CBOARD,LPMWORKS_CONTRACT,LPMWORKS_DATE_START_C,LPMWORKS_DATE_COMP_C' if k=='slope' else 'OBJECTID,NAME_TC,ADDRESS_TC,SEARCH01_TC,NSEARCH01_TC,NSEARCH02_TC,NSEARCH03_TC,NSEARCH04_TC'+(',NSEARCH05_TC'if k=='exchange' else '')
 q=u+'/query?where=1%3D1&'
 rows=req(q+'outFields='+fields+'&outSR=4326&f=geojson')
 assert len(rows['features'])==req(q+'returnCountOnly=true&f=json')['count']
 print('CSDI',k,len(rows['features']))
 for name,obj in [(k,rows),(k+'-schema',s)]:
  obj['credit']='© Hong Kong SAR Government, Lands Department and Civil Engineering and Development Department, via CSDI Portal. https://portal.csdi.gov.hk/csdi-webpage/doc/TNC'
  (d/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False))
with concurrent.futures.ThreadPoolExecutor(3)as pool:list(pool.map(run,[('lease','landsd_rcd_1637225104335_55505'),('exchange','landsd_rcd_1637224372675_83413'),('slope','cedd_rcd_1636520198665_14775')]))
for id in ('hk-td-tis_22-traffic-notices','hk-td-tis_14-routes-fares-xml','hk-bd-opendata-monthly-digests','tpd-tpb1-planning-applications-under-12a-16-17-17b','tpd-tpb1-digital-planning-data-of-statutory-plans'):
 try:
  for a in req('https://data.gov.hk/tc-data/api/3/action/package_show?id='+id)['result']['resources']:
   print('CAT',id,a['name'][:48],a['url'][:165])
 except Exception as e:print('CAT skip',id,type(e).__name__)
