// Single, date-pinned set of public records for PNG, captions and report rows.
window.Snapshot58=(()=>{
 'use strict'
 const iso=t=>new Date(t).toISOString().slice(0,10)
 const day=86400000
 // A permit can have several sections and describe more than one trade.
 // The input has already been filtered by date and geometry and grouped
 // by source + permit ID. Never turn tag counts into additional permits.
 function categories(records,o){
  const schema=window.Work59,keys=schema?.keys||[]
  const result={permits:[],cnp:[]}
  for(const source of ['permits','cnp']){
   const byType=new Map()
   for(const r of records){
    if(r.k!==source)continue
    const title=r.kind||r.name?.split('　')[1]
    const ids=source==='permits'&&r.tags?.length?r.tags:title?[title]:[]
    for(const id of new Set(ids)){
     if(!byType.has(id)){
      const name=source==='permits'?schema?.names?.[id]||title||id:id
      byType.set(id,{id,name,count:0})
     }
     byType.get(id).count++
    }
   }
   const priority=({id})=>{
    if(source!=='permits')return 0
    const i=keys.indexOf(id)
    if(i!==-1&&(o.workMask&(1<<i)))return 2
    return ['water','cable','drain','gas','power'].includes(id)?1:0
   }
   result[source]=[...byType.values()].sort((a,b)=>priority(b)-priority(a)||b.count-a.count||keys.indexOf(a.id)-keys.indexOf(b.id))
  }
  return result
 }
 const list=rows=>rows.map(r=>r.name+' '+r.count).join('、')
 // Rank only the selected permits. The expiry histogram keeps its original order.
 function choose(rows,o,t){
  if(o.time==='end'||rows.length<2)return rows.slice(0,2)
  const distance=r=>Number.isFinite(r.distance)?r.distance:Infinity
  const byNear=(a,b)=>distance(a)-distance(b)||a.order.localeCompare(b.order)||String(a.id).localeCompare(String(b.id))
  const nearest=[...rows].sort(byNear)
  const pile=nearest.find(r=>r.k==='cnp'&&r.kind?.includes('撞擊式打樁'))
  const first=pile||nearest[0]
  // Do not spend both callouts on a single map position.
  const other=nearest.filter(r=>r!==first)
  const separate=other.filter(r=>{
   if(!first.closest||!r.closest)return true
   const [x,y]=first.closest,[u,v]=r.closest
   return Math.hypot((x-u)*103000,(y-v)*111000)>20
  })
  const rest=separate.length?separate:other
  const next=rest.filter(r=>r.displaySection?.start>t).sort((a,b)=>a.displaySection.start.localeCompare(b.displaySection.start)||byNear(a,b))
  const byEnd=(a,b)=>b.order.localeCompare(a.order)||byNear(a,b)
  const second=pile?rest[0]:next[0]||[...rest].sort(byEnd)[0]
  return [first,second]
 }
 function eiaLabel(records,o,t){
  const entries=records.filter(r=>r.k==='eia'),n=entries.length
  const years=entries.map(r=>r.regYear).filter(Boolean),age=o.age510||'all'
  const since=Number(t.slice(0,4))
  if(age!=='all')return (age.length===4?age+'年':'近'+age+'年')+'環評 '+n
  if(!n)return '環評另列 0'
  if(years.length!==n)return '環評 '+n+'（年份待核）'
  const lo=Math.min(...years),hi=Math.max(...years)
  const name=hi<=since-10?'歷史環評':hi<=since-5?'過往環評':lo>since-5?'近期環評':'環評'
  return name+' '+n+'（'+lo+(lo===hi?'':'–'+hi)+'）'
 }
 function works(records,period,o){
  const all=records.filter(r=>r.k!=='eia'),total=all.length,eia=records.length-total
  // With a selected trade, call out that trade rather than unrelated noise
  // permits. The expiry chart still includes both enabled permit sources.
  const focus=o.permits&&o.workMask?all.filter(r=>r.k==='permits'):total?all:records
  const highlights=choose(focus,o,o.asOf||period.x)
  const result={total,eia,highlights,buckets:[],headline:'',note:'',types:categories(records,o)}
  result.eiaLabel=eiaLabel(records,o,o.asOf||period.x)
  if(!total){
   result.headline=o.permits||o.cnp?'沒有符合日期的許可紀錄':'環評登記 '+eia+' 筆'
   result.note=eia?'環評包括歷史登記，沒有有效期篩選。':'此範圍未見符合條件的紀錄。'
   return result
  }
  const x=period.x,mark=Date.parse(x),end=iso(mark+7*day)
  // Preserve the original end-date filter (today to +7, both inclusive).
  // Skip zero-width bins when that window ends on the last day of a month.
  const next=new Date(end);next.setUTCDate(1);next.setUTCMonth(next.getUTCMonth()+1)
  const boundary=iso(+next-day)
  const label=s=>s.slice(0,4)===x.slice(0,4)?s.slice(5).replace('-','/'):s.replaceAll('-','/')
  const between=(a,b)=>label(a)+(a===b?'':'–'+label(b))
  const push=(name,lo,hi)=>result.buckets.push({label:name,count:all.filter(r=>r.order>=lo&&r.order<=hi).length})
  push(between(x,end),x,end)
  const middle=iso(mark+8*day)
  if(end<boundary)push(between(middle,boundary),middle,boundary)
  push(label(iso(+next))+' 起',iso(+next),'9999-12-31')
  result.headline=between(x,end)+' 到期 '+result.buckets[0].count+' 筆'
  if(o.time==='end')result.buckets.length=1
  result.note='按最早到期分段統計'+(eia?' · 環評另列 '+eia+' 筆':'')
  if(result.buckets.reduce((n,b)=>n+b.count,0)!==total)throw Error('日期分組不符')
  return result
 }
 function development(ctx,records,rail){
  const total=ctx.rows.length
  const selected=ctx.rows.map((r,i)=>({r,i})).filter(({r})=>r.period)
  selected.sort((a,b)=>String(a.r.period).localeCompare(String(b.r.period))||a.i-b.i)
  const highlights=selected.slice(0,2).map(({i})=>records[i])
  return {total,eia:0,buckets:[],highlights,headline:total+' 筆發展紀錄'+(rail.items.length?' · 未來鐵路另列 '+rail.items.length+' 項':''),note:''}
 }
 function lines(d,o){
  if(o.layout!=='summary')return []
  const {buckets,headline,types}=d.summary
  if(o.dev)return []
  const rows=[headline]
  if(types?.permits.length)rows.push('挖掘工種（同證可重疊）　'+list(types.permits))
  if(types?.cnp.length)rows.push('噪音類別　'+list(types.cnp))
  if(buckets.length>1)rows.push('到期分布　'+buckets.map(b=>b.label+' '+b.count+' 筆').join('  /  '))
  return rows
 }
 return {works,development,lines}
})()
