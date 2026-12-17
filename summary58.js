// The overview is one page regardless of the number of selected records.
// It uses the same matched records, dates and geometry as the full report.
window.Summary58=(()=>{
 'use strict'
 const ink='#0b3940',sea='#006f65',muted='#37585d',rail='#b0274c',white='#ffffff'
 const split=r=>r.name.split('　')
 const selected=(d,o)=>o.dev||o.permits||o.cnp?d.summary.total:d.summary.eia
 function metric(o,d){
  if(!o.dev&&!o.permits&&!o.cnp&&!o.eia&&d.extra511)return d.metric
  if(!o.dev&&o.permits&&o.workMask&&window.Work59){
   const title=Work59.text(o.workMask)
   return (title.length>6?'所選挖掘':title)+' '+d.records.filter(r=>r.k==='permits').length+' 張'
  }
  return selected(d,o)+(o.dev?' 筆發展紀錄':o.permits||o.cnp?' 筆許可紀錄':' 筆環評紀錄')
 }
 // At most two rows of excavation tags plus one noise row. Reserve their
 // space before drawing the map so the QR keeps its entire quiet zone.
 function typeBlock(o,d){
  const rows=[],types=d.summary?.types,step=o.wide?42:39
  if(!o.dev&&types){
   const {permits,cnp}=types
   if(permits.length){
    rows.push(['挖掘',permits.slice(0,3)])
    if(permits.length>3)rows.push([permits.length>6?'+'+(permits.length-6)+' 類':'',permits.slice(3,6)])
   }
   if(cnp.length)rows.push(['噪音',cnp.slice(0,2),cnp.length>2?'另有 '+(cnp.length-2)+' 類':''])
  }
  return {rows,step,height:rows.length?rows.length*step+18:0}
 }
 function labels({o,d,focus,name,spots,scores,free,busy,top,mw,mh,cx,cy,box,dot,line,text,setFont,c}){
  // Use the same nearest point on the actual shape as other layouts.
  // Omit a callout if both margins are too crowded, retaining its symbol.
  const pinned=[]
  function pin(r,title,subtitle=''){
   if(!scores.has(r)||!title)return
   const [x,y]=scores.get(r)
   if(pinned.some(([a,b])=>Math.hypot(x-a,y-b)<20))return
   const sign=x<cx?-1:1
   const height=subtitle?100:58
   setFont(30,720)
   const width=Math.min(mw*.29,Math.max(subtitle?266:0,Math.ceil(c.measureText(title).width)+37))
   for(const side of [sign,-sign])for(const delta of [0,-1,1,-2,2,-3,3]){
    const l=side<0?22:mw-width-22
    const t=Math.max(top+15,Math.min(y+delta*(height+15)-height/2,top+mh-height-15))
    const rect=[l-8,t-7,width+16,height+14]
    if(!free(rect,true))continue
    const end=side<0?l+width-6:l+6
    line(x,y,end,t+height/2,9,white);line(x,y,end,t+height/2,5,r.c)
    box(l,t,width,height,r.c,9);text(title,l+width/2,t+40,30,white,720,width-24,'center')
    if(subtitle)text(subtitle,l+width/2,t+80,29,white,660,width-24,'center',true)
    if(r.k==='cnp'){box(x-18,y-18,36,36,white,6);box(x-14,y-14,28,28,r.c,4)}
    else{dot(x,y,18,white);dot(x,y,14,r.c)}
    dot(x,y,6,white)
    busy.push(rect);pinned.push([x,y])
    return
   }
  }
  if(o.dev){
   const sites=spots.map(s=>s.rec).filter(r=>r.k==='railStation').sort((a,b)=>a.distance-b.distance)
   for(const r of sites.slice(0,2))pin(r,r.name)
  }
  for(const r of focus){
   if(o.dev){
    const rec=r.members?.[0]||r
    pin(rec,(rec.dev510?.name||rec.name).replace(/建造工程$/,''))
   }
   else if(r.k==='eia')pin(r,split(r)[0])
   else{
    const label=(r.kind||split(r)[1]||'工程').replace(/工程$/,'')
    pin(r,[r.code,label||'工程'].filter(Boolean).join('  '),r.where)
   }
  }
  const extra=spots.find(s=>s.rec.k==='extra511')
  if(extra){
   const r=extra.rec.record
   pin(extra.rec,r.code+' '+r.label,r.where)
  }
 }
 function body({ctx,o,d,focus,left,body:top,foot,span,text,box,line}){
  const s=d.summary,wide=o.wide,room=foot-top
  // Landscape QR sits at the bottom right. Reserve only the part of the
  // column alongside it so the headline retains the full width above it.
  const width=y=>wide&&o.qr&&y>foot-420?span-330:span
  function say(str,y,sz,c=ink,weight=670,full=true){
   if(str)text(str,left,y,sz,c,weight,width(y),'left',full)
  }
  function rule(y){line(left,y,left+width(y),y,2,'#cfe1db')}
  if(o.dev){
   const info=d.rail,items=info?.items||[],railText=info?Rail58.lines(info):[]
   const hasRail=items.length>0
   const rows=[]
   const add=(label,size,color=ink,bold=670,full=true)=>{
    if(label)rows.push({label,size,color,bold,full})
   }
   if(hasRail){
    const a=items[0]
    add('未來鐵路另列  '+items.length+' 項',34,rail,720)
    if(items.length===1){
     add(a.name,44,ink,760)
     add(railText[0].slice(a.name.length).replace(/^[ ·]+/,''),32)
    }else add(railText[0].replace(/^未來鐵路 .*? · /,''),38,ink,750,false)
    add(railText[1],33,rail,710)
   }else if(railText.length)add(railText[0],28,info.status==='ok'?muted:rail,560)
   const splitAt=rows.length
   add(d.subtitle,29,muted,560)
   // Primary development statistics remain visible even when rail matches.
   // Rail detail is already set above; avoid repeating it from the caption.
   for(const row of d.stats.slice(0,3)){
    add(row,34,row.includes('伙')?sea:ink)
   }
   const limit=10
   for(const r of focus){
    if(rows.length>=limit)break
    const rec=r.members?.[0]||r
    const ref=ctx.rows?.[d.records.indexOf(rec)]
    const dates=rec.dev510?.range||((ref?.start?'預計動工 '+ref.start+' · ':'')+(rec.sub||''))
    add((dates?dates+'    ':'')+(rec.dev510?.name||rec.name).replace(/建造工程$/,''),31,sea,700,false)
   }
   if(!s.total&&!hasRail)add('此範圍未有符合篩選的發展紀錄',35)
   const count=rows.length,gap=splitAt&&splitAt<count?22:0
   const step=Math.min(wide?81:70,(room-gap-8)/Math.max(count,1))
   let y=top+Math.max(0,(room-step*count-gap-8)*.25)
   for(const [i,row]of rows.entries()){
    if(i&&i===splitAt){rule(y+gap/2);y+=gap}
    const size=Math.min(row.size,Math.floor(step*.75))
    say(row.label,y+step*.5+size*.34,size,row.color,row.bold,row.full)
    y+=step
   }
   return
  }
  const buckets=s.buckets||[]
  const hasDates=buckets.length>0&&s.total>0
  const full=wide?span:1120
  const col=wide&&o.qr?span-330:span
  // Pair the map reference with the complete interval for that section.
  // Keep the original ID for lookup even when the callout cannot fit.
  const nativeDates=o.pdfCover&&s.total>0
  const row=nativeDates?50:wide?91:85
  for(const r of focus){
   const [id,kind]=split(r)
   if(r.k==='eia'){
    text([r.code,id,kind].filter(Boolean).join('  '),left,top+27,29,sea,700,full)
    text(r.sub,left,top+62,26,muted,580,full,'left',true)
   }else{
    const part=r.displaySection||r.nearSection||r.sections?.[0]
    const title=r.kind||kind||'工程'
    const label=r.k==='cnp'?'有效期':r.sections?.length>1?'分段工期':'工期'
    const dates=part?label+' '+part.start+' 至 '+part.end:r.sub||r.order||''
    const area=r.location||''
    const a=left+full*.10,b=left+full*.375,end=left+full
    text(r.code||'',left,top+29,32,r.c,780,a-left-9,'left',true)
    text(title,a,top+29,31,ink,740,b-a-12)
    text(r.where||'',b,top+29,30,r.c,710,full*.26,'left',true)
    text(area,end,top+29,29,ink,610,full*.36,'right')
    if(!nativeDates){
     text(r.id||id,a,top+65,29,muted,660,full*.31,'left',true)
     text(dates,end,top+65,31,ink,680,full*.58,'right',true)
    }
   }
   top+=row
   line(left,top-7,left+full,top-7,2,'#cfe1db')
  }
  const types=typeBlock(o,d)
  if(types.height){
   const w=wide?full:col,indent=96
   let t=top
   for(const [label,fields,overflow]of types.rows){
    const noise=label==='噪音'
    const c=noise?'#793c82':'#a14716'
    const z=wide?27:26,baseline=t+types.step*.73
    if(label)text(label,left,baseline,z,label.startsWith('+')?muted:c,700,indent-10,'left',true)
    const n=noise?(overflow?3:2):3
    const cell=(w-indent)/n
    for(const [i,f]of fields.entries()){
     const x=left+indent+i*cell
     const badge=String(f.count).length>2?66:47
     const end=x+cell-(i===n-1?0:17)
     text(f.name,x,baseline,z,ink,620,end-x-badge-6,'left',true)
     box(end-badge,t+3,badge,types.step-6,noise?'#f6ecf6':'#fbf0e7',6)
     text(f.count,end-badge/2,baseline,z,c,740,badge-7,'center',true)
    }
    if(overflow)text(overflow,left+w,baseline,z-1,muted,620,cell,'right',true)
    t+=types.step
   }
   line(left,t+8,left+w,t+8,2,'#cfe1db')
   top+=types.height
  }
  const title=s.headline||'符合篩選的許可紀錄 '+s.total+' 筆'
  const roomLeft=foot-top
  const y=top+Math.max(0,(roomLeft-(wide?319:223))*.23)
  const caption=(o.permits&&o.workMask&&o.cnp&&hasDates?'全部許可 · ':'')+title
  const head=wide?37:33
  text(d.subtitle,left,y+27,26,muted,590,col,'left',true)
  text(caption,left,y+66,head,ink,750,col,'left',true)
  if(!o.permits&&!o.cnp&&!o.eia&&d.extra511){
   const entries=d.extra511.rows.slice(0,3)
   const space=Math.min(114,(foot-y-123)/Math.max(1,entries.length))
   for(const [i,r]of entries.entries()){
    const t=y+82+i*space,size=Math.min(29,space*.37)
    line(left,t,left+col,t,2,'#cfe1db')
    text([r.code,r.title,r.where].filter(Boolean).join('  '),left,t+space*.39,size,'#25467f',740,col,'left',true)
    text(r.dates,left,t+space*.83,size*.92,ink,600,col,'left',true)
   }
  }
  if(hasDates){
   const step=Math.min(wide?65:47,(foot-y-112)/buckets.length)
   const bar=col*.45,size=Math.min(wide?30:29,step*.72)
   for(const [i,b]of buckets.entries()){
    const mid=y+76+step*(i+.5)
    text(b.label,left,mid+size*.34,size,ink,600,col*.35-8,'left',true)
    box(left+col*.35,mid-9,bar,18,'#e7efec',6)
    if(b.count)box(left+col*.35,mid-9,bar*b.count/s.total,18,sea,6)
    text(b.count+' 筆',left+col,mid+size*.34,size,sea,730,col*.19,'right',true)
   }
  }
  const note=hasDates&&s.types?.permits.length?'工種可重疊 · 到期分布按每證最早到期分段計':s.note
  if(note)text(note,left,foot-10,wide?24:25,muted,560,col,'left',true)
 }
 return {metric,labels,body,typeBlock}
})()
