"""Reverse deltas from the first verified v0.4 observation."""
from lands import *
def capture():
 state=Path('replay.json')
 p=json.load(open('site/projects.json'));stamp=p['meta']['checked']
 current={r['pid']:{n:r.get(n)for n in ('title','phase','period','origin','g','units','flats')} for r in p['records']}
 archive=json.loads(state.read_bytes()) if state.exists()else dict(start=stamp,checked=stamp,changes=[],last=current)
 check(stamp>=archive['checked'],'stale history')
 old=archive['last']
 for key in sorted(set(current)|set(old)):
  if old.get(key)!=current.get(key):archive['changes'].append([stamp,key,old.get(key)])
 archive.update(last=current,checked=stamp)
 state.write_text(encode(archive))
if __name__=='__main__':capture()
