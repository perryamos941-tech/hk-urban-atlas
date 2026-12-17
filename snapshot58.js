// Single, date-pinned set of public records for PNG, captions and report rows.
window.Snapshot58=(()=>{
 'use strict'
 const iso=t=>new Date(t).toISOString().slice(0,10)
 const day=86400000
 function works(records,period,o){
  const all=records.filter(r=>r.k!=='eia'),total=all.length,eia=records.length-total
  const highlights=(total?all:records).slice(0,2)
  const result={total,eia,highlights,buckets:[],headline:'',note:''}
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
  const {buckets,headline}=d.summary
  return o.dev?[]:[headline,...(buckets.length>1?['到期分布　'+buckets.map(b=>b.label+' '+b.count+' 筆').join('  /  ')]:[])]
 }
 return {works,development,lines}
})()
