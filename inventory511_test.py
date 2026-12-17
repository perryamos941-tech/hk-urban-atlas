"""Reconcile public data counts, provenance and dates before deployment."""
import hashlib
import json
import sys
from pathlib import Path
from collections import Counter
import extra511

root=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
def read(f):
    return json.loads((root/(f+'.json')).read_bytes())

extra=extra511.validate(read('extra511'))
notices=read('notices511')
health=read('health5')
inv=health['inventory']
sources=read('sources52')['sources']
assert len(sources)==inv['sources']
assert all(sources[k]==v for k,v in extra511.catalogue().items())
assert notices['terms'] and notices['credit'] and notices['source']==sources['land_notice']['url']
parcels=dict(notices['items'])
land=read('lands')['rows']
assert len(parcels)==len(notices['items'])==sum(r['source']=='land_notice' for r in land)
for r in land:
    if r.get('file'):
        assert dict(read(r['file'])['items'])[r['id']]==parcels[r['id']]
assert {e['id'] for e in inv['lines']}==set(extra['sources']) | set(read('lands')['links'])
assert Counter(r['source'] for r in extra['rows']+land)=={e['id']:e['count'] for e in inv['lines']}
for e in inv['lines']:
    if e['id'] in extra['sources']:
        raw=extra['sources'][e['id']]
        assert (e['ok'],e['checked'],e['stale'])==(raw['ok'],raw['checked'],raw['status']!='ok')
proj=read('projects')['records']
assert inv['facilities']==sum(bool(r.get('facilities')) for r in proj)
assert inv['completion']+inv['supply']==sum(bool(r.get('period')) for r in proj)
assert health['quarters']['through']==read('planning')['through']
html=(root/'index.html').read_text()
for f in ('extra511','notices511','health5','sources52'):
    assert hashlib.sha256((root/(f+'.json')).read_bytes()).hexdigest() in html
print('PASS inventory, official transaction records, slope schedules, geometry, provenance',inv['sources'],len(parcels),len(extra['rows']))
