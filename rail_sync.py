"""Independent updates for open press releases and ODbL reference geography."""
import json,sys,re,datetime as dt,subprocess,hashlib,html,math
from pathlib import Path
from xml.etree import ElementTree as ET
from email.utils import parsedate_to_datetime
from rail_seed import baseline
HK=dt.timezone(dt.timedelta(hours=8))
def now():return dt.datetime.now(HK)
def today():return now().date().isoformat()
root=Path('rail')
feed='https://www.info.gov.hk/gia/rss/general_zh.xml'
def check(ok,msg):
 if not ok:raise ValueError(msg)
def load(name):
 f=root/(name+'.json')
 return json.loads(f.read_bytes()) if f.is_file() else {}
def save(name,data):
 b=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
 check(len(b)<4000000,'size guard')
 f=root/(name+'.json')
 f.with_suffix('.tmp').write_text(b);f.with_suffix('.tmp').replace(f)
def normalize(s):
 return re.sub(r'[（()）\s／╱/\-]','',s.translate(str.maketrans('綫厦〇○一二三四五六七八九','線廈00123456789'))).lower()
def clean(n):
 return bool(re.fullmatch(r'[\u3400-\u9fffA-Za-z0-9（）／ ·-]{1,48}',n) and not re.search(r'\d{7}',n))
def parse(raw):
 check(len(raw)<5000000 and b'<!DOCTYPE' not in raw.upper(),'bad RSS')
 rows=[]
 for item in ET.fromstring(raw).findall('channel/item'):
  title,link,day,desc=[item.findtext(s) or '' for s in ('title','link','pubDate','description')]
  check(title and re.fullmatch(r'https://www\.info\.gov\.hk/gia/general/\d{6}/\d{2}/P\d+p?\.htm',link),'unexpected release')
  stamp=parsedate_to_datetime(day).astimezone(HK)
  check(stamp<now()+dt.timedelta(hours=5),'clock')
  rows.append((stamp.isoformat(timespec='seconds'),link,normalize(title).strip('​'),normalize(html.unescape(re.sub('<[^>]*>','',desc)))))
 check(len(rows)>=10,'short feed')
 return sorted(rows)
def match(title,rows):
 hits=[]
 for k,r in rows.items():
  for n in [r['name']]+r['aliases']:
   a=normalize(n)
   if re.search('[一-龥]',a) and len(a)>=3 and a in title:hits.append((k,a))
 return {k for k,a in hits if not any(a in b and len(a)<len(b) for _,b in hits)}
phases=['study','plan','approved','build','open']
import rail_recovery
def event(title,body,row):
 return rail_recovery.event(title,body,row,normalize)
