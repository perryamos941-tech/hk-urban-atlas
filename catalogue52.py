"""Verify quarterly XML against the DATA.GOV.HK catalogue. Never fetch unlisted URLs."""
import json, re, subprocess, datetime as dt
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

LEDGER=Path('tpb_catalog53.json')
DATASETS={'apps':'tpd-tpb1-planning-applications-considered-by-the-tpb',
          'plans':'tpd-tpb1-list-and-information-of-statutory-plans-gazetted'}
ENDPOINT={'apps':'APPStatistic','plans':'OZPStatistic'}

def check(ok,why):
 if not ok:raise ValueError(why)

def endpoint(k,q):
 check(re.fullmatch('20[0-9]{2}[1-4]',q),'invalid quarter')
 return 'https://www.ozp.tpb.gov.hk/api/'+ENDPOINT[k]+'?year='+q[:4]+'&quarter='+q[-1]+'&type=xml'

def read():
 d=json.loads(LEDGER.read_bytes())
 check(set(d)==set(DATASETS),'unknown dataset')
 seen=set()
 for k,qs in d.items():
  for q,uid in qs.items():
   endpoint(k,q)
   check(re.fullmatch('[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',uid) and uid not in seen,'resource identity')
   seen.add(uid)
 return d

def parse(k,response):
 d=response['result']
 check(response['success'] is True and d['name']==DATASETS[k] and d.get('state','active')=='active','catalogue identity')
 out={}
 for v in d['resources']:
  if v.get('state','active')!='active':continue
  # The two selected catalogues publish quarterly XML only. A new format
  # or endpoint requires review, not a misleading "not yet listed" status.
  check(v.get('format','').lower()=='xml','unexpected format')
  link=v['url']
  u=urlsplit(link)
  check(u.scheme=='https' and u.netloc=='www.ozp.tpb.gov.hk' and u.path=='/api/'+ENDPOINT[k] and not u.fragment,'unexpected XML origin')
  vals=parse_qs(u.query,keep_blank_values=True,strict_parsing=True)
  check(set(vals)=={'year','quarter','type'} and all(len(x)==1 for x in vals.values()) and vals['type']==['xml'],'unexpected XML query')
  check(re.fullmatch(r'20[0-9]{2}',vals['year'][0]) and re.fullmatch('[1-4]',vals['quarter'][0]),'invalid quarter')
  q=vals['year'][0]+vals['quarter'][0]
  check(q not in out and re.fullmatch('[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',v['id']),'inconsistent quarter')
  out[q]=v['id']
 check(len(out)>=30 and len(set(out.values()))==len(out),'missing or duplicate resources')
 return out

def lookup(k):
 url='https://data.gov.hk/tc-data/api/3/action/package_show?id='+DATASETS[k]
 raw=subprocess.check_output(['curl','--proto','=https','-fsS','--compressed','--max-time','18','--retry','1','--max-filesize','5000000',url])
 return parse(k,json.loads(raw))

def refresh(get=lookup):
 old=read()
 # Only extend an intact known series. Unrelated endpoints, new datasets or
 # changes to previously approved resources require a separate review.
 result={}
 for k in DATASETS:
  series=get(k)
  check(all(series.get(q)==uid for q,uid in old[k].items()),'catalogue changed: '+k)
  result[k]={q:v for q,v in series.items() if q>='20191'}
  print('DATA.GOV.HK',k,len(series),'latest',max(series),series[max(series)])
 check(not set(result['apps'].values())&set(result['plans'].values()),'resource conflict')
 return result

if __name__=='__main__':
 try:refresh()
 except Exception as e:
  print('::warning::Unable to extend checked catalogue',type(e).__name__,str(e)[:160])
  for k,series in read().items():print('Offline verified baseline',k,len(series),max(series))
