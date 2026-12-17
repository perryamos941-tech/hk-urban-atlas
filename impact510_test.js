// The report, QR recipient and EIA filter use one Hong Kong reference day.
'use strict'
const assert=require('node:assert/strict')
global.window=global
global.location={href:'https://example.com/atlas/?private'}
global.radii=[500,1000]
global.currentHK=()=>'2027-01-01'
require('./share55.js')
require('./snapshot58.js')
const t='2026-12-17',period={x:t},o={time:'now',permits:true,cnp:true,eia:true,asOf:t}
const c={center:['天盛苑',22.448403,114.001168,'屋苑／地標'],m:1000}
function noise(id,distance,kind,order,start=t){return {id,k:'cnp',distance,kind,order,displaySection:{start,end:order}}}
const works=rows=>Snapshot58.works(rows,period,o)
const ordinary=noise('A',660,'一般建築工程','2026-12-20')
const cable={...noise('B',180,'電纜及管道','2026-12-31'),k:'permits'}
const piled=noise('C',580,'撞擊式打樁工程','2027-06-15')
const future=noise('D',190,'一般建築工程','2027-02-11','2026-12-18')
const long=noise('E',420,'一般建築工程','2029-05-20')
const rows=[ordinary,cable,future,piled,long]
const ref=rows.slice()
assert.deepEqual(works(rows).highlights,[piled,cable])
assert.deepEqual(rows,ref)
assert.deepEqual(works([ordinary,cable,long]).highlights,[cable,long])
assert.deepEqual(works([ordinary,cable,future,long]).highlights,[cable,future])
assert.deepEqual(Snapshot58.works(rows,period,{...o,workMask:4}).highlights,[cable])
const ending=noise('F',31,'撞擊式打樁工程','2026-12-24')
assert.deepEqual(Snapshot58.works([ordinary,ending],period,{...o,time:'end'}).highlights,[ordinary,ending])
const historical={k:'eia',reg:'AEIAR-027/1999',id:'EIA-031/1999',regYear:1999,order:'9999'}
assert.equal(works([historical]).eiaLabel,'歷史環評 1（1999）')
assert.equal(works([ordinary,historical]).total,1)
for(const yr of [0,1999,2016,2017,2021,2022,2026,2027]){
 const r={reg:'AEIAR-027/'+yr}
 for(const age of ['5','10','all','2021']){
  assert.equal(Share55.includeEIA(r,age,t),age==='all'||(age==='2021'?yr===2021:yr<=2026&&yr>2026-Number(age)))
 }
}
const d={metric:'2 筆',records:[],detail:[],t}
for(const dev of [false,true])for(const age510 of ['all','5','10','1999']){
 const a={...o,dev,age510,layout:'summary',page:0,wide:false,qr:true,workMask:4}
 const v=JSON.parse(Buffer.from(Share55.encode(c,a,d,false).split('=')[1],'base64url'))
 assert.equal(v.s55[0],age510==='all'?2:3)
 assert.equal(Share55.decode(v).o.age510,age510)
 if(age510==='all')continue
 for(const bad of [false,{},null,'99',10,'<script>','5 ','all']){
  v.s55[17]=bad
  assert.throws(()=>Share55.decode(v))
 }
}
console.log('PASS excavation/nuisance priorities, dates, selected work, historical records, 5/10 year windows and v3 controls')
