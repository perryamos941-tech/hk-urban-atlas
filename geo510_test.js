'use strict'
const assert=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path')
const plus=fs.readFileSync(path.join(__dirname,'site/plus.js'),'utf8')
global.grid04=require('node:vm').runInThisContext('('+plus.match(/function grid04[\s\S]*?\n}/)[0]+')')
global.window={}
require('./geo510.js')
const {decorate,measure,roads}=window.Geo510
const ctx={center:['天盛苑',22.448403,114.001168],m:1000}
const [,y,x]=ctx.center
const pt=(east,north)=>[x+east/102940,y+north/110740]
const point=p=>({type:'Point',coordinates:p})
const dig=(type,coordinates)=>({k:'permits',g:[{type,coordinates}]})
const ring=n=>[pt(-n,-n),pt(n,-n),pt(n,n),pt(-n,n),pt(-n,-n)]
const close=(actual,expected,tolerance=.2)=>assert.ok(Math.abs(actual-expected)<tolerance,actual+' != '+expected)
const arc=[pt(-2000,150),pt(2000,150)]
const n=measure(dig('LineString',arc),ctx)
assert.equal(n.where,'北約 150 米')
close(n.distance,150)
close(n.closest[0],x,0.00001)
assert.equal(measure(dig('MultiPolygon',[[ring(35)],[ring(50)]]),ctx).where,'位於申報範圍內')
close(measure(dig('Polygon',[ring(200),ring(80)]),ctx).distance,80)
assert.equal(measure(dig('MultiPoint',[pt(200,200),pt(-15,-15)]),ctx).direction,'西南')
assert.equal(measure(dig('MultiLineString',[arc,[pt(-10,45),pt(50,45)]]),ctx).direction,'北')
assert.equal(measure(dig('Point',[x,y]),ctx).where,'不足 10 米')
assert.equal(measure(dig('Point',[NaN,NaN]),ctx).where,'距離待核')
const road=(name,n,kind=3)=>[0,kind,0,0,name,[pt(-1200,n),pt(1200,n)]]
const net=[road('北道',153),road('南路',-150),road('北道',152),road('路軌',150,1)]
const near=roads(net)
assert.equal(near(pt(0,150)),'北道')
assert.equal(near(pt(0,0)),'')
assert.equal(roads([...net,road('新街',171)])(pt(0,150)),'')
assert.equal(roads([...net,road('新街',176)])(pt(0,150)),'北道')
assert.equal(roads(net),near)
const cnp={k:'cnp',g:[point([114.00356,22.443728])],sections:[{title:'新界元朗洪水橋市地段第4號的建築地盤'}]}
const early={geom510:[point(pt(0,-220))],start:'2025-01-01',end:'2026-12-20'}
const late={geom510:[{type:'LineString',coordinates:arc}],start:'2026-12-04',end:'2027-02-09'}
const obj={k:'permits',sections:[early,late],g:[point([x,y])]}
const before=JSON.stringify(obj.sections)
decorate([cnp,obj],ctx,net)
assert.equal(cnp.where,'東南約 580 米')
assert.equal(cnp.location,'洪水橋市地段第4號')
assert.equal(obj.nearSection,late)
assert.equal(obj.location,'近北道*')
assert.equal(obj.where,'北約 150 米')
assert.equal(JSON.stringify(obj.sections),before)
decorate([obj],{center:['另一位置',y+.002,x]},[])
assert.equal(obj.direction,'南')
assert.equal(obj.location,'')
assert.equal(JSON.stringify(obj.sections),before)
console.log('PASS Geo510 direction, nearest section vs earliest date, position, road ambiguity, holes and radius changes')

if(process.argv[2])verifyDistricts(process.argv[2])

