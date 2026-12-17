// Presentation only. The source rows, dates, links, ordering and old QR
// signature inputs (name/sub/geometry) must survive a grouped report.
window.Dev510=(()=>{
 'use strict'
 const labels=new Map([[16,'城規會批准申請'],[53,'圖則獲批'],[54,'獲准施工'],[55,'已申報動工'],[56,'已獲佔用許可證']])
 const code=i=>'D'+String(i+1).padStart(2,'0')
 const clean=s=>String(s??'').replace(/\s+/gu,' ').trim()
 function title(r,original){
  if(r.origin!=='walk'||r.category!=='walk')return original
  // Match a specific HyD scheme and a complete contract number. Never
  // shorten unrelated lift works, arbitrary CE titles or partial matches.
  const m=/^(?:無障礙通道 · )?(HY\/\d{4}\/\d{2,}|CE \d+\/\d{4} \(HY\)) Provision of Universal Accessibility Facilities at Footbridges, Elevated Walkways and Subways (?:- )?Package \d+ (?:- *)?(Contract \d+|Investigation, Design and Construction)(?= \[in |$)/i.exec(clean(original))
  if(!m)return original
  const consultant=/^CE /i.test(m[1])
  if(consultant!==/^Investigation/i.test(m[2]))return original
  const scope=new Set(r.districts||[]).size>1?'（跨區）':''
  return '無障礙通道'+(consultant?'顧問合約':'改善')+scope+' · '+m[1]
 }
 function timing(r,subtitle){
  const forecasts=[]
  if(r.start)forecasts.push('預計動工 '+r.start)
  if(r.period)forecasts.push((r.origin==='de'||r.category==='de'?'預計供地 ':'預計落成 ')+r.period)
  if(r.schedule?.length)forecasts.push('預計啟用 '+r.schedule.join('、'))
  const range=forecasts.join(' · ')
  const dates=[]
  // A later drawing amendment may follow commencement. Never relabel
  // the newest event with an unrelated, more advanced overall phase.
  const events=(r.events||[]).filter(e=>Array.isArray(e)&&e[0])
   .map(([when,kind],i)=>({when:String(when),label:labels.get(Number(kind))||'進度紀錄',i}))
   .sort((a,b)=>b.when.localeCompare(a.when)||b.i-a.i)
  const status=clean(subtitle)
  if(events.length){
   const newest=events[0].when
   const earlier=events.filter(e=>e.when<newest).length
   const same=events.some(e=>e.when===newest&&status.startsWith(e.label))
   if(status&&!same&&!r.period)dates.push(status)
   for(const [i,e] of events.entries()){
    const text=e.when===newest&&status.startsWith(e.label)?status:e.label
    dates.push(e.when+' '+text+(i===0&&earlier?'（另有 '+earlier+' 筆較早紀錄）':''))
   }
  }else if(!r.period&&status)dates.push(status)
  dates.push(...forecasts)
  if(!range&&!events.length)dates.push('年期待定')
  return {dates,date:dates.join(' · '),range}
 }
 function decorate(records,ctx){
  const buckets=new Map()
  for(const [i,r] of records.entries()){
   const meta=ctx.rows[i]
   if(!meta)throw Error('發展紀錄與報告數目不符')
   const original=r.name||meta.title
   const item=r.dev510={sourceIndex:i,code:code(i),name:title(meta,original),
    ...timing(meta,r.sub),group:'',groupKey:''}
   // Only label exact same titles from the same building data source.
   // Titles may already be truncated. A group does not imply one site.
   if(meta.origin!=='bd'||meta.category!=='bd'||!original)continue
   const key=JSON.stringify([meta.publisher,clean(original)])
   if(!buckets.has(key))buckets.set(key,[])
   buckets.get(key).push(item)
  }
  for(const list of buckets.values())if(list.length>1){
   for(const [i,m] of list.entries()){
    m.groupKey=list[0].code
    m.group='同名紀錄 '+m.groupKey+' · '+(i+1)+'/'+list.length
   }
  }
  return records
 }
 // Keep every occurrence and stable D-code, even when the source rows
 // are not adjacent. Metadata is accessed by sourceIndex, not view index.
 function grouped(rows){
  const groups=new Map()
  for(const [i,r] of rows.entries()){
   const key=r.dev510?.groupKey||i
   if(!groups.has(key))groups.set(key,[])
   groups.get(key).push(r)
  }
  return [...groups.values()].flat()
 }
 return {decorate,grouped}
})()
