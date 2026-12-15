"""Independent field and row checks on the public sidecar."""
import json,datetime
from pathlib import Path
src=json.load(open('observations.json'))
dst=json.load(open('dist/lands.json'))
out={r['id']:r for r in dst['rows']}
counts={}
for group,obj in src.items():
 for key,r in obj['rows'].items():
  k=r['source']
  if k=='land_sale' and not r['sold']:
   assert key not in out
   continue
  x=out[key];counts[k]=counts.get(k,0)+1
  for field,v in r.items():
   if field=='g' and k=='land_notice':
    d=json.loads(Path('dist',x['file']+'.json').read_bytes());assert dict(d['items'])[key]==v and d['credit']==dst['credit']
   else:assert x[field]==v
   if field in ['eta','sold','exit','grant','cancel','effective'] and v:datetime.date.fromisoformat(v)
  assert not(set(x)&{'applicant','phone','email','bank','notes'})
assert sum(counts.values())==len(out)==len(dst['rows'])
assert all(k in counts for k in ('res_pending','res_grant','res_exit','consent_cancel'))
print('PASS packaged record integrity',counts,'cancelled grants',sum('revoked'in r for r in out.values()))
