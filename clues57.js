// Runtime-only discovery. Coordinates belong to dictionary entries, never applications.
// The distance/nearby index stays separate. Lot and door identifiers remain text only.
window.Clues57=(()=>{
 'use strict'
 let active=null,version=0
 async function scan(rows,visit){
  let start=performance.now()
  for(let i=0;i<rows.length;i++){
   visit(rows[i])
   if((i&127)===127&&(performance.now()-start>6||(i&8191)===8191)){
    await new Promise(done=>setTimeout(done,0))
    start=performance.now()
   }
  }
 }
 const compact=s=>s.normalize('NFKC').replace(/\s+/g,'')
 // Look for a complete locality between the administrative prefix and a
 // survey district or numbered site. A substring (e.g. part of a road) is unsafe.
 function locality(address,area,excluded){
  const d=area.replace(/區$/,'')
  let place=address.replace(/^(新界|九龍|香港島|香港)/,'')
  if(d.length>=2&&place.startsWith(d))place=place.slice(d.length).replace(/^區/,'')
  const n=place.match(/^([\u3400-\u9fff]{2,10})(?:丈量約份|第\d+[A-Z]?區\d+號地盤)/u)?.[1]
  return n&&!excluded.has(n)?n:''
 }
 // Longest full estate name after a street number. Resolve before checking
 // district or uniqueness, so ambiguous names never fall back to shorter ones.
 function estate(address,table){
  const part=address.match(/\d+號([\u3400-\u9fff]{3,})/u)?.[1]
  if(!part)return ''
  for(let i=Math.min(part.length,table.max);i>=3;i--){
   if(i<part.length&&!/^(第|商場|地下|地庫|平台|低層|高層|[一二三四五六七八九十]+樓)/.test(part.slice(i)))continue
   const name=part.slice(0,i)
   if(table.words.has(name))return name
  }
  return ''
 }
 async function directory(source,onlyPlaces){
  const words=new Map()
  let max=0
  await scan(Array.isArray(source?.places)?source.places:[],r=>{
   if(!Array.isArray(r)||onlyPlaces&&r[3]!=='地名'||typeof r[0]!=='string')return
   const key=compact(r[0])
   if(!key||!Number.isFinite(r[1])||!Number.isFinite(r[2]))return
   if(!words.has(key))words.set(key,[])
   words.get(key).push(r)
   max=Math.max(max,key.length)
  })
  return {words,max}
 }
 // The packaged evidence has already been restricted to fingerprints of
 // current decisions. Do not upgrade a partial alias or incomplete key list.
 function reference(entry,districtKnown){
  const lot=entry?.lot,door=entry?.door
  const valid=a=>Array.isArray(a?.keys)&&Array.isArray(a.aliases)&&a.keys.length&&
   a.keys.every(k=>typeof k==='string'&&k.trim())&&new Set(a.keys).size===a.keys.length
  if(['single','multi'].includes(lot?.status)&&valid(lot)&&lot.count===lot.keys.length&&
   (lot.status==='single')===(lot.count===1)&&lot.aliases.length===2*lot.count&&
   lot.keys.every((k,i)=>k===lot.aliases[i*2]))return {kind:'lot',label:lot.keys.join('、')}
  if(districtKnown&&door?.status==='exact'&&valid(door)&&door.keys.length===1&&
   door.keys[0]===door.aliases[0]&&door.keys[0].endsWith('號'))return {kind:'door',label:door.keys[0]}
  return null
 }
 async function build(items,existingGroups56,zones,evidence,places,landmarks,evidenceMissing=false){
  const revision=++version
  const noRefs=evidenceMissing||evidence!==undefined&&!evidence?.rows
  const groups=[],rows=items.slice(),byID=new Map(),byName=new Map(),anchors=new Map()
  const key=(area,name,y,x)=>JSON.stringify([area,name,y,x])
  const locate=window.Names54.districts(zones)
  const excluded=new Set(Object.keys(zones).flatMap(d=>[d,d.replace(/區$/,'')]))
  const short=await directory(places,true),estates=await directory(landmarks,false)
  // Keep the old lookup intact. Add to a copy only when the two OSM
  // dictionaries identify exactly the same name, district and position.
  for(const g of existingGroups56){
   const group={...g,kind:'name',rows:g.rows.slice()}
   groups.push(group)
   anchors.set(key(g.district,g.name,g.lat,g.lng),group)
   for(const r of g.rows){
    if(!byName.has(r[0]))byName.set(r[0],[])
    byName.get(r[0]).push(g.name)
   }
  }
  const areas=new Map()
  function inArea(record,district){
   if(!areas.has(record))areas.set(record,locate(record[1],record[2]))
   return areas.get(record)===district
  }
  function resolve(row){
   const [id,raw,,district]=row
   const names=byName.get(id)
   if(names)return {kind:'name',label:names.join('、')}
   const known=Object.hasOwn(zones,district)
   const ref=!noRefs&&reference(evidence===undefined?row.ev53:evidence.rows[id],known)
   if(ref)return ref
   if(typeof raw!=='string'||!known)return null
   const address=compact(raw)
   const place=locality(address,district,excluded)
   const building=estate(address,estates)
   // A locality must be unique within the district. Require a unique estate
   // in the entire address directory and independently confirm its district.
   const options=(short.words.get(place)||[]).filter(r=>inArea(r,district))
   const buildings=estates.words.get(building)||[]
   if(options.length>1||buildings.length>1||options.length&&buildings.length){
    return {kind:'ambiguous',label:[place,building].filter(Boolean).join('、')}
   }
   const entry=options[0]||buildings[0]
   if(!entry||!inArea(entry,district))return null
   const kind=options.length?'place':'estate',label=options.length?place:building
   const anchor=key(district,label,entry[1],entry[2])
   if(!anchors.has(anchor)){
    const group={name:label,lat:entry[1],lng:entry[2],district,kind,rows:[]}
    anchors.set(anchor,group)
    groups.push(group)
   }
   anchors.get(anchor).rows.push(row)
   return {kind,label}
  }
  await scan(rows,r=>{
   if(!r[0]||byID.has(r[0]))throw Error('Planning identifiers must be unique')
   byID.set(r[0],resolve(r)||{kind:'unknown',label:''})
  })
  const result={groups,rows,byID,partial:!!noRefs||!short.words.size||!estates.words.size}
  if(revision===version)active=result
  return result
 }
 return {build,current:()=>active}
})()
