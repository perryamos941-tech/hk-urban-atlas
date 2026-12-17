// Wire compatibility and cross-tab sharing without a browser or network.
'use strict'
const assert=require('node:assert/strict')
Object.assign(globalThis,{
 window:{},radii:[250,500,1000,2000,3000,5000,10000],currentHK:()=>'2026-12-19',
 location:{href:'https://perryamos941-tech.github.io/hk-urban-atlas/?private=NEVER_EXPORT#old'},
 keys:['bd','ha','ho'],base:{zones:{元朗區:1}}
})
require('./share55.js')
const {encode,decode,stamp}=window.Share55
const ctx={center:['天盛苑',22.448403,114.001168,'屋苑／地標','NEVER_EXPORT'],m:1000,
 selection:['房屋','','until',2030],mapFilters:{l:['bd','ho'],z:'元朗區'},privateNote:'NEVER_EXPORT'}
const opt={layout:'summary',wide:false,qr:true,permits:true,cnp:true,eia:true,units:true,fac:true,
 timeline:true,rail:true,page:2,a:'2026-12-01',b:'2027-01-01',workMask:3}
const d={metric:'50 筆許可 · 環評另列 1 筆',t:'2026-12-17',legend:[],stats:[],detail:[],
 records:[{name:'1324517',tags:['water','drain'],sections:[{start:'2024-09-12',end:'2027-07-24'}]}]}
let max=0
function wire(context,options,latest=false){
 const url=encode(context,options,d,latest)
 assert(!url.includes('NEVER_EXPORT')&&url.length<=460)
 max=Math.max(max,url.length)
 const plain=Buffer.from(url.split('#atlas=')[1],'base64url').toString()
 assert(!plain.includes('NEVER_EXPORT'))
 return JSON.parse(plain)
}
const modes=['now','7','30','90','end','custom','start7','start30','start90','start0','active']
for(const dev of [false,true])for(const latest of [false,true])for(const m of radii){
 for(const workMask of [0,1,2,3,2**17,2**18,2**18+1,2**19-1])for(const time of modes){
  const v=wire({...ctx,m},{...opt,dev,time,workMask},latest),saved=decode(v)
  assert.equal(v.r,m)
  assert.equal(v.s55[6],modes.indexOf(time))
  assert.equal(saved.dev,dev)
  assert.equal(saved.day,latest?currentHK():d.t)
  assert.equal(saved.page,latest?0:opt.page)
  assert.equal(saved.o.time,time==='custom'&&latest?'now':time)
  assert.equal(saved.o.workMask,workMask)
  assert.deepEqual(saved.selection,ctx.selection)
  assert.deepEqual(saved.mapFilters,ctx.mapFilters)
  assert.equal(saved.o.a,time==='custom'?opt.a:undefined)
  assert.equal(saved.o.b,time==='custom'?opt.b:undefined)
 }
}
const legacy={a:ctx.center.slice(0,3),r:1000,s55:[1,0,0,0,191,1,0,d.t,'','',0,51,'legacy',3]}
assert.equal(decode(legacy).o.workMask,0)
assert.equal(decode(legacy).page,1)
assert.deepEqual(decode(legacy).selection,[])
const bare=wire({center:ctx.center,m:500},{...opt,workMask:undefined,dev:false,time:'7'})
assert.equal(bare.s55[0],1)
assert.equal(bare.s55.length,14)
assert.equal(decode(bare).o.time,'7')
const v=wire(ctx,{...opt,dev:false,time:'start7'})
assert.equal(v.s55.length,17)
function invalid(a){assert.throws(()=>decode({...v,s55:a}),/分享設定無效/)}
for(const mask of [null,-1,2.5,2**19,'3',true,[],{}]){
 assert.throws(()=>wire(ctx,{...opt,workMask:mask}))
 invalid(v.s55.slice(0,16).concat([mask]))
}
for(const [index,value] of [[0,3],[6,11],[7,'2026-02-30'],[14,['unknown']],[15,{note:'unsafe'}],[15,{l:['bogus']}] ]){
 const a=v.s55.slice();a[index]=value;invalid(a)
}
invalid(v.s55.slice(0,-1))
invalid(v.s55.concat(0))
invalid(legacy.s55.concat(1))
invalid(legacy.s55.map((value,i)=>i===6?6:value))
assert.equal(stamp(d),stamp({...d,generatedAt:'later',generatedHK:'later'}))
assert.notEqual(stamp(d),stamp({...d,workMask:3}))
assert.notEqual(stamp(d),stamp({...d,records:[{...d.records[0],tags:['drain']}]}))
console.log('PASS v1/v2 masks, tab selections, time semantics, privacy and malformed fields. Longest test URL',max)
