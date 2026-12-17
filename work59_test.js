'use strict'
const assert=require('node:assert/strict')
global.window={}
require('./work59.js')
const w=window.Work59
assert.equal(w.keys.length,18)
assert.equal(new Set(w.keys).size,18)
const row=(id,cat,title,kind='Excavation')=>({id,cat,title,kind})
const bit=id=>1<<w.keys.indexOf(id)
const water=bit('water'),drain=bit('drain'),urgent=1<<18
for(const text of ['Sewerage and Watermains Connection','DRAINAGE PIPE & WATER PIPE CONNECTION','DRAINAGE & WATER MAINS CONNECTION BY PD']){
 const r=row('a','utility',text)
 assert.equal(w.match(r,water),true)
 assert.equal(w.match(r,drain),true)
 assert.ok(w.tags(r).includes('utility'))
 assert.ok(w.label(r).includes('水管'))
 assert.equal(w.match(r,urgent|water),false)
 assert.equal(w.match({...r,kind:'Emergency'},urgent|water),true)
}
for(const t of ['PIPE LAYING','STORM WATER PIPE CONNECTION','WASTEWATER PIPE','RAIN WATER PIPE','SOME GAS PIPE','LAY SWD','PIPE & SEWER','SEWERAGE',''])assert.equal(w.match(row('a','pipe',t),water),false,t)
const s=[row('a','utility','DRAINAGE & WATER MAINS CONNECTION BY PD'),row('a','water','LAY FW PIPE'),row('b','drain','LAY SEWER'),row('c','road','DRAINAGE, UTILITIES & ROAD IMPROVEMENT')]
assert.equal(w.count(s).water,1)
assert.equal(w.count(s).drain,3)
assert.equal(w.count(s).utility,2)
assert.equal(new Set(s.filter(r=>w.match(r,water|drain)).map(r=>r.id)).size,3)
for(const id of w.keys)assert.ok(w.match(row(id,id,''),bit(id)))
assert.equal(w.match(row('z','unknown',''),bit('other')),true)
console.log('PASS per-section work types, mixed uses, emergency filter and unique permit counts')
