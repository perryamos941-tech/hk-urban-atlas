"""Sidecar: conservative identity, append-only observations, no fuzzy merges."""
from lands import *
from collections import Counter,defaultdict
def identity(r):
 if 'part'in r:return digest([r['source'],r['part'],r['notice'],r['published'],r['g']])
 return digest([r['source'],r['lot'],r.get('name'),r.get('address'),r.get('grant'),r.get('sold'),r.get('exit'),r.get('cancel')])
def update(old,keys,batches,today):
 check(today>=old.get('checked',''),'clock')
 counts={};periods={};rows={};hist=list(old.get('events',[]));prev=old.get('rows',{})
 for k,b in zip(keys,batches,strict=True):
  check(b and len(b)>=old.get('counts',{}).get(k,0)*.75,'drop')
  counts[k]=len(b);ids=Counter(map(identity,b))
  latest=periods[k]=source_period(k,b)
  if k=='land_notice':check(latest,'unrecognised notice dates')
  if k.startswith('res_'):check(latest>=old.get('periods',{}).get(k,''),'rollback')
  for r in b:
   key=identity(r)
   if ids[key]>1:key=digest(r)
   check(key not in rows and r['source']==k,'duplicate')
   rows[key]=r
 for key in sorted(rows.keys()|prev.keys()):
  a=prev.get(key);b=rows.get(key)
  if a==b or not old:continue
  kind='missing' if not b else 'new' if not a else 'update'
  if a and b and a.get('eta') and b.get('eta') and a['eta']!=b['eta']:kind='delay' if b['eta']>a['eta'] else 'early'
  record=dict(day=today,id=key,kind=kind,revision=digest(b),before={k:v for k,v in (a or {}).items()if k!='g'},after={k:v for k,v in (b or {}).items()if k!='g'})
  hist.append(record)
 return dict(rows=rows,baseline=old.get('baseline',today),checked=today,counts=counts,events=hist,periods=periods)
def relations(rows):
 lots=defaultdict(list)
 for r in rows:
  if r.get('lot') and r['lot'] not in ('待定','N.A.'):lots[r['lot']].append(r)
 for group in lots.values():
  for r in group:
   related=[x for x in group if x['id']!=r['id']]
   if related:r['related']=[x['id'] for x in related]
   if r['source']!='res_grant' or not r.get('grant'):continue
   matches=[x for x in related if x['source']=='consent_cancel' and all(x.get(n)==r.get(n)for n in ('grant','address','name','units','effective'))]
   if len(matches)==1:r['revoked']=matches[0]['cancel']
def pack(put):
 from shapely.geometry import shape
 db=json.loads(Path('observations.json').read_bytes());check('housing'in db,'missing housing')
 info={};rows=[];groups=defaultdict(list)
 for group,obj in db.items():
  info[group]={k:v for k,v in obj.items()if k not in ('rows','events')}
  # A retained legacy snapshot may have a text-sorted period. Recompute
  # without changing any persisted observations or firing update events.
  info[group]['periods']={k:source_period(k,(r for r in obj['rows'].values() if r['source']==k)) for k in GROUPS[group]}
  check(sum(obj['counts'].values())==len(obj['rows']),'incomplete')
  for key,r in obj['rows'].items():
   k=r['source'];check(k in GROUPS[group] and set(r)==set(REG[k]['fields'])|{'g','source'},'scope')
   check(not re.search(r'@|PRIVATE_CANARY|<[^>]+>',encode(r)),'leak')
   if k=='land_sale' and not r.get('sold'):continue
   row=dict(r,id=key)
   if k=='land_notice':
    row['latestPublished']=latest_notice(r['published'])
    g=shape(row.pop('g'));row['bbox']=g.bounds
    groupid='parcel'+key[:2];groups[groupid].append([key,r['g']]);row['file']=groupid
   rows.append(row)
 for name,items in groups.items():put(name,dict(credit=CREDIT,items=items))
 relations(rows)
 put('landlog',dict(credit=CREDIT,events=[v for o in db.values()for v in o['events']]))
 put('lands',dict(credit=CREDIT,links={k:r['dataset']for k,r in REG.items()},info=info,rows=rows))
