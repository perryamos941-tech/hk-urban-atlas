"""Replay public discovery inputs without producing any case-location dataset."""
from pathlib import Path
import subprocess, sys

probe=r"""
const assert=require('node:assert/strict'), path=require('node:path'), fs=require('node:fs')
global.window=global
for(const name of ['names54','clues57'])require(path.resolve(process.argv[1],name+'.js'))
const read=name=>JSON.parse(fs.readFileSync(path.join(process.argv[2],name+'.json'),'utf8'))
const covered=entry=>!['unknown','ambiguous'].includes(entry.kind)
const mapped=entry=>['name','place','estate'].includes(entry.kind)
const total=(rows,test)=>rows.filter(test).length
const lot={status:'single',keys:['DD 3 LOT 99'],aliases:['DD 3 LOT 99','丈量約份第3約地段第99號'],count:1}
async function adversarial(){
 assert.equal(Clues57.current(),null)
 const ring=(x,y,d)=>[[x,y],[x+d,y],[x+d,y+d],[x,y+d],[x,y]]
 const zones={山地區:{type:'Polygon',coordinates:[ring(0,0,6),ring(3,3,1)]},
              平地區:{type:'Polygon',coordinates:[ring(5,5,6)]}}
 const names={places:[['小村',1,1,'地名'],['小村',8,8,'地名'],['小村',5.5,5.5,'地名'],
  ['小里',1,2,'地名'],['小里',2,1,'地名'],['山地',2,1,'地名'],['小嶺',3.5,3.5,'地名'],
  ['海灣',2,1,'道路'],['海灣',2,Infinity,'地名'],['大角',4,4,'地名']]}
 const als={places:[['紅花園',1,2],['黃花園',1,3],['黃花園',10,9],['綠花園',8,8]]}
 const r=(id,s,d='山地區')=>[id,s,[],d]
 const items=[r('a','新界山地區小村丈量約份第2約'),r('b','小村丈量約份第6約','平地區'),r('c','小里丈量約份'),
  r('d','山地丈量約份'),r('e','小嶺丈量約份'),r('f','海灣丈量約份'),r('g','小村路丈量約份'),
  r('h','新界山地大角第１Ｅ區３號地盤'),r('i','小村丈量約份','待核實'),
  r('j','田路１０號紅花園商場地下'),r('k','田路1號紅花園南翼'),r('l','田路9號黃花園'),
  r('m','田路6號綠花園'),r('n','小村丈量約份'),r('o',''),r('p',''),r('q',''),r('s',''),r('t','')]
 const evidence={rows:{n:{lot},o:{lot:{...lot,status:'partial'}},p:{lot:{...lot,count:3}},
   q:{door:{status:'exact',keys:['門街5號'],aliases:['門街5號']}},s:{lot}}}
 const legacy=[{name:'小村',district:'山地區',lat:1,lng:1,rows:[items.at(-1)]}]
 const inputs=[items,legacy,zones,evidence,names,als],before=JSON.stringify(inputs)
 const index=await Clues57.build(...inputs)
 assert.equal(index,Clues57.current())
 assert.deepEqual([...index.byID.values()].map(x=>x.kind),
   ['place','place','ambiguous','unknown','unknown','unknown','unknown','place','unknown',
    'estate','unknown','ambiguous','unknown','lot','unknown','unknown','door','lot','name'])
 assert.equal(index.groups.length,4)
 assert.equal(index.groups[0].rows.length,2)
 assert.equal(index.groups.filter(g=>g.name==='小村').length,2)
 assert.equal(index.byID.get('j').label,'紅花園')
 assert.equal(JSON.stringify(inputs),before)
 await assert.rejects(Clues57.build([items[0],items[0]],[],zones,evidence,names,als))
 assert.equal(index,Clues57.current())
 items.at(-2).ev53={lot}
 const fallback=await Clues57.build(items,legacy,zones,undefined,null,null)
 assert(fallback.partial)
 assert.equal(fallback.byID.get('s').kind,'lot')
 assert.equal(fallback.byID.get('j').kind,'unknown')
 assert.equal(fallback.groups.length,1)
 const missing=await Clues57.build(items,legacy,zones,undefined,names,als,true)
 assert(missing.partial)
 assert.equal(missing.byID.get('s').kind,'unknown')
}
async function replay(){
 const items=read('planning').items,points=read('localities5').points,zones=read('start').zones
 const source=read('evidence53'),names=read('names'),landmarks=read('landmarks')
 const legacy=(await Names54.build(items,points,zones)).groups56()
 const old=JSON.stringify(legacy),before=JSON.stringify(items)
 const oldIDs=new Set(legacy.flatMap(g=>g.rows.map(r=>r[0])))
 let yielded=false
 setTimeout(()=>{yielded=true},0)
 const start=performance.now(),index=await Clues57.build(items,legacy,zones,source,names,landmarks)
 const duration=Math.round(performance.now()-start)
 assert(yielded&&!index.partial)
 assert.equal(index.byID.size,items.length)
 assert.equal(JSON.stringify(legacy),old)
 assert.equal(JSON.stringify(items),before)
 const locate=Names54.districts(zones),ids=new Set(),anchors=new Set()
 for(const g of index.groups){
  const key=JSON.stringify([g.district,g.name,g.lat,g.lng])
  assert(!anchors.has(key));anchors.add(key)
  assert.equal(locate(g.lat,g.lng),g.district)
  assert.equal(new Set(g.rows).size,g.rows.length)
  for(const r of g.rows){assert.equal(r[3],g.district);ids.add(r[0])}
 }
 const kind=r=>index.byID.get(r[0]).kind,hit=r=>covered(index.byID.get(r[0]))
 const ref=r=>{const e=source.rows[r[0]];return ['single','multi'].includes(e?.lot?.status)||e?.door?.status==='exact'}
 for(const [i,r] of items.entries()){
  assert.equal(r,index.rows[i])
  const entry=index.byID.get(r[0])
  assert.deepEqual(Object.keys(entry).sort(),['kind','label'])
  assert.equal(ids.has(r[0]),mapped(entry))
  assert.equal(kind(r)==='name',oldIDs.has(r[0]))
  assert.equal(['lot','door'].includes(kind(r)),!oldIDs.has(r[0])&&ref(r))
  if(r[3]==='待核實')assert(['unknown','lot'].includes(kind(r)))
 }
 const core=items.filter(r=>r[2].some(t=>['安老','住宅','學校','醫療','商場'].includes(t))&&!['expired','withdraw','no'].includes(r[4].at(-1)[2]))
 const care=core.filter(r=>r[2].includes('安老'))
 const counts=[oldIDs.size,total(items,r=>oldIDs.has(r[0])||ref(r)),total(items,hit),total(core,hit),total(care,hit),
  total(items,r=>kind(r)==='ambiguous'),total(items,r=>hit(r)&&r[3]==='待核實')]
 if(process.argv.includes('--baseline')){
  assert.deepEqual(counts,[3544,3898,5238,639,37,11,4])
  assert.equal(index.byID.get('A/TP/703').kind,'ambiguous')
  for(const id of ['A/YL/263','Y/YL/19'])assert.equal(index.byID.get(id).kind,'name')
 }
 for(const r of items)r.ev53=source.rows[r[0]]
 const attached=await Clues57.build(items,legacy,zones,undefined,names,landmarks)
 assert.deepEqual(attached.byID,index.byID)
 assert.deepEqual(attached.groups,index.groups)
 console.log('PASS district-safe, text-only discovery, ambiguity, partial inputs, independent nearby index')
 console.log('legacy, with references, expanded, core, care, ambiguous, district pending',counts.join(' / '),
  'groups',index.groups.length,'time including yields',duration+'ms')
}
adversarial().then(replay).catch(e=>{console.error(e);process.exitCode=1})
"""
if __name__=='__main__':
    root=sys.argv[1] if len(sys.argv)>1 else 'dist'
    subprocess.run(['node','-e',probe,str(Path(__file__).resolve().parent),root,*sys.argv[2:]],check=True,timeout=60)
