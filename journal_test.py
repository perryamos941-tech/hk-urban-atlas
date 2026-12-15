from journal import *
s='2026-12-15T01:00:00+08:00'
a=dict(pid='p1',origin='ho',category='ho',phase='plan',title='A',label='x',g=[],period='2027-28')
def test(rows,states={}):return merge([a],rows,{},states,s,['ho'])
assert test([a])[1]==[]
assert test([])[0][0]['phase']=='stale'
assert test([],{'p1':'done'})[1][0][2]=='done'
b=dict(a,pid='p2',title='B',phase='build',period='2028-29',facilities={'學校':[]})
out,ev=test([b])
assert out[0]['pid']=='p1' and {x[2] for x in ev}=={'start','delay','facility','rename'}
assert not merge(out,[b],{},{},s,['ho'])[1]
assert test([a,dict(a,pid='p3')])[1][0][2]=='new'
assert test([dict(a,period='2026-27')])[1][0][2]=='early'
assert not merge([a],[],{},{},s,[])[0]
print('Journal tests OK')

# Replay each live Development Bureau site independently, with all its neighbours
# present. No names, fixture-specific IDs, counts or administrative areas required.
def de_replay(snapshot):
 rows=[r for r in snapshot['records'] if r['origin']=='de' and r['phase']=='plan']
 if 'de' not in snapshot['meta']['policies']:return
 assert rows
 def incoming(r):
  assert len(r['g'])==1
  source_id=de_site_id(r['title'],r['g'][0])
  return dict(r,pid='p-'+sig(dump(['de',source_id]))[:24])
 def sync(old,new):
  return merge(old,[incoming(r) for r in reversed(new)],{},{},s,['de'])
 ids={r['pid'] for r in rows}
 restored,ev=sync(rows,rows)
 assert not ev and restored==rows[::-1]
 locations=collections.Counter(dump(r['g']) for r in rows)
 renames=0
 for i,r in enumerate(rows):
  changes_to_test=[
   (dict(label='詳細設計' if r['label']!='詳細設計' else '規劃階段'),{'progress'}),
   (dict(period='2032-33' if r.get('period')!='2032-33' else '2033-34'),{'date','early','delay'}),
  ]
  if de_english(r) and locations[dump(r['g'])]==1:
   changes_to_test.append((dict(title=r['title']+'（改名測試）'),{'rename'}))
   renames+=1
  for delta,kinds in changes_to_test:
   update=rows.copy();update[i]=dict(r,**delta)
   updated,events=sync(rows,update)
   assert {z['pid'] for z in updated}==ids and len(updated)==len(rows)
   assert len(events)==1 and events[0][1]==r['pid'] and events[0][2] in kinds
   assert updated[::-1]==update
   assert not sync(updated,update)[1]
 print('PASS DE public ID replay: stage',len(rows),'date',len(rows),'Chinese rename with unchanged English',renames)

 # No history or bookmarks may be reassigned on site splits or ambiguous matches.
 base=rows[0]
 other=dict(base,title='新名稱',aliases=['Another site'])
 def separate(old,new):
  out,events=sync(old,new)
  assert len(out)==len(old)+len(new) and {e[2] for e in events}=={'missing','new'}
 separate([base],[other])
 separate([base],[dict(base,title='甲'),dict(base,title='乙')])
 separate([dict(base,pid='x'),dict(base,pid='y')],[dict(base,title='丙')])
 separate([base],[dict(base,g=[dict(type='Point',coordinates=[114.4,22.5])])])
 # A captured ID remains stable through subsequent stage changes and a missed
 # snapshot. A second source at the same site cannot claim it.
 before,ev=sync([], [base])
 assert len(ev)==1 and ev[0][2]=='new'
 gap,ev=sync(before,[])
 assert gap[0]['phase']=='stale'
 back,ev=sync(gap,[dict(base,label='進行中')])
 assert back[0]['pid']==before[0]['pid'] and [e[2] for e in ev]==['progress']
 other=dict(base,pid='unrelated',origin='ho',category='ho')
 out,ev=merge([other],[incoming(base)],{},{},s,['ho','de'])
 assert {e[2] for e in ev}=={'new','missing'}
if __name__=='__main__':
 import sys
 de_replay(json.loads(Path(sys.argv[1] if len(sys.argv)>1 else 'site/projects.json').read_bytes()))
