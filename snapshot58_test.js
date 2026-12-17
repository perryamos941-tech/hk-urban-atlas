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
console.log('PASS one image, independent EIA, inclusive dates, month/year rollover, rail changes')
