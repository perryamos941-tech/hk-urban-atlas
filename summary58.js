// The overview is one page regardless of the number of selected records.
// It uses the same matched records, dates and geometry as the full report.
window.Summary58=(()=>{
 'use strict'
 const ink='#0b3940',sea='#006f65',muted='#37585d',rail='#b0274c',white='#ffffff'
 const stamp=(s,t)=>s?.slice(0,4)===t.slice(0,4)?s.slice(5).replace('-','/'):s?.replaceAll('-','/')
 const split=r=>r.name.split('　')
 const selected=(d,o)=>o.dev||o.permits||o.cnp?d.summary.total:d.summary.eia
 function metric(o,d){
  return selected(d,o)+(o.dev?' 筆發展紀錄':o.permits||o.cnp?' 筆許可紀錄':' 筆環評紀錄')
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
  const title=s.headline||'符合篩選的許可紀錄 '+s.total+' 筆'
  say(d.subtitle,top+31,30,muted,580)
  say(title,top+(wide?105:82),wide?49:44,ink,750)
  let y=top+(wide?145:107)
  const noteHeight=s.note?(wide?61:41):0
  if(hasDates){
   const step=Math.min(wide?85:62,(foot-y-noteHeight-(wide?67:47)*focus.length-24)/buckets.length)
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
     text(kind||'工程',left+avail*.25,base,size,r.c,670,avail*.4,'left',false)
     text(id,left+avail,base,size,r.c,680,avail*.34,'right',true)
    }
    y+=row
   }
  }
  if(s.note)say(s.note,foot-(wide?24:16),wide?28:26,muted,560)
 }
 return {metric,labels,body}
})()
