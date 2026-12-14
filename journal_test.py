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
