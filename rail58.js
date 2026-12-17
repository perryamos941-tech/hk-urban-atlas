// Share only local matches. Distances refer to the same circle as the other
// map layers. Keep an alignment separate from the station symbols on it.
window.Rail58=(()=>{
 'use strict'
 const phases={study:'研究中',plan:'規劃及設計',approved:'已批准',build:'建設中'}
 const blank=status=>({status,items:[],missing:0,checked:'',stamp:''})
 const dict=x=>!!x&&typeof x==='object'&&!Array.isArray(x)
 const text=x=>typeof x==='string'?x.trim():''
 const validPoint=p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&
    p[0]>=113.5&&p[0]<=114.6&&p[1]>=22&&p[1]<=22.7
 const iso=s=>text(s)&&Number.isFinite(Date.parse(s))?s:''
 const byDistance=(a,b)=>a.distance-b.distance
 const nearest=r=>Math.min(r.distance??Infinity,r.stations[0]?.distance??Infinity)
 const station=name=>name.endsWith('站')?name:name+'站'
 const metres=m=>m<10?'不足 10 米':'約 '+Math.round(m/10)*10+' 米'
 const era=r=>r.year?r.year+' 年'+(r.milestone||'（目標年份）'):'年期待定'
 function matches(ctx,geo,news){
  const [,lat,lng]=ctx.center
  if(!dict(geo?.layers)||!dict(news?.rows)||!Object.keys(news.rows).length||
     !validPoint([lng,lat])||!Number.isFinite(ctx.m)||ctx.m<=0)return blank('unavailable')
  const rail=blank('ok')
  rail.checked=iso(news.checked);rail.stamp=iso(geo.stamp)
  const at=(type,coordinates)=>distance({g:[{type,coordinates}]},lat,lng)
  for(const [id,r] of Object.entries(news.rows)){
   // An open line can still have construction geometry in an older OSM extract.
   if(!Object.hasOwn(phases,r?.phase))continue
   const layer=geo.layers[id]
   if(!text(r.name)||(r.id&&r.id!==id)||!dict(layer)){rail.missing++;continue}
   const tracks=[],stations=[],seen=new Set()
   let located=false,min=Infinity
   for(const coords of Object.values(dict(layer.tracks)?layer.tracks:{})){
    if(!Array.isArray(coords)||coords.length<2||!coords.every(validPoint))continue
    const d=at('LineString',coords)
    if(!Number.isFinite(d))continue
    located=true
    if(d<=ctx.m){tracks.push(coords);min=Math.min(min,d)}
   }
   for(const item of Array.isArray(layer.points)?layer.points:[]){
    const p=item?.p,name=text(item?.n).replace(/站$/,'')
    if(!name||!validPoint(p))continue
    const key=name+'|'+p.join(',')
    if(seen.has(key))continue
    seen.add(key)
    const d=at('Point',p)
    if(!Number.isFinite(d))continue
    located=true
    if(d<=ctx.m)stations.push({name,p,distance:d})
   }
   if(!located)rail.missing++
   if(!tracks.length&&!stations.length)continue
   stations.sort(byDistance)
   rail.items.push({id,name:r.name,phase:r.phase,year:Number.isInteger(r.year)?r.year:null,
      milestone:text(r.milestone),source:/^https:\/\/www\.(?:hyd|info)\.gov\.hk\//.test(text(r.source))?text(r.source):'',
      tracks,stations,distance:tracks.length?min:null})
  }
  rail.items.sort((a,b)=>nearest(a)-nearest(b)||(a.id<b.id?-1:a.id>b.id?1:0))
  return rail
 }
 async function collect(ctx,o={}){
  if(o.dev===false||o.rail===false)return blank('off')
  let timer
  try{
   const pair=Promise.all([ctx.load('rail-osm'),ctx.load('rail-news')])
   const timeout=new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('rail timeout')),5000)})
   return matches(ctx,...await Promise.race([pair,timeout]))
  }catch{return blank('unavailable')}
  finally{clearTimeout(timer)}
 }
 function records(rail){
  const out=[],c='#b0274c'
  for(const r of rail.items){
   const id=r.id
   if(r.tracks.length)out.push({id,k:'railLine',name:r.name,c,distance:r.distance,
     sub:'參考走線 · '+phases[r.phase]+' · '+era(r),
     g:r.tracks.map(coordinates=>({type:'LineString',coordinates}))})
   for(const s of r.stations)out.push({id,k:'railStation',name:station(s.name),c,distance:s.distance,
     sub:r.name+' · 參考站位直線'+metres(s.distance),
     g:[{type:'Point',coordinates:s.p}]})
  }
  return out
 }
 function lines(rail){
  if(rail.status==='off')return []
  if(rail.status!=='ok')return ['鐵路資料暫未載入，未能核對範圍。']
  const {items,missing}=rail
  const gap=missing?'全港另有 '+missing+' 項位置待核。':''
  if(!items.length)return ['已定位的未來鐵路未見圈內站位或走線。'+gap]
  const first=items[0],near=items.flatMap(r=>r.stations).sort(byDistance)
  const head=items.length===1?first.name+' · '+phases[first.phase]+' · '+era(first):
   '未來鐵路 '+items.length+' 項 · '+items.slice(0,2).map(r=>r.name).join('、')+(items.length>2?'等':'')
  const track=Math.min(...items.map(r=>r.distance??Infinity))
  const notes=[]
  if(near.length)notes.push((near.length>1?near.length+' 個站位，最近':'')+station(near[0].name)+metres(near[0].distance))
  if(Number.isFinite(track))notes.push('走線最近'+metres(track))
  return [head,notes.join(' · '),'站位及走線為示意，按直線量度。'+gap]
 }
 return {collect,records,lines,station,metres,era}
})()
