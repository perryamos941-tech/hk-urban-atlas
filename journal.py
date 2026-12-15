"""Public, append-only observations grouped by Hong Kong calendar month."""
import hashlib,re,json,collections
from pathlib import Path
def sig(b):return hashlib.sha256(b).hexdigest()
def dump(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
def de_site_id(title,geometry):
 # A provisional source key only. Progress, flats and availability can all change.
 return 'de-'+sig(dump(['site',title,geometry]))[:24]
def de_english(r):
 aliases=r.get('aliases') or []
 en=' '.join((aliases[0] or '').casefold().split()) if len(aliases)==1 else ''
 return en if re.search('[a-z]{3}',en) and en not in ('unknown','nil','tbc','n/a') else ''
def bind_de_sites(previous,rows,states):
 """Reuse the persisted public ID. No nearest-site guessing or status-based joins."""
 def index(items):
  by_site=collections.defaultdict(list)
  for r in items:
   if r['origin']=='de' and r['category']=='de' and r.get('g'):
    by_site[dump(r['g'])].append(r)
  return by_site
 old=index(previous);new=index(rows)
 reserved={r['pid'] for r in rows}|set(states)
 existing={r['pid'] for r in previous}
 def name(s):return ' '.join((s or '').casefold().split())
 for site,items in new.items():
  if len(items)!=1 or len(old.get(site,()))!=1:continue
  a=old[site][0];b=items[0]
  if b['pid'] in existing or a['pid'] in reserved or a['phase'] in ('done','withdrawn'):continue
  same_title=name(a['title'])==name(b['title']) and bool(name(b['title']))
  # Only the published English name can establish a renamed Chinese site.
  # The site must be a unique exact match in both snapshots as well.
  en=de_english(a)
  renamed=a['phase']!='stale' and en and en==de_english(b)
  if same_title or renamed:
   b['pid']=a['pid'];reserved.add(a['pid'])
def matchkey(r):
 return r['category'],dump(r['g']),r['label'] if r['category']=='bd' else ''
def changes(before,after):
 if not before:return [('new','本站首次收錄')]
 ev=[]
 if before['phase']!=after['phase']:
  k={'started':'start','done':'done','withdrawn':'withdrawn','stale':'missing'}.get(after['phase'],'progress')
  if after['phase']=='build' and before['phase']=='plan':k='start'
  ev.append((k,before['phase']+' → '+after['phase']))
 if after['origin']=='de' and before['phase']==after['phase'] and before['label']!=after['label']:
  ev.append(('progress','用地階段 '+before['label']+' → '+after['label']))
 if before.get('period')!=after.get('period'):
  a,b=[str(r.get('period') or '未定') for r in (before,after)]
  kind='date'
  if all(re.fullmatch(r'20\d\d(?:-\d\d)?',t) for t in (a,b)) and a[:4]!=b[:4]:
   kind='delay' if b[:4]>a[:4] else 'early'
  ev.append((kind,('供地 ' if after['category']=='de' else '預計落成 ')+a+' → '+b))
 added=set(after.get('facilities',{}))-set(before.get('facilities',{}))
 if added:ev.append(('facility','、'.join(sorted(added))))
 if before['title']!=after['title']:ev.append(('rename',before['title']+' → '+after['title']))
 if not ev and any(after.get(k)!=before.get(k) for k in ('units','flats','label','start','events','facilities','g')):ev.append(('update','官方資料欄位變更'))
 return ev
def merge(previous,rows,completed,states,stamp,origins):
 if 'de' in origins:bind_de_sites(previous,rows,states)
 old={r['pid']:r for r in previous if r['origin'] in origins}
 prev={r['pid']:r for r in old.values() if r['phase'] not in ('done','withdrawn')}
 oldkeys=collections.defaultdict(list)
 for i,r in prev.items():oldkeys[matchkey(r)].append(i)
 nowkeys=collections.Counter(map(matchkey,rows))
 seen=set();events=[];out=[]
 known={r['pid'] for r in rows}
 for r in rows:
  k=matchkey(r);i=r['pid']
  if i not in old and nowkeys[k]==1 and len(oldkeys[k])==1 and r['origin'] in ('ha','ho'):
   key=oldkeys[k][0]
   if key not in known and key not in states and old[key]['label']==r['label']:i=key;r['pid']=key
  if i in seen or i in old and i not in prev:raise ValueError('id collision or status reversal')
  seen.add(i);out.append(r)
  for kind,msg in changes(old.get(i),r):events.append([stamp,i,kind,msg])
 for i,r in old.items():
  if i in seen:continue
  new=completed.get(i) or dict(r,phase=states.get(i,'stale') if i in prev else r['phase'])
  out.append(new)
  for kind,msg in changes(r,new):events.append([stamp,i,kind,msg])
 return out,events
def save(site,out,previous=None,completed=None,states=None):
 journal=site/'changes.json';stamp=out['meta']['checked']
 if previous:
  if not journal.exists():raise ValueError('missing baseline')
  j=json.loads(journal.read_text())
  if stamp<j['checked'] or out['meta']['latest']<previous['meta']['latest']:raise ValueError('older snapshot')
  out['records'],events=merge(previous['records'],out['records'],completed,states,stamp,out['meta']['policies'])
  retained={r['pid'] for r in out['records']}
  for key in j['months']:j['months'][key]=[x for x in j['months'][key] if x[1] in retained]
  if events:j['months'].setdefault(stamp[:7],[]).extend(events)
 else:
  if journal.exists():raise ValueError('refusing baseline reset')
  j=dict(baseline=stamp,months={})
 j['checked']=stamp
 for name,data in [('projects',out),('changes',j)]:
  (site/(name+'.json')).write_bytes(dump(data))
 manifest=dict(checked=stamp,hashes={n:sig((site/n).read_bytes()) for n in ['projects.json','changes.json']})
 (site/'manifest.json').write_bytes(dump(manifest))
if __name__=='__main__':
 site=Path('site');save(site,json.loads((site/'projects.json').read_text()))
