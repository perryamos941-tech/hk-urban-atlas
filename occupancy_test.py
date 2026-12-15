"""HAVA regression and snapshot fail-safe checks. Run after pack.py."""
from pathlib import Path
import occupancy,construction,tempfile,json
from shapely.geometry import Point,shape
db=json.loads(construction.DB.read_bytes())
filtered,period=occupancy.apply(db)
assert filtered==json.loads(Path('dist/construction.json').read_bytes())
rows={ref:(flag,c) for ref,flag,c in db['features']}
visible={ref for ref,_,_ in filtered['features']}
assert all(rows[i]==(flag,c) for i,flag,c in filtered['features'])
assert period>='2026-09'
if db['date']=='2026-12-14':
 assert visible.isdisjoint({'w1353711570','w1353711571','w1353711572','w842398653'})
 places=json.loads(Path('site/landmarks.json').read_bytes())['places']
 hava=next(r for r in places if r[0]=='朗天峰')
 pts=[Point(x,y)for _,y,x in hava[5]]+[Point(hava[2],hava[1])]
 assert all(not any(shape(dict(type='MultiPolygon',coordinates=c)).covers(pt) for pt in pts)for _,_,c in filtered['features'])
with tempfile.TemporaryDirectory()as tmp:
 old=occupancy.REVIEW
 occupancy.REVIEW=Path(tmp)/'copy'
 occupancy.REVIEW.write_bytes(old.read_bytes())
 try:
  bad={'bd56':b'bad','cnt56':b'{"count":1}'}
  assert occupancy.apply(db,bad)[0]==filtered
  assert occupancy.REVIEW.read_bytes()==old.read_bytes()
  try:occupancy.apply({**db,'features':db['features'][:-1]},bad)
  except ValueError:pass
  else:raise AssertionError('unscreened snapshot admitted')
 finally:occupancy.REVIEW=old
print('PASS HAVA, valid supply, bad source and mismatched geometry',period,len(db['features']),len(visible))
