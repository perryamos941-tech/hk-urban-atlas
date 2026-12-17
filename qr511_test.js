// Only integer layer selections and enumerated facility filters travel with a report.
'use strict'
const assert=require('node:assert/strict')
global.window=global
global.location={href:'https://perryamos941-tech.github.io/hk-urban-atlas/?secret#old'}
global.currentHK=()=>'2026-12-17'
global.radii=[500,1000,3000,5000]
global.ft={tagName:'SELECT',options:Array.from({length:63},(_,i)=>({value:'f511-'+(i+1)}))}
require('./share55.js')
const ctx={center:['天盛苑',22.448403,114.001168,'屋苑／地標','secret'],m:1000,
 mapFilters:{f:'f511-47'},selection:['全部','','',2030]}
const options={layout:'summary',page:0,time:'now',wide:false,qr:true,workMask:3,
 permits:true,cnp:true,eia:true,age510:'5',rail:true}
const d={metric:'4 筆',t:currentHK(),detail:[],records:[],extra511:{mask:192,rows:[{id:'A',dates:'2026-12-10',location:'secret'}]}}
function wire(o){
 const url=Share55.encode(ctx,o,d,false)
 assert(url.length<=460)
 const raw=Buffer.from(url.split('#atlas=')[1],'base64url').toString()
 assert(!raw.includes('secret'))
 return JSON.parse(raw)
}
for(const dev of [false,true])for(const age510 of ['all','5','10','1999']){
 for(const layer511 of [1,2,4,8,16,32,64,128,192,255,256,320,511,513,767,1023]){
  const link=wire({...options,dev,age510,layer511})
  assert.equal(link.s55[0],4)
  const decoded=Share55.decode(link)
  assert.deepEqual(decoded.mapFilters,ctx.mapFilters)
  assert.equal(decoded.o.layer511,layer511)
  assert.equal(decoded.o.age510,age510)
  assert.equal(decoded.o.workMask,3)
 }
}
const only={...options,dev:false,permits:false,cnp:false,eia:false,layer511:256}
assert.equal(Share55.decode(wire(only)).o.layer511,256)
const v=wire({...options,layer511:192})
for(const bad of [null,true,'1',-1,512,768,1024,1.5,[],{}]){
 assert.throws(()=>wire({...options,layer511:bad}))
 const a=v.s55.slice();a[18]=bad
 assert.throws(()=>Share55.decode({...v,s55:a}))
}
for(const [i,bad]of [[18,0],[17,'x'],[15,{f:'f511-64'}],[15,{f:'secret'}]]){
 const a=v.s55.slice();a[i]=bad
 assert.throws(()=>Share55.decode({...v,s55:a}))
}
assert.equal(Share55.decode(wire({...options,layer511:0})).o.layer511,0)
assert.notEqual(Share55.stamp(d),Share55.stamp({...d,extra511:{mask:192,rows:[]}}))
console.log('PASS report QR v4 facilities, land, slopes, historical dates, metadata and invalid masks')
