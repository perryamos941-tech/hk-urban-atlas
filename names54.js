// Runtime-only name lookup. A distance belongs to a locality or road, never a site.
// Keep the OSM dictionary separate from planning decisions, including offline.
window.Names54=(()=>{
 'use strict'
 const rad=Math.PI/180,R=6371000
 function distance(y,x,a,b){
  const h=Math.sin((a-y)*rad/2)**2+Math.cos(y*rad)*Math.cos(a*rad)*Math.sin((b-x)*rad/2)**2
  return 2*R*Math.asin(Math.sqrt(Math.min(1,h)))
 }
 function inside(x,y,ring){
  let hit=false,[a,b]=ring[ring.length-1]
  for(const [c,d] of ring){
   if((b>y)!==(d>y)&&x<(c-a)*(y-b)/(d-b)+a)hit=!hit
   a=c;b=d
  }
  return hit
 }
 function districts(zones){
  const parts=[]
  for(const [name,g] of Object.entries(zones)){
   if(!['Polygon','MultiPolygon'].includes(g.type))throw Error('Unknown district geometry')
   for(const [outer,...holes] of g.type==='Polygon'?[g.coordinates]:g.coordinates){
    let w=Infinity,s=Infinity,e=-Infinity,n=-Infinity
    for(const [x,y] of outer){
     w=Math.min(w,x);e=Math.max(e,x);s=Math.min(s,y);n=Math.max(n,y)
    }
    parts.push({name,w,s,e,n,outer,holes})
   }
  }
  return (y,x)=>{
   let match=null
   for(const p of parts){
    if(x<p.w||x>p.e||y<p.s||y>p.n)continue
    if(!inside(x,y,p.outer)||p.holes.some(h=>inside(x,y,h)))continue
    if(match&&match!==p.name)return null
    match=p.name
   }
   return match
  }
 }
 // Return copies of the result lists. Consumers may sort without altering the index.
 function lookup(groups){
  groups.sort((a,b)=>a.y-b.y)
  function around(y,x,m=1000){
   if(![y,x,m].every(Number.isFinite)||m<0||Math.abs(y)>90||Math.abs(x)>180)return []
   const span=m/(R*rad)+1e-10
   let lo=0,hi=groups.length
   while(lo<hi){
    const i=(lo+hi)>>>1
    if(groups[i].y<y-span)lo=i+1
    else hi=i
   }
   const results=[]
   for(let j=lo;j<groups.length&&groups[j].y<=y+span;j++){
    const g=groups[j],d=distance(y,x,g.y,g.x)
    if(d<=m)results.push({name:g.name,distance:d,rows:g.rows.slice()})
   }
   return results.sort((a,b)=>a.distance-b.distance||(a.name<b.name?-1:a.name>b.name?1:0))
  }
  // These coordinates belong only to the dictionary entry. Do not attach
  // them to an application, which can occur under several different names.
  function groups56(){
   return groups.map(g=>({name:g.name,lat:g.y,lng:g.x,district:g.area,rows:g.rows.slice()}))
  }
  return {around,groups56}
 }
 async function chunks(rows,visit){
  let start=performance.now()
  for(let i=0;i<rows.length;i++){
   visit(rows[i])
   if((i&127)===127&&(performance.now()-start>5||(i&4095)===4095)){
    await new Promise(ok=>setTimeout(ok,0))
    start=performance.now()
   }
  }
 }
 async function build(items,points,zones){
  const root=new Map(),byName=new Map(),district=districts(zones)
  await chunks(Object.keys(points),name=>{
   if(!name)return
   let node=root
   for(let i=0;i<name.length;i++){
    const c=name[i]
    if(!node.has(c))node.set(c,new Map())
    node=node.get(c)
   }
   node.set('',name)
  })
  await chunks(items,row=>{
   const [id,address,,area]=row
   if(!area||area==='待核實'||!id||!address)return
   const s=address.replace(/\s+/g,'')
   for(let i=0;i<s.length;){
    let node=root,name=''
    for(let j=i;j<s.length;j++){
     node=node.get(s[j])
     if(!node)break
     if(node.has(''))name=node.get('')
    }
    // Resolve the longest full token before filtering by district or radius.
    // Otherwise a far-away long name can spuriously match a nearby short one.
    if(!name){i++;continue}
    i+=name.length
    if(!byName.has(name)){
     const [y,x]=points[name]
     const area=Number.isFinite(y)&&Number.isFinite(x)?district(y,x):null
     byName.set(name,{name,y,x,area,rows:new Map()})
    }
    const group=byName.get(name)
    if(group.area===area&&!group.rows.has(id))group.rows.set(id,row)
   }
  })
  const groups=[]
  for(const g of byName.values())if(g.rows.size)groups.push({name:g.name,y:g.y,x:g.x,area:g.area,rows:[...g.rows.values()]})
  return lookup(groups)
 }
 return {build,districts}
})()
