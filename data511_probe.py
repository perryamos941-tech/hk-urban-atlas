import re,io,csv,subprocess,xml.etree.ElementTree as ET,collections
def download(u):
 return subprocess.check_output(['curl','--disable','--max-time','55','--proto','=https','--max-filesize','90000000','-fsS','--compressed',u])
for name in ['Notices_on_Public_Transports','Special_Traffic_and_Transport_Arrangement','STOP_BUS','RSTOP_BUS','STOP_GMB']:
 try:
  b=download(('https://static.data.gov.hk/td/routes-fares-xml/' if name.isupper() else 'https://www.td.gov.hk/datagovhk_tis/traffic-notices/')+name+'.xml')
  root=ET.fromstring(b)
  print('TD511',name,len(b),len(root),root.tag,[(e.tag,(e.text or '')[:22])for e in root[0]][:25])
 except Exception as e:print('TD511',name,type(e).__name__,str(e)[:80])
for t in ['11','12','13','14','15','16','17','25']:
 try:
  b=download('https://static.data.gov.hk/bd/opendata/monthlydigests/Md'+t+'.csv')
  rows=list(csv.reader(io.StringIO(b.decode('utf-8-sig',errors='replace'))))
  print('BD511',t,len(rows),rows[0][:18])
 except Exception as e:print('BD511',t,type(e).__name__)
