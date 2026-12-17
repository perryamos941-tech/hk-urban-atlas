// Offline partition and shared-link invariants. Dates are Hong Kong calendar days.
const assert=require('node:assert/strict')
global.window=global
for(const file of ['snapshot58','share55'])require('./'+file+'.js')
for(const t of ['2026-12-17','2026-12-24','2026-12-25','2026-01-31','2028-02-22','2028-02-29']){
 const date=i=>new Date(Date.parse(t)+86400000*i).toISOString().slice(0,10)
 const make=n=>Array.from({length:n},(_,i)=>({order:date(i),k:i%2?'cnp':'permits'}))
 for(const n of [0,1,2,50,401]){
  const eia={k:'eia',order:'9999'}
  const s=Snapshot58.works([...make(n),eia],{x:t},{permits:true,time:'now'})
  assert.equal(s.total,n);assert.equal(s.eia,1)
  assert.equal(s.buckets.reduce((sum,b)=>sum+b.count,0),n)
  if(n)assert.equal(s.buckets[0].count,Math.min(8,n))
  assert(s.highlights.length<=2)
 }
 const end=Snapshot58.works(make(8),{x:t},{cnp:true,time:'end'})
 assert.equal(end.buckets.length,1)
 assert.equal(end.buckets[0].count,8)
}
const items=['2026-12-20','2026-12-22',...Array(11).fill('2026-12-31'),...Array(37).fill('2027-04-12')].map(order=>({order,k:'cnp'}))
const example=Snapshot58.works(items,{x:'2026-12-17'},{cnp:true,time:'now'})
assert.deepEqual(example.buckets.map(b=>b.count),[2,11,37])
const eia=Snapshot58.works([{order:'9999',k:'eia'}],{x:'2026-12-17'},{eia:true})
assert.equal(eia.total,0);assert.equal(eia.eia,1);assert.equal(eia.buckets.length,0)
const base={detail:[],records:[],rail:{status:'ok',items:[{id:'r',stations:[],phase:'plan',year:2030}]}}
const old=Share55.stamp(base)
base.rail.items[0].phase='build'
assert.notEqual(old,Share55.stamp(base))
const permit=(...tags)=>({k:'permits',tags,order:'2027-08-05'})
const rows=[permit('utility','water','drain','water'),permit('cable'),permit('cable'),permit('drain'),{k:'cnp',kind:'打樁',order:'2027-04-15'}]
const schema=window.Work59
window.Work59={keys:['water','drain','cable','utility'],names:{water:'水管',drain:'排水及污水',cable:'電纜',utility:'公用設施'}}
const summary=Snapshot58.works(rows,{x:'2026-12-17'},{permits:true,cnp:true,workMask:1})
assert.equal(summary.total,5)
assert.equal(summary.types.permits[0].id,'water')
assert.deepEqual(Object.fromEntries(summary.types.permits.map(t=>[t.id,t.count])),{water:1,drain:2,cable:2,utility:1})
assert.equal(summary.types.cnp[0].count,1)
assert.ok(Snapshot58.lines({summary},{layout:'summary'}).some(s=>s.includes('水管 1')))
const focused=Snapshot58.works([rows[4],rows[0]],{x:'2026-12-17'},{permits:true,cnp:true,workMask:1})
assert.deepEqual(focused.highlights,[rows[0]])
assert.equal(focused.total,2)
window.Work59=schema
console.log('PASS one image, independent EIA, inclusive dates, month/year rollover, rail changes')
