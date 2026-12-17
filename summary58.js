// The overview is one page regardless of the number of selected records.
// It uses the same matched records, dates and geometry as the full report.
window.Summary58=(()=>{
 'use strict'
 const ink='#0b3940',sea='#006f65',muted='#37585d',rail='#b0274c',white='#ffffff'
 const stamp=(s,t)=>s?.slice(0,4)===t.slice(0,4)?s.slice(5).replace('-','/'):s?.replaceAll('-','/')
 const split=r=>r.name.split('　')
 const selected=(d,o)=>o.dev||o.permits||o.cnp?d.summary.total:d.summary.eia
 function metric(o,d){
  if(!o.dev&&o.permits&&o.workMask&&window.Work59){
   const title=Work59.text(o.workMask)
   return (title.length>6?'所選挖掘':title)+' '+d.records.filter(r=>r.k==='permits').length+' 張'
  }
  return selected(d,o)+(o.dev?' 筆發展紀錄':o.permits||o.cnp?' 筆許可紀錄':' 筆環評紀錄')
 }
 // At most two rows of excavation tags plus one noise row. Reserve their
 // space before drawing the map so the QR keeps its entire quiet zone.
 function typeBlock(o,d){
  const rows=[],types=d.summary?.types,step=o.wide?55:44
  if(!o.dev&&types){
   const {permits,cnp}=types
   if(permits.length){
    rows.push(['挖掘工種',permits.slice(0,3)])
    if(permits.length>3)rows.push([permits.length>6?'另有 '+(permits.length-6)+' 類':'',permits.slice(3,6)])
   }
   if(cnp.length)rows.push(['噪音類別',cnp.slice(0,2),cnp.length>2?'另有 '+(cnp.length-2)+' 類':''])
  }
  return {rows,step,height:rows.length?rows.length*step+18:0}
 }
 function labels({o,d,focus,name,spots,scores,free,busy,top,mw,mh,cx,cy,box,dot,line,text,setFont,c}){
  // Use the same nearest point on the actual shape as other layouts.
  // Omit a callout if both margins are too crowded, retaining its symbol.
  const pinned=[]
  function pin(r,title){
   if(!scores.has(r)||!title)return
   const [x,y]=scores.get(r)
   if(pinned.some(([a,b])=>Math.hypot(x-a,y-b)<20))return
   const sign=x<cx?-1:1
   setFont(30,720)
   const width=Math.min(mw*.26,Math.ceil(c.measureText(title).width)+38)
   for(const delta of [0,-73,73,-146,146,-219,219]){
    const l=sign<0?22:mw-width-22
    const t=Math.max(top+15,Math.min(y+delta-29,top+mh-73))
    const rect=[l-8,t-7,width+16,72]
    if(!free(rect,true))continue
    const end=sign<0?l+width-6:l+6
    line(x,y,end,t+29,8,white);line(x,y,end,t+29,4,r.c)
    box(l,t,width,58,r.c,9);text(title,l+width/2,t+40,30,white,720,width-24,'center')
    dot(x,y,17,white);dot(x,y,14,r.c);dot(x,y,6,white)
    busy.push(rect);pinned.push([x,y])
    return
   }
  }
  if(o.dev){
   const sites=spots.map(s=>s.rec).filter(r=>r.k==='railStation').sort((a,b)=>a.distance-b.distance)
   for(const r of sites.slice(0,2))pin(r,r.name)
  }
  for(const r of focus){
   if(o.dev)pin(r.members?.[0]||r,(r.members?.[0]||r).name.replace(/建造工程$/,''))
   else if(r.k==='eia')pin(r,split(r)[0])
   else pin(r,stamp(r.order,d.t)+'  '+(r.k==='cnp'?'噪音':'挖掘'))
  }
  setFont(28,730)
  const w=c.measureText(name).width+12
  if(w<=210)for(const offset of [-w-26,26]){
   const rect=[cx+offset,cy-24,w,48]
   if(!free(rect,true))continue
   c.lineWidth=7;c.strokeStyle=white;c.lineJoin='round';c.textAlign='center'
   c.strokeText(name,cx+offset+w/2,cy+10)
   text(name,cx+offset+w/2,cy+10,28,ink,730,w,'center')
   busy.push(rect)
   break
  }
 }
 function body({o,d,focus,left,body:top,foot,span,text,box,line}){
  const s=d.summary,wide=o.wide,room=foot-top
  // Landscape QR sits at the bottom right. Reserve only the part of the
  // column alongside it so the headline retains the full width above it.
  const width=y=>wide&&o.qr&&y>foot-390?span-330:span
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
   const limit=wide?10:9
   for(const r of focus){
    if(rows.length>=limit)break
    const rec=r.members?.[0]||r
    add((rec.sub?rec.sub+'    ':'')+rec.name.replace(/建造工程$/,''),31,sea,700,false)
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
  const types=typeBlock(o,d)
  if(types.height){
   const w=wide?span:1120,indent=wide?156:192
   let t=top
   for(const [label,fields,overflow]of types.rows){
    const noise=label==='噪音類別'
    const c=noise?'#793c82':'#a14716'
    const z=wide?27:31,baseline=t+types.step*.73
    if(label)text(label,left,baseline,z-1,label.startsWith('另')?muted:c,690,indent-17,'left',true)
    const n=noise?(overflow?3:2):3
    const cell=(w-indent)/n
    for(const [i,f]of fields.entries()){
     const x=left+indent+i*cell
     const badge=String(f.count).length>2?74:59
     const end=x+cell-(i===n-1?0:20)
     text(f.name,x,baseline,z,ink,620,end-x-badge-14,'left',true)
     box(end-badge,t+4,badge,types.step-8,noise?'#f6ecf6':'#fbf0e7',7)
     text(f.count,end-badge/2,baseline,z,c,740,badge-8,'center',true)
    }
    if(overflow)text(overflow,left+w,baseline,z-1,muted,620,cell,'right',true)
    t+=types.step
   }
   line(left,t+8,left+w,t+8,2,'#cfe1db')
   top+=types.height
  }
  const title=s.headline||'符合篩選的許可紀錄 '+s.total+' 筆'
  say(d.subtitle,top+30,30,muted,580)
  say((o.permits&&o.workMask&&o.cnp&&hasDates?'全部許可 · ':'')+title,top+(wide?94:78),wide?45:41,ink,750)
  let y=top+(wide?119:88)
  const noteHeight=s.note?(wide?61:41):0
  if(hasDates){
   const step=Math.min(wide?85:62,(foot-y-noteHeight-(wide?61:43)*focus.length-18)/buckets.length)
   // The same fraction must occupy the same physical width on all rows.
   const available=width(y+step*buckets.length)
   const label=available*.34,bar=available*.47,end=left+available
   const size=Math.min(34,step*.69)
   for(const b of buckets){
    const mid=y+step/2
    text(b.label,left,mid+size*.34,size,ink,600,label-12,'left',true)
    box(left+label,mid-11,bar,22,'#e7efec',6)
    if(b.count)box(left+label,mid-11,bar*b.count/s.total,22,sea,6)
    text(b.count+' 筆',end,mid+size*.34,size,sea,730,available-label-bar-8,'right',true)
    y+=step
   }
   y+=10
  }
  if(focus.length){
   rule(y)
   const row=Math.min(wide?72:59,(foot-y-noteHeight-8)/focus.length)
   for(const r of focus){
    const [id,kind]=split(r),base=y+row*.68,avail=width(base)
    const size=Math.min(wide?33:32,row*.69)
    if(r.k==='eia')say(id+'    '+kind,base,size,sea,660,false)
    else{
     const when=stamp(r.order,d.t)
     text(when,left,base,size,r.c,740,avail*.23,'left',true)
     text(r.kind||kind||'工程',left+avail*.25,base,size,r.c,670,avail*.4,'left',false)
     text(r.id||id,left+avail,base,size,r.c,680,avail*.34,'right',true)
    }
    y+=row
   }
  }
  if(s.note)say(hasDates&&s.types?.permits.length?'工種可重疊 · 每證按最早到期分段統計':s.note,foot-(wide?24:16),wide?28:26,muted,560)
 }
 return {metric,labels,body,typeBlock}
})()
