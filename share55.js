// Keep the v1 field order. v2 shares both tab selections and appends a work filter.
// v3 adds a registration-year filter only when needed. v1/v2 decode as all years.
// v4 preserves the optional land/slope selections for both report tabs.
// Never serialize a UI model or free-text search.
window.Share55=(()=>{
 'use strict'
 const layouts=['all','map','analysis','summary']
 const times=['now','7','30','90','end','custom','start7','start30','start90','start0','active']
 const flags=['permits','cnp','eia','units','fac','timeline','rail','qr']
 const kinds=['分享位置','行政區','地名','屋苑／地標','建築','屋苑','工廠地標']
 const dates=['','1','3','5','10','known','unknown','7d','30d','90d','eta','land']
 const ids=['timing','precision','duration','days','eventType','from','to','epYear','epFrom','epTo','epHome']
 const ok=b=>{if(!b)throw Error('分享設定無效')}
 // Eighteen work types in Work59.keys order and one emergency-only flag.
 const validMask=n=>Number.isSafeInteger(n)&&n>=0&&n<2**19
 const layerOK=n=>Number.isSafeInteger(n)&&n>0&&n<1024&&(!(n&512)||(n&255)!==0)
 function date(t){
  return typeof t==='string'&&/^20\d\d-\d\d-\d\d$/.test(t)&&Number.isFinite(Date.parse(t))&&new Date(t).toISOString().slice(0,10)===t
 }
 // Store only enumerated public selection fields. Private watch/search filters are not shareable.
 function filters(){
  const out={}
  if(enabled.size!==keys.length)out.l=keys.filter(k=>enabled.has(k))
  if(phase.value!=='active')out.p=phase.value
  if(zone.value)out.z=zone.value
  if(scopeMode!=='all')out.f=scopeMode==='planning'?'*':ft.value
  for(const [i,k] of ids.entries()){
   const v=$(k).value
   if(!v||(k==='duration'&&v==='regular')||(['from','to'].includes(k)&&$('days').value!=='range')||
     (['epFrom','epTo'].includes(k)&&$('epYear').value!=='custom'))continue
   out[i]=v
  }
  return out
 }
 function checkMap(o){
  ok(o&&typeof o==='object'&&!Array.isArray(o))
  for(const [k,v] of Object.entries(o)){
   if(k==='l'){ok(Array.isArray(v)&&v.length<=keys.length&&v.every(e=>keys.includes(e)));continue}
   ok(typeof v==='string'&&v.length<=48)
   if(k==='z'){ok(Object.hasOwn(base.zones,v));continue}
   if(k==='f'&&v==='*')continue
   ok(k==='f'||k==='p'||(/^(?:[0-9]|10)$/.test(k)))
   const id=k==='p'?'phase':k==='f'?'ft':ids[Number(k)],el=k==='p'?phase:k==='f'?ft:$(id)
   if(el.tagName==='SELECT')ok(Array.from(el.options).some(e=>e.value===v)&&v!=='last')
   else ok(el.type==='date'?date(v):/^(?:20\d\d|2100)$/.test(v))
  }
 }
 function apply(o){
  if(o.l)enabled=new Set(o.l)
  if(o.p)phase.value=o.p
  if(o.z){zone.value=o.z;boundary()}
  if(o.f!==undefined){scopeMode=o.f==='*'?'planning':'amenity';ft.value=o.f==='*'?'':o.f}
  for(const [i,k] of ids.entries())if(o[i]!==undefined)$(k).value=o[i]
  $('dates').hidden=$('days').value!=='range'
  $('yearRange').hidden=$('epYear').value!=='custom'
 }
 function stamp(d){
  // Change notification, not an integrity check. Assets already pass the release hash check.
  const payload=[d.sources,d.legend,d.stats,d.detail.map(r=>[r.name,r.sub]),d.records.map(r=>[r.name,r.g])]
  if(d.rail&&d.rail.status!=='off')payload.push([d.rail.status,d.rail.missing,d.rail.items.map(r=>[r.id,r.phase,r.year,r.milestone,r.stations.map(s=>s.name)])])
  if(d.records.some(r=>r.sections?.length>1))payload.push(d.records.map(r=>r.sections?.map(s=>[s.start,s.end])))
  if(d.workMask)payload.push(d.workMask)
  if(d.records.some(r=>r.tags?.length))payload.push(d.records.map(r=>r.tags))
  if(d.extra511)payload.push([d.extra511.mask,d.extra511.stale,d.extra511.rows.map(r=>[r.source,r.id,r.dates,r.g,r.location,r.title,r.use,r.contract])])
  const s=JSON.stringify(payload)
  let h=2166136261
  for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619)
  return (h>>>0).toString(36)
 }
 // A registration year is not an approval date, a construction year or an expiry.
 const eiaYear=r=>Number(/\/(19\d{2}|20\d{2})$/.exec(r.reg||r.id||'')?.[1])||0
 const ageOK=v=>typeof v==='string'&&/^(?:5|10|19\d{2}|20\d{2})$/.test(v)
 function eiaScope(age,t){
  if(!age||age==='all')return '全部登記年份'
  const end=Number(t.slice(0,4))
  return age.length===4?age+' 年登記':'近 '+age+' 年（'+(end-Number(age)+1)+'–'+end+'）'
 }
 function includeEIA(r,age,t){
  if(!age||age==='all')return true
  const yr=eiaYear(r),end=Number(t.slice(0,4))
  return age.length===4?yr===Number(age):yr>0&&yr<=end&&yr>end-Number(age)
 }
 function encode(ctx,o,d,latest){
  const [n,y,x,k]=ctx.center,name=Array.from(n).slice(0,38).join('')
  const q=flags.reduce((v,k,i)=>v+(o[k]?1<<i:0),0)
  const time=times.indexOf(o.time??'now'),custom=time===5,dev=o.dev?1:0
  const selection=ctx.selection||[],mapFilters=ctx.mapFilters||{}
  const mask=o.workMask===undefined?0:o.workMask
  ok(time>=0&&validMask(mask))
  const extra=o.layer511===undefined?0:o.layer511,v4=extra!==0
  if(v4)ok(layerOK(extra))
  const v3=!!(o.eia&&o.age510&&o.age510!=='all')
  if(v3)ok(ageOK(o.age510))
  const v2=!!(v4||v3||mask||time>5||(dev?time:selection.length||Object.keys(mapFilters).length))
  const opts=[v4?4:v3?3:v2?2:1,dev,layouts.indexOf(o.layout),Number(o.wide),q,latest?0:o.page,time,
   d.t,custom?o.a:'',custom?o.b:'',Number(latest),parseInt(d.metric),d.signature||stamp(d),Math.max(0,kinds.indexOf(k))]
  if(dev||v2)opts.push(selection,mapFilters)
  if(v2)opts.push(mask)
  if(v4)opts.push(v3?o.age510:'all',extra)
  else if(v3)opts.push(o.age510)
  const bytes=new TextEncoder().encode(JSON.stringify({a:[name,y,x],r:ctx.m,s55:opts}))
  return location.href.split(/[?#]/)[0]+'#atlas='+btoa(String.fromCharCode(...bytes)).replaceAll('+','-').replaceAll('/','_')
 }
 function decode(v){
  const a=v.s55
  ok(!v.c&&!v.id&&Array.isArray(v.a)&&v.a.length===3&&radii.includes(v.r)&&Array.isArray(a))
  const [version,dev,layout,wide,q,page,time,t,x,y,latest,count,signature,kind]=a
  const v4=version===4,v3=version===3,v2=v3||v4||version===2,withFilters=dev||v2
  const layer511=v4?a[18]:0
  const selection=withFilters?a[14]:[],mapFilters=withFilters?a[15]:{},workMask=v2?a[16]:0
  const int=(n,up)=>Number.isSafeInteger(n)&&n>=0&&n<=up
  const year=ageOK(a[17])&&(q&4)
  ok(((version===1&&a.length===(dev?16:14))||(v2&&validMask(workMask)&&(v4?a.length===19&&layerOK(layer511)&&(year||a[17]==='all'):v3?a.length===18&&year:a.length===17)))&&
   [dev,wide,latest].every(n=>int(n,1))&&int(layout,layouts.length-1)&&int(q,255)&&
   int(page,100000)&&int(time,v2?times.length-1:5)&&int(count,1000000)&&int(kind,kinds.length-1)&&date(t)&&typeof signature==='string'&&/^[0-9a-z]{1,7}$/.test(signature))
  ok((dev||(q&7)||(layer511&256))&&(time===5?date(x)&&date(y)&&x<=y:x===''&&y===''))
  if(withFilters){
   ok(Array.isArray(selection)&&(selection.length===0||selection.length===4))
   if(selection.length){
    const [category,when,horizon,year]=selection
    ok(typeof category==='string'&&category.length<=12&&dates.includes(when)&&['','year','until'].includes(horizon)&&int(year,2100)&&year>=2000)
   }
   checkMap(mapFilters)
  }
  const o={age510:(v3||v4)?a[17]:'all',time:times[time],layout:layouts[layout],size:wide?'w':'p',workMask,layer511}
  flags.forEach((k,i)=>o[k]=!!(q&(1<<i)))
  if(time===5){o.a=x;o.b=y}
  if(latest&&time===5)o.time='now'
  return {dev:!!dev,latest:!!latest,day:latest?currentHK():t,original:t,count,signature,page:latest?0:page,o,kind:kinds[kind],selection,mapFilters,custom:time===5}
 }
 return {encode,decode,apply,filters,stamp,eiaYear,eiaScope,includeEIA}
})()
