"""Read-only source validation for transport and buildings. Output counts only.

The publication pipeline never calls this module or uses its results as pins.
"""
from collections import Counter, defaultdict
from datetime import datetime
import csv, io, re, subprocess, xml.etree.ElementTree as ET
from pyproj import Transformer


def download(url):
    return subprocess.check_output(['curl','--disable','--proto','=https','-fsS','--compressed',
                                    '--max-filesize','90000000','--max-time','55',url])


def tr(name):
    folder = ('https://static.data.gov.hk/td/routes-fares-xml/' if name.isupper() else
              'https://www.td.gov.hk/datagovhk_tis/traffic-notices/')
    xml = download(folder + name + '.xml')
    if re.search(br'<!DOCTYPE|<!ENTITY',xml,re.I):
        raise ValueError('XML declaration not supported')
    return [{v.tag:(v.text or '').strip() for v in row} for row in ET.fromstring(xml)]


def transport():
    convert=Transformer.from_crs(2326,4326,always_xy=True)
    for mode in ['BUS','GMB']:
        coords=tr('STOP_'+mode)
        names=tr('RSTOP_'+mode)
        by_name=defaultdict(set)
        valid=set()
        for r in coords:
            lon,lat=convert.transform(float(r['X']),float(r['Y']))
            if 113.7<lon<114.6 and 22.1<lat<22.62:
                valid.add(r['STOP_ID'])
        for r in names:
            if r.get('STOP_NAMEC') and r['STOP_ID'] in valid:
                by_name[r['STOP_NAMEC']].add(r['STOP_ID'])
        print('TRANSPORT',mode,len(coords),'positions',len(valid),'valid IDs',len(names),
              'route stops',sum(r.get('STOP_ID') in valid for r in names),'joins',
              len(by_name),'names',sum(len(x)>1 for x in by_name.values()),'ambiguous')
        if mode=='BUS':
            stops=by_name
    for name in ['Notices_on_Public_Transports','Special_Traffic_and_Transport_Arrangement']:
        notices=tr(name)
        counts=Counter()
        for r in notices:
            counts['unique district field']+=bool(re.fullmatch(r'\d+',r['TrafficNoticesDistrictID']))
            try:
                datetime.strptime(r['StartEffectiveDate'],'%d.%m.%Y')
                counts['start date']+=1
            except ValueError:
                pass
            text=' '.join(re.sub('<[^>]*>',' ',r[k]) for k in ['Title_TC','Content_TC'])
            hits={sid for nm,ids in stops.items() if len(nm)>=4 and nm in text for sid in ids}
            counts['multiple' if len(hits)>1 else 'one' if hits else 'none']+=1
        print('TRANSPORT',name,len(notices),len({r['TNID'] for r in notices}),dict(counts))


def buildings():
    for code,suffix in [('51','1629267205229_15699'),('52','1629267205235_45136'),
                        ('56','1629267205236_397')]:
        data=download('https://portal.csdi.gov.hk/server/services/common/bd_rcd_'+suffix+
                      '/MapServer/WFSServer?service=wfs&request=GetFeature&typename=BDMD'+code+
                      '&outputFormat=CSV')
        rows=csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
        fields=rows.fieldnames
        counts=Counter()
        n=0
        values=[]
        for row in rows:
            n+=1
            values.append((row.get('AddressTC'),row.get('Shape'),row.get('YearTC'),row.get('MonthTC')))
            counts.update(k for k,v in row.items() if v and str(v).strip() not in ['-','N.A.','N/A'])
        if not n or len(fields)<4 or len(fields)>180:
            raise ValueError('missing columns')
        print('DETAIL',code,len(set(v[1]for v in values)),len(set(v[0]for v in values)),Counter(v[1].split('(')[0].strip()[:10]for v in values).most_common(3),sorted({v[2]for v in values})[-3:],fields[:25])
        print('BUILDINGS',code,n,{k:counts[k] for k in fields if k and re.search('date|lot|geom|point|shape|year|month|addr|street|location|district|no$|coord',k,re.I)})


if __name__=='__main__':
    for fn in [buildings]:
        try:
            fn()
        except Exception as exc:
            print('HOLD',fn.__name__,type(exc).__name__,str(exc)[:75])

"""Research only. Inspect historical XML sections of two listed resources."""
import datetime as dt,concurrent.futures,subprocess,urllib.parse,re,json
from xml.etree import ElementTree as ET
import planning as p, catalogue52 as c
db=json.loads(p.DB.read_bytes())
def archive(method,q,**query):
 assert q in c.read()['apps']
 url='https://app.data.gov.hk/v1/historical-archive/'+method+'?'+urllib.parse.urlencode(dict(url=c.endpoint('apps',q),**query))
 body=subprocess.check_output(['curl','--disable','--proto','=https','--proto-redir','=https','-sSL','-w','%{http_code}','--max-time','9','--max-filesize','8000000',url],stderr=subprocess.DEVNULL,timeout=11)
 if body[-3:]!=b'200':
  print('QHISTORY',q,method,query,body[-3:],re.sub('[^a-zA-Z0-9 ._-]+',' ',body[:170].decode('utf8','ignore')),flush=True)
  return b'{"timestamps":[]}'
 return body[:-3]
def read(q):
 try:
  versions=[]
  yesterday=(dt.date.today()-dt.timedelta(days=1)).strftime('%Y%m%d')
  for y in range(2021,2027):
   versions+=json.loads(archive('list-file-versions',q,start=str(y)+'0101',end=min(yesterday,str(y)+'1231')))['timestamps']
  stamps=sorted(set(s for s in versions if re.fullmatch(r'\d{8}-\d{4}',s)))
  print('QHISTORY',q,'versions',len(stamps),stamps[:4],stamps[-4:],flush=True)
  for s in list(dict.fromkeys(stamps[-2:]+stamps[:2]+[v for v in stamps if v<'20230818'][-2:])):
   try:
    xml=archive('get-file',q,time=s)
    r=ET.fromstring(xml)
    print('QHISTORY',q,s,len(xml),r.tag,len(r.findall('S16/Application')),flush=True)
    rows=p.apps(xml,q)
    old=db['apps'][q]
    print('QHISTORY',q,s,'total',len(rows),'missing',len(set(tuple(r[:3])for r in old)-set(tuple(r[:3])for r in rows)),flush=True)
   except Exception as exc:print('QHISTORY',q,s,type(exc).__name__,flush=True)
 except Exception as exc:print('QHISTORY',q,'listing exception',type(exc).__name__,flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(read,p.LEGACY_16))