function verifyDistricts(dir){
 // Choose six distinct landmarks per district. Independently compute metre
 // distances and closest positions from the published sections in HK1980.
 const python=String.raw`
import json, sys,random
from pathlib import Path
from functools import lru_cache
from pyproj import Transformer,Geod
from shapely.geometry import shape,Point
from shapely.ops import nearest_points,transform
from shapely.prepared import prep
from shapely.strtree import STRtree
def read(k): return json.loads((Path(sys.argv[1])/(k+'.json')).read_bytes())
@lru_cache(None)
def part(k): return dict(read(k)['items'])
geo=Geod(ellps='WGS84')
project=Transformer.from_crs(4326,2326,always_xy=True).transform
back=Transformer.from_crs(2326,4326,always_xy=True).transform
permits=read('permits')
date=max(permits['checked'],read('cnp')['checked'])[:10]
geoms=[];idx=[]
for i,r in enumerate(permits['groups']):
 if r['start']<=date<=r['end']:
  for g in part(r['part'])[r['key']]:
   geoms.append(transform(project,shape(g)));idx.append(i)
tree=STRtree(geoms)
places=read('landmarks')['places'];random.Random(321).shuffle(places)
centres=[];seen=set()
for district,boundary in read('zones')['zones'].items():
 area=prep(shape(boundary))
 count=0
 for name,y,x,*_ in places:
  if name in seen or not area.contains(Point(x,y)):continue
  if any(geo.inv(x,y,u,v)[2]<750 for _,v,u in centres):continue
  seen.add(name);centres.append([name,y,x]);count+=1
  if count==6:break
 assert count==6,district
cases=[]
for name,y,x in centres:
 pt=Point(project(x,y));results={}
 for j in sorted(tree.query(pt,predicate='dwithin',distance=1000)):
  g=geoms[j];i=idx[j];n=permits['groups'][i]['id'];d=pt.distance(g)
  if n not in results:results[n]=[[],1e9]
  data=results[n]
  if i not in data[0]:data[0].append(i)
  if d<data[1]:
   pos=nearest_points(pt,g)[1]
   data[1:]=[d,*back(pos.x,pos.y)]
 cases.append([[name,y,x],results])
print(json.dumps(cases))
`
 const cases=JSON.parse(require('node:child_process').execFileSync('python',['-c',python,dir],{maxBuffer:8*1024*1024}))
 assert.equal(cases.length,108)
 const read=n=>JSON.parse(fs.readFileSync(path.join(dir,n+'.json'),'utf8'))
 const groups=read('permits').groups,parts=new Map()
 let tested=0,named=0,slowest=0
 const section=i=>{
  const r=groups[i]
  if(!parts.has(r.part))parts.set(r.part,new Map(read(r.part).items))
  return {...r,geom510:parts.get(r.part).get(r.key)}
 }
 for(const [center,expected] of cases){
  const [,lat,lng]=center
  const net=new Map()
  for(let a=Math.floor((lng-1000/52000)*40);a<=Math.floor((lng+1000/52000)*40);a++)
   for(let b=Math.floor((lat-1000/80000)*40);b<=Math.floor((lat+1000/80000)*40);b++){
    const file='g40_'+a+'_'+b
    if(fs.existsSync(path.join(dir,file+'.json')))for(const line of read(file).lines)net.set(line[0],line)
   }
  const rows=Object.entries(expected).map(([id,[idx]])=>({k:'permits',id,sections:idx.map(section)}))
  const t=performance.now()
  decorate(rows,{center,m:1000},[...net.values()])
  slowest=Math.max(slowest,performance.now()-t)
  for(const r of rows){
   const [,d,x,y]=expected[r.id]
   close(r.distance,d,.5)
   close(r.closest[0],x,5e-6)
   close(r.closest[1],y,5e-6)
   assert.ok(r.closest&&r.nearSection&&(r.direction||r.distance<1))
   assert.ok(r.where&&!r.where.includes('待核'))
   tested++
   if(r.location)named++
  }
 }
 assert.ok(tested>0)
 console.log('PASS 108 landmarks in 18 districts, EPSG:2326,',tested,'centre/permit pairs,',named,'candidate street names, slowest ms',Math.ceil(slowest))
}