def ingest(state,items):
 rows=state['rows'];pending=state.setdefault('pending',[])
 if not state.get('gap') and state.get('through') and items[0][0]>state['through']:state['gap']=items[0][0][:10]
 for stamp,url,title,body in items:
  d=stamp[:10]
  if d<state['baseline']:continue
  ids=match(title,rows)
  if not ids and body:
   mentions=match(body,rows)
   if mentions and not re.search('鐵路|延線|集體運輸|北環線|港鐵|增設',title):
    for key in mentions:
     events=rows[key]['events']
     if not any(e[2]==url for e in events):events.append([d,'內文提及 · 未確認進度',url])
    continue
  if not ids and re.search('鐵路|延線|集體運輸|北環線|港鐵|增設',title):
   m=re.fullmatch(r'(?:政府公布|政府宣布|政府展開|政府就)?(?:港鐵|增設)?([一-龥]{2,15}?(?:鐵路|延線|智慧綠色集體運輸系統|線|站))(?:工程|項目)?(?:可行性研究|展開研究|方案刊憲|鐵路方案刊憲|正式動工|今日動工|建造工程招標)(?:附圖)?',title)
   if m and (not m[1].endswith(('站','線')) or '港鐵' in title or '鐵路' in title or '延線' in title) and not re.search('巴士|公路|接駁|電纜|批准|諮詢|建議|跨部門|今日|立法會|政府|未來|現有|加快|研究|推展|擬建',m[1]):
    name=m[1].removesuffix('香港段鐵路') if '鐵路' in m[1][:-5] else m[1];k='new'+hashlib.sha256(name.encode()).hexdigest()[:12]
    rows[k]=dict(id=k,name=name,kind='green' if '集體' in name else 'station' if name.endswith('站') else 'line',phase='study' if '研究' in title else 'plan',source=url,year=None,milestone='',stations=[name[:-1]] if name.endswith('站') else [],aliases=[],history=[],events=[],eia='',parent='',discovered=d)
    ids={k}
   elif not any(x[1]==url for x in pending):pending.append([d,url])
  if len(ids)!=1:
   if ids and not any(x[1]==url for x in pending):pending.append([d,url])
   continue
  k=next(iter(ids));r=rows[k]
  if any(e[2]==url for e in r['events']):continue
  if stamp<r.get('last_stamp',r.get('last','')):
   r['events'].append([d,'歷史補錄 · 未改動現況',url]);continue
  ev=event(title,body,r)
  if not ev:continue
  label,stage,yr=ev
  if stage=='open' and r['phase']!='build':
   stage=None;label='通車消息待核'
  if stage and phases.index(stage)>phases.index(r['phase']):
   r['history'].append([d,r['phase'],stage,url]);r['phase']=stage
  if yr and r['phase']!='open' and r['year'] and 0<abs(r['year']-yr)<=10 and yr>=int(d[:4]) and ((yr<r['year'])==bool(re.search('提前|提早',title))) and re.search('開通|通車|投入服務',r['milestone']):
   r['history'].append([d,r['year'],yr,url]);r.update(year=yr,milestone='修訂通車目標')
  elif yr:label='時間表待核'
  r['events'].append([d,label,url]);r['last']=d;r['last_stamp']=stamp
 state['pending']=pending[-80:];state['through']=max(items[-1][0],state.get('through',''))
 return state
def sync(raw=None):
 state=load('updates') or dict(baseline='2026-12-15',rows=baseline())
 before=json.dumps([state.get(k) for k in ('rows','pending','gap','missing')],sort_keys=True)
 network=raw is None
 if network:raw=subprocess.check_output(['curl','--proto','=https','--proto-redir','=https','--retry','2','-fsSL','--max-time','45','--max-filesize','5000000',feed])
 items=parse(raw)
 check(now()-dt.datetime.fromisoformat(items[-1][0])<dt.timedelta(days=3),'stale feed')
 check(items[-1][0]>=state.get('through',''),'feed rollback')
 if network:items=rail_recovery.recover(state,items,today(),parse)
 ingest(state,items);state['checked']=now().isoformat(timespec='minutes')
 print('RSS',len(items),len(state['rows']),len(state['pending']))
 validate(state)
 # Skip an intermediate build only if the last published checks are still fresh.
 import os
 if os.getenv('RAIL_ONLY')=='true' and before==json.dumps([state.get(k) for k in ('rows','pending','gap','missing')],sort_keys=True):
  prior=load('updates').get('checked')
  if prior and now()-dt.datetime.fromisoformat(prior)<dt.timedelta(hours=5):
   print('No material railway changes')
   return
 save('updates',state)
def validate(s):
 check(set(baseline())<=set(s['rows']),'missing baseline')
 for k,r in s['rows'].items():
  check(k==r['id'] and r['phase'] in phases and clean(r['name']) and (not r['year'] or 2020<=r['year']<=2099),'unexpected project '+k)
  check(all(re.match('https://www[.](hyd|info)[.]gov[.]hk/',u)for u in [r['source']]+[a[2] for a in r['events']]),'source')
if __name__=='__main__':
 try:sync()
 except Exception as exc:
  print('::warning::Rail news unavailable, preserving last verified feed',str(exc)[:90])
  validate(load('updates'))
