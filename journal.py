"""Public, append-only observations grouped by Hong Kong calendar month."""
import hashlib,re,json,collections
from pathlib import Path
def sig(b):return hashlib.sha256(b).hexdigest()
def dump(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
def matchkey(r):
 return r['category'],dump(r['g']),r['label'] if r['category']=='bd' else ''
def changes(before,after):
 if not before:return [('new','本站首次收錄')]
 ev=[]
 if before['phase']!=after['phase']:
  k={'started':'start','done':'done','withdrawn':'withdrawn','stale':'missing'}.get(after['phase'],'progress')
  if after['phase']=='build' and before['phase']=='plan':k='start'
  ev.append((k,before['phase']+' → '+after['phase']))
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
 old={r['pid']:r for r in previous if r['origin'] in origins}
 prev={r['pid']:r for r in old.values() if r['phase'] not in ('done','withdrawn')}
 oldkeys=collections.defaultdict(list)
 for i,r in prev.items():oldkeys[matchkey(r)].append(i)
 nowkeys=collections.Counter(map(matchkey,rows))
 seen=set();events=[];out=[]
 known={r['pid'] for r in rows}
 for r in rows:
  k=matchkey(r);i=r['pid']
  if i not in old and nowkeys[k]==1 and len(oldkeys[k])==1 and r['origin'] in ('ha','ho','de'):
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
