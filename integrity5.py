"""Read-only indicators. Dates of evidence stay separate from the refresh clock."""
from collections import Counter
from pathlib import Path
from datetime import date
import json, hashlib, math, re
def digest(x):
 return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def fields(rows):
 return digest(sorted({k for r in rows for k in r}))[:12]
def elapsed(a,b):
 return (int(a[:4])-int(b[:4]))*12+int(a[5:7])-int(b[5:7])
def review(r,period):
 if r.get('category')!='bd' or not r.get('events') or r.get('phase') in ('done','withdrawn'):return 0
 m=elapsed(period,max(x[0] for x in r['events']))
 return 36 if m>=36 else 24 if m>=24 else 12 if m>=12 else 0
def guard(previous,rows,completed):
 old={r['pid']:r for r in previous}
 if len(old)>=20 and sum(k in completed for k in old)>.15*len(old):raise ValueError('completion spike')
 seen=set()
 for row in rows:
  k=row['pid']
  if k in seen:raise ValueError('duplicate pid')
  seen.add(k)
  a=old.get(k)
  def pt(r):
   g=r.get('g',[])
   if len(g)==1 and g[0]['type']=='Point':return g[0]['coordinates'][:2]
  b=pt(row)
  if b and not (113.75<b[0]<114.55 and 22.12<b[1]<22.60):raise ValueError('invalid location')
  if a and b and pt(a):
   x,y=pt(a)
   if math.hypot((b[0]-x)*102,(b[1]-y)*111)>2:raise ValueError('position jump')
def report(p,put):
 meta=p['meta']; rows=p['records']
 out=[]
 for key,v in meta['sources'].items():
  rs=[r for r in rows if r['origin']==key]
  if key=='north':rs=meta['north']
  if key=='los':rs=[r for r in rows if 'openSpace' in r]
  out.append(dict(id=key,fetch=v.get('check'),ok=v.get('ok'),since=v.get("content_since"),period=v.get('period') or None,status=v['status'],count=len(rs),schema=fields(rs),content=digest(rs)[:16]))
 def load(n):return json.loads(Path('dist',n+'.json').read_bytes())
 d=load('planning');items=d['items']
 stats=Counter(review(r,meta['latest'])for r in rows if r['category']=='bd')
 refs=sum(bool(r[5]) for r in items)
 out.append(dict(id='tpb',fetch=d['checked'].get('apps'),ok=d['checked'].get('apps'),period=d['through'][0][:4]+' Q'+d['through'][0][-1],status='partial' if d['issues'] else 'ok',count=len(items),content=digest(items)[:16]))
 for k in ['cnp','eia','permits','closures','rail-news','construction']:
  x=load(k)
  out.append(dict(id=k,status=x.get('status','snapshot'),fetch=x.get('checked'),ok=x.get('ok'),period=x.get('through',x.get('date')),count=x.get('total',len(x.get('features',x.get('rows',[])))),content=digest(x.get('rows',x))[:16]))
 als=load('landmarks')
 out.append(dict(id='als',status='ok' if als.get('checked') else 'snapshot',fetch=als.get('checked'),ok=als.get('checked'),since=als.get('content_since'),count=len(als['places']),content=digest(als['places'])[:16]))
 visible=sum(not r.get('missing') and r['phase'] not in ('stale','done','withdrawn','rejected','revoked') and not any((r.get('application') or {}).get(k)for k in ('temp','minor'))for r in rows)
 import sources54
 policy=sources54.public()
 sources54.guard(policy)
 import planning
 raw=json.loads(planning.DB.read_bytes())
 attempt=raw.get('catalogueAttempt')
 if not isinstance(attempt,str) or not re.fullmatch(r'20\d\d-\d\d-\d\d',attempt):attempt=None
 quarters=dict(through=d['through'],checked=d['checked'],attempt=attempt,gaps=planning.public_gaps(d['issues'],raw))
 put('health5',dict(planningGIS=policy,quarters=quarters,evidence=load('evidence53')['meta'],sources=out,visible=visible,age=stats,refs=refs,total=len(items),issues=d['issues'],count=len(rows)))
def clues(snap,put):
 # Keep the OSM name dictionary separate. Locality centres do not identify parcels.
 from collections import defaultdict
 names=defaultdict(set)
 for n,y,x,kind,en in snap['places']:
  if kind in ('地名','道路') and re.fullmatch('[一-鿿]{3,25}',n) and not n.endswith(('區','半島','新界','香港島','新市鎮')):
   names[n].add((y,x))
 pts={k:next(iter(v))for k,v in sorted(names.items()) if len(v)==1}
 put('localities5',dict(points=pts,date=snap['date'],licence=snap['licence']))
def safe_token(value):
 # Represent checksum nibbles using letters to avoid generating phone-like numbers.
 return value.translate(str.maketrans('0123456789abcdef','abcdefghijklmnop'))
