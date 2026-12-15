"""Normalise public fields only. Never store applicant or consultant fields."""
import html,re,math,csv,io,json,hashlib
from collections import defaultdict
from shapely.geometry import Point,shape
def encode(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(x):return hashlib.sha256(encode(x).encode()).hexdigest()[:24]
def clean(x):return ' '.join(re.sub('<[^>]*>',' ',html.unescape(str(x or ''))).split())
def key(s):return re.sub(r'[^a-z0-9一-鿿]','',s.lower().replace('&','and'))
def require(value,why):
 if not value:raise ValueError(why)
def tags(s):
 return [t for t,p in [('安老院舍','(?:home|care).{0,28}elderly|aged home|rc[h]e|安老|護老'),('幼兒服務','child care centre|幼兒中心'),('商場',r'shopping (mall|cent[er]{2})|商場|購物中心'),('醫療','hospital|clinic|醫院|診所'),('教育','school|university|kindergarten|學校|幼稚園'),('社福','social welfare|社會福利'),('酒店','hotel|酒店'),('住宅','apartments?|flat[s]?\\b|residential (?:development|building)|family house|住宅|洋房'),('辦公室','office|辦公室'),('商業','commercial|retail|shop|商業'),('工業','industrial|factory|warehouse|工業|貨倉'),('數據中心','data cent')] if re.search(p,s,re.I)]
def parse(n,txt,total):
 items={};rows=list(csv.DictReader(io.StringIO(txt.lstrip('\ufeff'))))
 require(len(rows)==total and total>0,'incomplete BD '+str(n))
 for row in rows:
  r={k.lower().replace('_',''):v for k,v in row.items()}
  require({'domesticgfaen','nondomesticgfaen'}<=r.keys() and (n==53 or 'noofdomesticunitsen' in r),'BD schema changed')
  require(r['gmlid'].startswith('BDMD'+str(n)+'.'),'wrong table')
  y,m=int(r['yearen']),int(r['monthen']);x,z=float(r['longitude']),float(r['latitude'])
  require(2000<=y<=2100 and 1<=m<=12 and 113.75<x<114.5 and 22.13<z<22.6,'bad date or coordinate')
  addr=clean(r['addressen']);use=clean(r['buildingtypeen'])
  require(addr and use,'empty data')
  def num(k):
   try:return max(0,float(r.get(k,'0').replace(',','')))
   except ValueError:return 0
  e=dict(n=n,date=f'{y}-{m:02}',addr=addr,use=use,x=x,y=z,units=int(num('noofdomesticunitsen')),gfa=num('domesticgfaen')+num('nondomesticgfaen'),blocks=clean(r['noofblocksen']),op=clean(r.get('occupationpermitnoen')))
  items[digest(e)]=e
 return items
def address(e):return key(re.sub(r'\s*\d\.\d\.\d/\(\d+\)$','',e['addr']))
def phase(e):return set(re.findall(r'\bphase\s*([0-9]+[ab]?|[ivx]+)\b',e['addr'].lower()+' '+e['use'].lower()))
def consistent(group,e):
 # A missing value on an intermediate event must not bridge contradictory records.
 for _,a in group:
  if any(a[k] and e[k] and a[k]!=e[k] for k in ('units','op')):return False
  if phase(a) and phase(e) and phase(a)!=phase(e):return False
  if math.hypot((a['x']-e['x'])*102800,(a['y']-e['y'])*111100)>75:return False
 return True
def compatible(a,b):
 dist=math.hypot((a['x']-b['x'])*102800,(a['y']-b['y'])*111100)
 if dist>75:return 0
 if phase(a) and phase(b) and phase(a)!=phase(b):return 0
 if a['n']==56 and b['n']!=56:return 0
 if a['n']==b['n']==56 and a['op']!=b['op']:return 0
 if a['units'] and b['units'] and a['units']!=b['units']:return 0
 same=address(a)==address(b)
 g=max(a['gfa'],b['gfa']);delta=abs(a['gfa']-b['gfa'])/g if g else 1
 units=a['units']==b['units'] and a['units']>0
 similar=key(a['use'])==key(b['use'])
 if a['date']==b['date'] and a['n']==b['n'] and not (same and similar and delta<.001):return 0
 if units and delta<.015 and (dist<25 or a['units']>=10):return 5
 if delta<.002 and g>500 and dist<38 and (similar or same or set(tags(a['use']))&set(tags(b['use']))):return 4
 if similar and dist<10 and delta<.005 and a["n"]<b["n"]:return 4
 if same and dist<28 and (delta<.07 or similar and (not min(a['gfa'],b['gfa']) or delta<.2)):return 3
 if same and dist<10 and units:return 2
 return 0
def join(events,prior):
 groups=defaultdict(list);grid=defaultdict(set);unresolved={}
 def cell(e):return int(e['x']*1000),int(e['y']*1000)
 for i,e in sorted(events.items(),key=lambda t:(t[1]['date'],t[1]['n'],t[0])):
  x,y=cell(e);pid=prior.get(i)
  if not pid:
   choices={p for a in range(x-1,x+2) for b in range(y-1,y+2) for p in grid[a,b]}
   raw={p:compatible(groups[p][-1][1],e) for p in choices}
   scores={p:s for p,s in raw.items() if not s or consistent(groups[p],e)}
   best=max(scores.values(),default=0);w=[p for p in scores if scores[p]==best and best]
   if len(w)==1:pid=w[0]
   else:
    pid='bd-'+i
    if w:unresolved[pid]=sorted(w)
    elif any(raw.values()):
     for p,s in raw.items():
      if s:unresolved[p]=sorted(set(unresolved.get(p,[]))|{pid})
     unresolved[pid]=sorted(p for p,s in raw.items() if s)
  groups[pid].append((i,e));grid[x,y].add(pid)
 return groups,unresolved
def projects(groups,amb,plans,zones,end,blocked=()):
 def districts(pt):return [n for n,g in zones.items() if g.covers(pt)]
 out={};month=lambda d:int(d[:4])*12+int(d[5:7])
 points={}
 for pid,items in groups.items():
  ev=[e for i,e in items];e=ev[-1];last=max(v['n'] for v in ev);pt=Point(e['x'],e['y']);points[pid]=pt
  ts=tags(e['use']);name=re.sub(r'\s*\d\.\d\.\d/\(\d+\)$','',e['addr'])
  name=name.split(' D.D.')[0].split(', New Territories')[0]
  if len(name)>88:name=name[:86]+'…'
  ds=districts(pt)
  stage={53:'approved',54:'consent',55:'started',56:'done'}[last]
  review=pid in amb or not ds or (month(end)-month(e['date'])>48 and stage!='done')
  out[pid]=dict(pid=pid,title=(ts[0] if ts else '新建樓宇')+' · '+name,category='bd',phase=stage if not review or stage=='done' else 'stale',label=e['use'],publisher='屋宇署',url='https://data.gov.hk/tc-data/dataset/hk-bd-opendata-monthly-digests',g=[dict(type='Point',coordinates=[e['x'],e['y']])] if ds else [],districts=ds,tags=ts,events=[[v['date'],v['n']] for v in ev],aliases=list(dict.fromkeys(v['addr'] for v in ev)),units=e['units'],blocks=e['blocks'],op=e['op'],why='配對有歧義' if pid in amb else '位置待核實' if not ds else '逾四年未有新紀錄' if review and stage!='done' else '')
 # Withhold uncertain overlaps with a later occupation permit for manual review.
 occupied=defaultdict(list)
 for i,pt in points.items():
  if out[i]['phase']=='done':occupied[(round(pt.x,3),round(pt.y,3))].append(i)
 for i,r in out.items():
  if r['phase'] in ('done','stale'):continue
  pt=points[i];e=groups[i][-1][1]
  for j in occupied[round(pt.x,3),round(pt.y,3)]:
   other=groups[j][-1][1]
   if other['date']>=e['date'] and pt.distance(points[j])<.00025 and (address(e)==address(other) or set(r['tags'])&set(out[j]['tags'])):
    r.update(phase='stale',why='附近有較後的佔用許可證，配對待核實');break
 return out
