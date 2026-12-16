"""Cross-check temporary browser lookup against a separate Python scan. No exports."""
from collections import defaultdict
from pathlib import Path
from hashlib import sha256
import json, re, subprocess, sys

from research53bc import zone_index,CORE,ENDED

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('dist')
def read(n):
 return json.loads((root/(n+'.json')).read_bytes())
points=read('localities5')['points']
items=read('planning')['items']
zones=read('zones')['zones']
assert zones==read('start')['zones']
assert len(zones)==18 and len(points)>1000
zone=zone_index(zones)
pattern=re.compile('|'.join(map(re.escape,sorted(points,key=lambda n:(-len(n),n)))))
districts=set()
used=defaultdict(set)
groups=defaultdict(list)
matching=set()
for i,(key,addr,uses,d,events,*_) in enumerate(items):
 for n in set(pattern.findall(re.sub(r'\s+','',addr))):
  if n not in used:
   lat,lon=points[n]
   used[n]=zone(lon,lat)
  if used[n]=={d}:
   groups[n].append(i)
   districts.add(d)
   matching.add(i)
assert districts==set(zones)
core={i for i,r in enumerate(items) if set(r[2])&CORE and r[4][-1][2] not in ENDED}
care={i for i in core if '安老'in items[i][2]}
pairs=sorted(groups.items())
digest=sha256(json.dumps(pairs,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

probe=r"""
const assert=require('node:assert/strict')
const fs=require('node:fs'), path=require('node:path'),crypto=require('node:crypto')
global.window=global
require(path.resolve(process.argv[1]))
const read=n=>JSON.parse(fs.readFileSync(path.join(process.argv[2],n+'.json'),'utf8'))
const rect=(x,y,w,h)=>[[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]]
async function synthetic(){
 const zones={
  A:{type:'Polygon',coordinates:[rect(0,0,4,4),rect(2,2,1,1)]},
  B:{type:'MultiPolygon',coordinates:[[rect(3,3,1,2)],[rect(5,5,1,1)]]}
 }
 const points={小河村:[1,1],小河村路:[5.5,5.5],白山道:[1,1.005],石山道:[1,1.02],林中街:[2.5,2.5],山角路:[3.5,3.5]}
 const items=[
  ['a','小 河 村、小河村、白山道',[],'A'],
  ['b','小河村路',[],'A'],['c','小河村路',[],'B'],
  ['d','石山道',[],'A'],['e','林中街',[],'A'],['f','山角路',[],'B'],
  ['g','小河村',[],'待核實'],['a','小河村',[],'A']
 ]
 const hold=JSON.stringify({zones,items,points})
 const index=await Names54.build(items,points,zones)
 const nearby=index.around(1,1)
 assert.deepEqual(nearby.map(r=>r.name),['小河村','白山道'])
 assert.equal(nearby[0].rows.length,1)
 assert.equal(nearby[0].rows[0],items[0])
 assert.equal(index.around(1,1,0).length,1)
 assert.equal(index.around(1,1,nearby[1].distance).length,2)
 assert.equal(index.around(1,1,nearby[1].distance-1).length,1)
 assert(nearby[1].distance>555&&nearby[1].distance<557)
 assert.deepEqual(index.around(5.5,5.5)[0].rows,[items[2]])
 for(const args of [[3.5,3.5],[2.5,2.5],[NaN,1],[1,1,-1],[1,1,Infinity]]){
  assert.deepEqual(index.around(...args),[])
 }
 nearby[0].rows.pop()
 assert.equal(index.around(1,1)[0].rows[0],items[0])
 assert.equal(JSON.stringify({zones,items,points}),hold)
}
async function run(){
 await synthetic()
 const items=read('planning').items,points=read('localities5').points,zones=read('start').zones
 const positions=new Map(items.map((r,i)=>[r,i]))
 const start=performance.now()
 let yielded=false
 setTimeout(()=>{yielded=true},0)
 const index=await Names54.build(items,points,zones)
 assert(yielded)
 const elapsed=performance.now()-start
 const all=index.around(...Object.values(points)[0],200000)
 const pairs=all.map(g=>{
  assert.deepEqual(Object.keys(g).sort(),['distance','name','rows'])
  return [g.name,g.rows.map(r=>positions.get(r))]
 }).sort((a,b)=>a[0]<b[0]?-1:1)
 const samples=[]
 for(const g of all){
  const p=points[g.name],start=performance.now()
  const hits=index.around(...p)
  samples.push(performance.now()-start)
  assert(hits.some(r=>r.name===g.name&&r.distance===0))
  assert(hits.every((r,i)=>r.distance<=1000&&(!i||r.distance>=hits[i-1].distance)))
 }
 const digest=crypto.createHash('sha256').update(JSON.stringify(pairs)).digest('hex')
 console.log(JSON.stringify({digest,buildMs:Math.round(elapsed),queryP95ms:samples.sort((a,b)=>a-b)[Math.floor(.95*samples.length)].toFixed(3)}))
}
run().catch(e=>{console.error(e.message);process.exitCode=1})
"""
result=json.loads(subprocess.check_output(['node','-e',probe,str(Path(__file__).with_name('names54.js')),str(root)],timeout=60))
assert digest==result['digest'],'locality membership differs from district-confirmed text scan'
print('PASS locality lookup + nested names, holes, ambiguous districts, ranges and references')
print('PASS',len(districts),'districts',len(groups),'groups',len(matching),'address matches',len(core&matching),'core',len(care&matching),'care')
print('Node timing including yields',result['buildMs'],'ms, lookup p95',result['queryP95ms'],'ms')
