// Draw from the verified public records only. No screen captures or external tiles.
window.Render55=(()=>{
 'use strict'
 const ink='#0b3940',sea='#007465',muted='#37585d',white='#ffffff'
 const font='"Arial","Noto Sans CJK HK","Noto Sans CJK TC","PingFang HK","Microsoft JhengHei",sans-serif'
 const cap=(n,a,b)=>Math.max(a,Math.min(b,n))
 const shortDate=(s,t)=>s.slice(0,4)===t.slice(0,4)?s.slice(5).replace('-','/'):s.replaceAll('-','/')
 function paginate(ctx,o,d){
  if(o.layout==='summary'){
   const focus=o.dev&&o.timeline===false?[]:(d.summary?.highlights||[]).slice(0,2)
   return {page:0,pages:1,capacity:2,first:0,last:0,focus}
  }
  const map=o.layout==='map',capacity=map?6:4,n=d.detail.length
  const pages=map?1:Math.max(1,Math.ceil(n/capacity))
  const page=cap(Number.isSafeInteger(o.page)?o.page:0,0,pages-1),start=page*capacity
  return {page,pages,capacity,first:n?start+1:0,last:Math.min(start+capacity,n),focus:d.detail.slice(start,start+capacity)}
 }
 function draw(ctx,o,d,network,url){
  const {center:[place,y,x],m}=ctx,name=ctx.privateArea?'所選位置':place,{wide,dev,qr}=o,map=o.layout==='map',analysis=o.layout==='analysis'
  const W=wide?1920:1200,H=wide?1080:1500,canvas=document.createElement('canvas')
  canvas.width=W;canvas.height=H
  // Reports have a solid paper background. Prefer a readable 2D surface
  // over a transient GPU surface on memory-constrained mobile browsers.
  const c=canvas.getContext('2d',{alpha:false,willReadFrequently:true})
  function box(x,y,w,h,color,r=0){c.fillStyle=color;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()}
  function dot(x,y,r,color){c.beginPath();c.arc(x,y,r,0,2*Math.PI);c.fillStyle=color;c.fill()}
  function line(x,y,a,b,width,color){c.beginPath();c.moveTo(x,y);c.lineTo(a,b);c.lineWidth=width;c.strokeStyle=color;c.stroke()}
  function setFont(s,b){c.font=b+' '+Math.round(s)+'px '+font}
  function text(val,x,y,size,color=ink,weight=650,max=W,align='left',full=false){
   setFont(size,weight);c.textAlign=align;c.fillStyle=color
   let label=String(val).replace(/\s+/g,' ').trim()
   if(!full&&c.measureText(label).width>max){
    const chars=Array.from(label)
    let low=0,high=chars.length
    while(high-low>1){
     const mid=(low+high)>>1
     if(c.measureText(chars.slice(0,mid).join('')+'…').width<=max)low=mid
     else high=mid
    }
    label=chars.slice(0,low).join('')+'…'
   }
   c.fillText(label,x,y,max)
  }
  function badge(x,y,r,color,kind,num){
   for(const [size,fill] of [[r+(num?4:3),white],[r,color]]){
    if(kind==='cnp')box(x-size,y-size,size*2,size*2,fill,Math.max(3,r*.3))
    else if(kind==='extra511'){
     c.beginPath()
     for(let i=0;i<6;i++){
      const a=i*Math.PI/3
      c.lineTo(x+size*1.2*Math.cos(a),y+size*1.2*Math.sin(a))
     }
     c.closePath();c.fillStyle=fill;c.fill()
    }else if(kind==='eia'){
     c.save();c.translate(x,y);c.rotate(Math.PI/4)
     box(-size*.84,-size*.84,size*1.68,size*1.68,fill,4);c.restore()
    }else dot(x,y,size,fill)
   }
   if(num)text(num,x,y+r*.47,r*1.35,white,800,r*1.66,'center')
  }
  const pg=paginate(ctx,o,d),{focus}=pg,summary=o.layout==='summary'
  const pageName=pg.pages>1?'第 '+(pg.page+1)+' / '+pg.pages+' 組':''
  // Reserve a line for publishers above the three stand-alone licence lines.
  const pdf=summary&&o.pdfCover===true
  const extra=d.extra511,strip=extra?88:0,extraColor='#25467f'
  // Above the fixed-size credits so the QR, histogram and attribution
  // never share warning space. A PDF cover has its own live text footer.
  const flags=pdf?[]:d.warnings||[]
  let warnings=flags.slice()
  setFont(27,700)
  if(warnings.length>1&&c.measureText(warnings.join('   /   ')).width<W-80)warnings=[warnings.join('   /   ')]
  if(warnings.length>2||warnings.some(s=>c.measureText(s).width>1.35*(W-80))){
   const affected=flags.map(line=>line.split(' · ')[0].replace(/^沿用 /,'')).join('、')
   const times=flags.map(line=>line.split('最後成功 ').at(-1)).sort()
   warnings=['沿用 '+affected,'最後成功 '+times[0]+(times.length>1?' 至 '+times.at(-1):'')+' · 分項日期見分享文字']
  }
  const headerH=summary?154:184,top=headerH+strip,footer=pdf?H-15:H-177-(d.credits.length-3)*28
  const foot=footer-warnings.length*37
  const mw=wide?(map?1260:analysis||summary?960:1050):W
  const legend=d.legend.slice(),bands=legend.length>4?2:1,lh=bands===1?(summary?72:82):112
  const devSpace=dev?Math.max(0,d.stats.length-1)*27+(bands-1)*20:0
  const typeHeight=summary?Summary58.typeBlock(o,d).height:0
  const workHeight=20+focus.length*(pdf&&d.summary?.total?50:85)+Math.max(qr?365:0,228+typeHeight)
  const mh=wide?foot-top-lh:
   summary?foot-top-lh-(dev?(qr?444:405):Math.max(390,workHeight)):
   (map?(qr?664-(bands-1)*30:809):analysis?450:572-devSpace)-strip-(footer-foot)
  const cx=mw/2,cy=top+mh/2,R=mh/2-35,scale=R/m,[u,v]=grid04(x,y)
  const pt=([a,b])=>{const [i,j]=grid04(a,b);return [cx+(i-u)*scale,cy+(v-j)*scale]}
  box(0,0,W,H,white);box(0,0,W,headerH,ink)
  for(let i=0;i<3;i++)box(42+i*15,i===1?37:29,12,33,'#83e8c5',3)
  const header=summary?d.title.replace(/圖$/,'')+'總覽':d.title
  text('HK URBAN ATLAS   /   '+header+(pageName?' · '+pageName:''),103,57,31,'#c4eee4',700,W-678,'left',true)
  const generated=d.generatedHK?'生成 '+d.generatedHK+' HKT':'基準日 '+d.t
  if(!pdf)text(generated,W-43,58,36,white,700,516,'right',true)
  else if(!dev&&o.permits&&o.workMask&&window.Work59)text(Work59.text(o.workMask),W-43,58,31,'#c4eee4',700,515,'right')
  const titleY=headerH-(summary?28:42),range=fmt(m),metric=summary?Summary58.metric(o,d):d.metric
  const metricWidth=summary?440:290
  setFont(summary?64:74,820)
  const nw=Math.min(W-290-metricWidth,c.measureText(name).width)
  text(name,39,titleY,summary?64:74,white,820,nw+4)
  text(range,67+nw,titleY-1,46,'#c3eee3',650,208,'left',true)
  text(metric,W-43,titleY,summary?59:74,'#8aeacc',820,metricWidth,'right',true)
  // A separate key keeps these records out of permit and development counts.
  // Give dates the full second line of the right column. Keep the landscape
  // side panel unchanged so it still has room for all periods and the QR.
  const added=extra?extra.rows.map(r=>({name:r.title,g:r.g,c:extraColor,k:'extra511',record:r})):[]
  if(extra){
   const first=extra.rows[0],w=Math.round(mw*.355)
   box(0,headerH,mw,strip,'#e5effa')
   badge(32,headerH+29,13,extraColor,'extra511')
   text(extra.summary,58,headerH+40,31,extraColor,760,w-68,'left',true)
   text((extra.stale?'沿用 ':'核對 ')+(extra.checked||'日期待核')+' · '+extra.scope,19,headerH+74,22,extra.stale?'#9a350c':ink,630,w-29,'left',true)
   line(w,headerH+13,w,top-13,2,'#b8cee4')
   const lead=first?[first.code,first.label,first.title].filter(Boolean).join('  '):extra.label
   const distance=first?.where||''
   setFont(26,700)
   const side=distance?Math.min(230,Math.ceil(c.measureText(distance).width)+22):0
   text(lead,w+19,headerH+36,28,extraColor,710,mw-w-32-side)
   if(distance)text(distance,mw-17,headerH+36,26,extraColor,700,side-12,'right',true)
   text(first?.dates||(first?'日期待核':'範圍內未見符合條件的紀錄'),w+19,headerH+73,26,ink,640,mw-w-32,'left',true)
  }

  // Physical map extent and distance always refer to the original centre.
  c.save();c.beginPath();c.rect(0,top,mw,mh);c.clip();box(0,top,mw,mh,'#edf3ef')
  const paths=[0,1,2,3,4].map(()=>new Path2D()),roads=new Map()
  for(const [,kind,,,street,coords]of network){
   if(!paths[kind]||(m>1700&&kind===2)||(m>3200&&kind===3))continue
   const path=paths[kind]
   let prev
   for(const z of coords){
    const [a,b]=pt(z)
    if(prev)path.lineTo(a,b);else path.moveTo(a,b)
    if(prev&&kind===4&&street&&a>60&&a<mw-60&&b>top+28&&b<top+mh-28){
     const len=Math.hypot(a-prev[0],b-prev[1])
     if(!roads.has(street))roads.set(street,{len:0,positions:[]})
     const q=roads.get(street)
     q.len+=Math.min(len,mw)
     if(!q.positions.length||Math.hypot(a-q.positions.at(-1)[0],b-q.positions.at(-1)[1])>36)q.positions.push([a,b])
    }
    prev=[a,b]
   }
  }
  for(const [i,col,w]of [[2,'#d8e3dc',2],[3,'#d0dcd5',6],[3,white,4],[4,'#bbccc7',15],[4,white,11],[1,'#98aba8',5],[1,white,2]]){
   c.strokeStyle=col;c.lineWidth=w*cap(950/m,.47,1.1)
   c.setLineDash(i===1&&w===2?[7,7]:[]);c.stroke(paths[i])
  }
  c.setLineDash([12,11]);dot(cx,cy,R,'#00796010');c.lineWidth=4;c.strokeStyle=sea;c.stroke();c.setLineDash([])

  // A feature crossing the circle may have both endpoints outside it.
  // Clip lines and find the nearest point on the actual feature, never its centroid.
  const spots=[],scores=new Map(),inside=(a,b)=>Math.hypot(a-cx,b-cy)<=R+.35
  c.save();c.beginPath();c.arc(cx,cy,R+.5,0,Math.PI*2);c.clip()
  for(const rec of [...added,...d.records]){
   let best=null,min=Infinity
   function consider(a,b){
    const r=Math.hypot(a-cx,b-cy)
    if(r<min){min=r;best=[a,b]}
   }
   function trace(coords,path){
    let prev
    for(const z of coords){
     const [a,b]=pt(z)
     if(!prev)path.moveTo(a,b)
     else{
      path.lineTo(a,b)
      const [x,y]=prev,p=a-x,q=b-y
      const t=cap(((cx-x)*p+(cy-y)*q)/(p*p+q*q||1),0,1)
      consider(x+p*t,y+q*t)
     }
     consider(a,b);prev=[a,b]
    }
   }
   function drawShape(type,coords){
    if(type==='Point'){consider(...pt(coords));return}
    if(type.startsWith('Multi')){
     for(const z of coords)drawShape(type.slice(5),z)
     return
    }
    const path=new Path2D()
    if(type==='LineString')trace(coords,path)
    else if(type==='Polygon'){
     for(const ring of coords){trace(ring,path);path.closePath()}
     if(c.isPointInPath(path,cx,cy,'evenodd'))consider(cx,cy)
    }else return
    if(rec.k==='railLine'){
     c.save();c.lineWidth=14;c.strokeStyle=white;c.stroke(path)
     c.setLineDash([20,10]);c.lineWidth=9;c.strokeStyle=rec.c;c.stroke(path);c.restore()
    }else{c.lineWidth=5;c.strokeStyle=rec.c;c.stroke(path)}
   }
   for(const g of rec.g)drawShape(g.type,g.coordinates)
   // A line's nearest point is not a station. Only the independent station
   // features receive a symbol, including in legacy layouts.
   if(rec.k!=='railLine'&&best&&inside(...best)){
    spots.push({rec,pos:best});scores.set(rec,best)
   }
  }
  c.restore()
  const marker=spots.length>40?8:11
  for(const {rec,pos:[a,b]}of spots){
   if(rec.k==='railStation'){
    dot(a,b,20,white);dot(a,b,16,rec.c);dot(a,b,8,white)
   }else badge(a,b,rec.k==='eia'?Math.max(12,marker):marker,rec.c,rec.k)
  }

  // Work and development lists use identical page order in the PNG and caption.
  // Timeline rows point to their member projects, not a synthetic year position.
  const busy=[[cx-24,cy-24,48,48],[mw-120,top,120,90],[0,top+mh-96,R/2+80,96]]
  const overlaps=([x,y,w,h],[a,b,i,j])=>x<a+i&&x+w>a&&y<b+j&&y+h>b
  function free(rect,points=false){
   const [x,y,w,h]=rect
   return x>=4&&x+w<=mw-4&&y>=top+4&&y+h<=top+mh-4&&!busy.some(r=>overlaps(rect,r))&&
    (!points||!spots.some(({pos:[a,b]})=>overlaps(rect,[a-marker,b-marker,2*marker,2*marker])))
  }
  const pins=[]
  function tag(a,b,num,rec){
   const r=24,pad=r+6
   for(let step=0;step<6;step++){
    for(let angle=0;angle<(step?12:1);angle++){
     const t=angle*Math.PI/6,l=a+Math.cos(t)*step*55,j=b+Math.sin(t)*step*55
     const rect=[l-pad,j-pad,pad*2,pad*2]
     if(!free(rect,step===1))continue
     if(step){line(a,b,l,j,6,white);line(a,b,l,j,3,rec.c)}
     pins.push([l,j,r,rec.c,rec.k,num]);busy.push(rect)
     return
    }
   }
  }
  if(!network.length)busy.push([0,top,mw/3+30,65])
  // Reserve the centre name before callouts and street labels. Keep a
  // readable fallback in dense areas rather than dropping the name.
  setFont(30,730)
  const cw=Math.min(310,Math.ceil(c.measureText(name).width)+34),ch=55
  function centreRect(){
   let fallback
   for(const gap of [34,84,142,208]){
    for(const [dx,dy] of [[0,1],[0,-1],[-1,0],[1,0],[1,1],[-1,1],[1,-1],[-1,-1]]){
     const l=cx+(dx?dx*(gap+cw/2):0)-cw/2
     const t=cy+(dy?dy*(gap+ch/2):0)-ch/2
     const rect=[l-5,t-5,cw+10,ch+10]
     if(!free(rect))continue
     const u=cap(cx,l+10,l+cw-10)-cx,v=cap(cy,t+10,t+ch-10)-cy
     let count=0
     for(const {pos:[a,b],rec}of spots){
      if(overlaps(rect,[a-marker,b-marker,2*marker,2*marker]))count++
      if(!focus.includes(rec))continue
      // Avoid crossing an emphasized permit with the centre leader.
      const f=cap(((a-cx)*u+(b-cy)*v)/(u*u+v*v||1),0,1)
      if(Math.hypot(a-cx-f*u,b-cy-f*v)<23)count+=100
     }
     if(!count)return rect
     if(!fallback||count<fallback.count)fallback={rect,count}
    }
   }
   return fallback?.rect||[cx-cw/2-5,cy+32,cw+10,ch+10]
  }
  const centre=centreRect()
  busy.push(centre)
  if(summary)Summary58.labels({o,d,focus,name,spots,scores,free,busy,top,mw,mh,cx,cy,box,dot,line,text,setFont,c})
  else for(const [i,row] of focus.entries()){
   const members=row.members||[row]
   const found=members.filter(r=>scores.has(r))
   if(!found.length)continue
   const rec=found[0],[a,b]=scores.get(rec)
   if(!map){
    const shown=[]
    for(const member of found){
     const [x,y]=scores.get(member)
     if(shown.some(([s,t])=>Math.hypot(x-s,y-t)<58))continue
     shown.push([x,y]);tag(x,y,i+1,row)
    }
    continue
   }
   // Map-only view has no separate key, so label the feature itself.
   const title=row.k?row.name.split('　')[0]:rec.name
   const sec=rec.displaySection||rec.sections?.[0]
   const date=dev?rec.dev510?.range:sec?.start&&sec?.end?sec.start+' 至 '+sec.end:''
   const width=date?Math.min(327,mw*.28):Math.min(245,R*.82),height=date?82:50
   const left=a<cx?16:mw-width-16
   for(const delta of [0,-1,1,-2,2,-3,3]){
    const dy=(height+18)*delta
    const up=cap(b+dy-height/2,top+10,top+mh-height-10)
    const rect=[left-5,up-4,width+10,height+8]
    if(!free(rect,true))continue
    const end=a<cx?left+width:left
    line(a,b,end,up+25,6,white);line(a,b,end,up+25,3,rec.c)
    box(left,up,width,height,white,9);box(left,up,7,height,rec.c,3)
    text(title,left+17,up+35,27,ink,720,width-25,'left',!!row.k)
    if(date)text(date,left+17,up+67,24,ink,620,width-25,'left',true)
    busy.push(rect);break
   }
  }
  for(const args of pins)badge(...args)
  // Draw only legible names from visible OSM streets, avoiding project labels.
  let labels=0
  for(const [street,row]of [...roads].sort((a,b)=>b[1].len-a[1].len)){
   if(labels>=6||row.len<55)break
   setFont(30,680)
   const width=c.measureText(street).width
   if(width>240)continue
   const middle=Math.floor(row.positions.length/2)
   for(let i=0;i<row.positions.length;i++){
    const [a,b]=row.positions[(i+middle)%row.positions.length]
    const rect=[a-width/2-16,b-29,width+32,58]
    if(!free(rect,true))continue
    c.lineWidth=9;c.strokeStyle='#ffffffec';c.lineJoin='round';c.textAlign='center'
    c.strokeText(street,a,b+11);text(street,a,b+11,30,'#45655f',680,width+3,'center')
    busy.push(rect);labels++;break
   }
  }
  const cl=centre[0]+5,ct=centre[1]+5
  const ca=cap(cx,cl+10,cl+cw-10),cb=cap(cy,ct+10,ct+ch-10)
  line(cx,cy,ca,cb,8,white);line(cx,cy,ca,cb,4,ink)
  box(cl-2,ct-2,cw+4,ch+4,white,11)
  box(cl,ct,cw,ch,ink,9)
  text(name,cl+cw/2,ct+39,30,white,730,cw-22,'center')
  dot(cx,cy,19,white);dot(cx,cy,14,ink);dot(cx,cy,5,white)
  box(20,top+mh-84,R/2+36,69,'#ffffffee',10)
  box(38,top+mh-34,R/2,5,ink)
  text(fmt(m/2),38+R/4,top+mh-45,28,ink,750,R/2,'center',true)
  text('↑ N',mw-30,top+53,33,ink,730,85,'right')
  if(!network.length)text(m>5000?'大範圍位置示意':'位置示意 · 街道底圖暫缺',26,top+45,26,muted,580,mw/3)
  c.restore()

  const ly=top+mh
  box(0,ly,mw,lh,'#e0eeeb')
  const cols=Math.ceil(legend.length/bands)||1
  for(const [i,[title,n,color]]of legend.entries()){
   const h=lh/bands,a=(mw-30)/cols
   const l=17+a*(i%cols),t=ly+h*(Math.floor(i/cols)+.5)
   const type=title==='噪音許可證'?'cnp':title==='環評'?'eia':''
   const label=({挖掘准許證:'挖掘',噪音許可證:'噪音',環評:'環評另列',鐵路示意:'鐵路另列'})[title]||title
   if(title==='鐵路示意'){
    c.save();c.setLineDash([11,5]);line(l+4,t,l+45,t,6,color);c.restore()
    dot(l+25,t,11,color);dot(l+25,t,5,white)
   }else badge(l+25,t,12,color,type)
   const historical=type==='eia'&&d.summary?.eiaLabel
   text(historical||label+'  '+n,l+49,t+(dev||historical?12:14),dev?(bands===1?35:30):historical?32:39,ink,740,a-55,'left',true)
  }
  if(!legend.length){
   if(added.length){
    badge(40,ly+lh*.5,13,extraColor,'extra511')
    text(extra.label+'  ·  '+added.length+' 筆',69,ly+lh*.5+11,32,ink,690,mw-103)
   }else text('範圍內沒有符合條件的項目',40,ly+lh*.5+11,32,muted)
  }

  const left=wide?mw+36:40,right=W-40,body=wide?headerH+23:ly+lh+23
  const qsize=wide?300:310,qh=qsize+34
  const span=right-left-(qr&&!wide?qsize+22:0)
  const head=right-left-(qr&&!(wide&&map)?qsize+22:0)
  let sy
  if(summary)Summary58.body({ctx,o,d,focus,left,body,foot,span,text,box,line})
  else{
   const rows=dev?d.stats.slice():[]
   if(!dev){
    const permits=d.records.filter(r=>r.k!=='eia')
    const anchor=d.period.x
    if((o.time==='now'||o.time==='end')&&(o.permits||o.cnp)){
     const last=new Date(Date.parse(anchor)+7*86400000).toISOString().slice(0,10)
     const ending=permits.filter(r=>r.order>=anchor&&r.order<=last).length
     rows.push(shortDate(anchor,d.t)+'–'+shortDate(last,d.t)+' 到期  '+ending+' 筆')
    }
    if(o.permits||o.cnp)rows.push('按證號去重，列最早到期分段')
    else rows.push(o.eia?'環評按登記紀錄列出，不設有效期':'進行中或待加固，按斜坡編號計算')
   }
   const titleSize=wide?36:40
   const splitWide=wide&&qr&&!map&&d.subtitle.length>18&&d.subtitle.includes('·')
   const title=splitWide?d.subtitle.slice(0,d.subtitle.indexOf('·')).trim():d.subtitle
   text(title,left,body+titleSize-4,titleSize,ink,760,head,'left',true)
   sy=body+titleSize+6
   if(splitWide){
    text(d.subtitle.slice(d.subtitle.indexOf('·')+1).trim(),left,sy+25,29,muted,560,head,'left',true)
    sy+=36
   }
   for(const [i,row]of rows.entries()){
    const s=i?30:37
    text(row,left,sy+s-5,s,i?muted:sea,i?560:720,head,'left',!i||row.includes('伙')||row.length<=22)
    sy+=s+6
   }
  }
  if(qr){
   const code=qrcode(0,'M');code.addData(url);code.make()
   const n=code.getModuleCount(),step=Math.floor(qsize/(n+8))
   // Whole-pixel modules and at least four quiet modules on all four edges.
   const xc=wide&&map?(left+right)/2:right-qsize/2
   const yc=summary&&!dev?foot-qsize/2-44:
    wide?(map||summary?foot-qsize/2-81:body+qsize/2):
    typeHeight?foot-qsize/2-44:body+(foot-body-40)/2
   const a=Math.round(xc-n*step/2),b=Math.round(yc-n*step/2)
   for(let i=0;i<n;i++)for(let j=0;j<n;j++)if(code.isDark(i,j))box(a+j*step,b+i*step,step,step,ink)
   text(o.qrLabel||'掃碼查看篩選',xc,yc+qsize/2+25,29,sea,720,qsize,'center',true)
  }
  if(!map&&!summary){
   if(wide&&qr)sy=Math.max(sy,body+qh+12)
   const avail=foot-sy-12,step=Math.min(wide?105:analysis?108:90,avail/4)
   if(!focus.length&&!added.length)text('範圍內沒有符合條件的紀錄',left,sy+45,31,muted,600,span)
   for(const [i,row]of focus.entries()){
    const y=sy+i*step,mid=y+step/2,small=step<76
    const size=cap(step*.47,25,41)
    if(i)line(left,y,left+span,y,1,'#d5e4de')
    badge(left+27,mid,Math.min(24,step*.34),row.c,row.k,i+1)
    const start=left+68
    if(!dev&&row.k!=='eia'){
     const [id,kind]=row.name.split('　'),sec=row.displaySection||row.sections[0]
     const dates=(row.k==='cnp'?'有效期 ':row.sections.length>1?'分段工期 ':'工期 ')+sec.start+' 至 '+sec.end
     const baseline=mid-3
     text(kind||'工程',start,baseline,small?24:32,ink,740,(span-90)*.56)
     text(id,left+span,baseline,small?23:30,muted,610,(span-90)*.44,'right',true)
     text(dates,start,mid+(small?22:30),small?23:29,sec.end===d.t?'#a43e0d':sea,690,span-82,'left',true)
    }else{
     text(row.name,start,mid-3,small?24:Math.min(34,size),ink,730,span-79)
     text(row.sub,start,mid+(small?21:29),small?21:26,muted,540,span-79,'left',row.k==='permits'||row.k==='cnp')
    }
   }
  }
  areas.set(canvas,{cx,cy,top,mh,mw})
  if(pdf)return canvas
  if(warnings.length){
   box(0,foot,W,footer-foot,'#fff0db')
   warnings.forEach((label,i)=>text(label,40,foot+28+i*37,27,'#8d380e',700,W-80,'left',true))
  }
  box(0,footer,W,H-footer,'#f0f5f4')
  const caveat=dev?'年期為預測，鐵路為示意，距離為直線。不計規劃申請線索。':'按證號去重，許可未必代表施工。環評另列，不設有效期。'
  const filter=!dev&&o.permits&&o.workMask&&window.Work59?Work59.text(o.workMask).split('、'):[]
  const short=filter.length>2?filter[0]+'等 '+filter.length+' 類':filter.join('、')
  const message=short?'挖掘篩選 · '+short+' ｜ 許可未必代表施工。環評另列，不設有效期。位置僅供參考。':caveat+'位置僅供參考，點位可重疊。'
  const workNote=(short?'挖掘篩選 · '+short+' ｜ ':'')+'* 街名屬推算，位置僅供參考。直線量至申報範圍或代表點。許可未必代表施工。環評另列。'
  const slopeOnly=extra&&!dev&&!o.cnp&&!o.permits&&!o.eia
  const landNote='土地紀錄不代表動工。年期為預測，位置及鐵路為示意，距離為直線。不計規劃申請線索。'
  const slopeNote=slopeOnly?'斜坡加固按快照列出，時間表可能更改。位置僅供參考，不表示即時危險。':(summary?workNote:message)+'斜坡另列。'
  text(extra?(dev?landNote:slopeNote):summary&&!dev?workNote:message,40,footer+42,extra||summary&&!dev?27:32,ink,700,W-80,'left',true)
  text('篩選基準日 '+d.t+'   ·   資料日期   '+d.sources.join('   /   '),40,footer+78,27,muted,590,W-80,'left',true)
  setFont(22,540);c.fillStyle='#294e49';c.textAlign='left'
  d.credits.forEach((s,i)=>c.fillText(s,40,footer+102+i*28,W-80))
  return canvas
 }
 // Check the encoded bytes, not just the source canvas or PNG file size.
 // A mobile browser can produce a perfectly valid but transparent PNG.
 const areas=new WeakMap()
 async function inspect(blob,w,h,area){
  if(!blob||blob.type!=='image/png'||!w||!h)throw Error('PNG')
  const img=new Image(),addr=URL.createObjectURL(blob),probe=document.createElement('canvas')
  try{
   await new Promise((ok,no)=>{
    const t=setTimeout(()=>no(Error('decode')),10000)
    img.onload=()=>{clearTimeout(t);ok()}
    img.onerror=()=>{clearTimeout(t);no(Error('decode'))}
    img.src=addr
   })
   if(img.naturalWidth!==w||img.naturalHeight!==h||!area)throw Error('dimensions')
   // 1/4 resolution suffices for the centre mark, logo, and text. No
   // assumption about a road layer, the QR option or the record count.
   const W=probe.width=w/4,H=probe.height=h/4
   const c=probe.getContext('2d',{willReadFrequently:true})
   c.drawImage(img,0,0,W,H)
   const pixels=c.getImageData(0,0,W,H).data
   const {cx,cy,top,mh,mw}=area
   let header=0,letters=0,marker=0,paper=0,body=0
   for(let i=0;i<pixels.length;i+=4){
    const x=(i/4%W)*4,y=Math.floor(i/4/W)*4,r=pixels[i],g=pixels[i+1],b=pixels[i+2]
    if(pixels[i+3]<250)throw Error('transparent')
    const teal=r<58&&g>30&&g<106&&b>38&&b<116&&g-r>20
    if(y<150){
     if(teal)header++
     if(g>181&&b>155)letters++
    }else if(y>=top&&y<top+mh&&x<mw){
     if(teal&&Math.abs(x-cx)<23&&Math.abs(y-cy)<23)marker++
     if(g>161&&r>145&&b>145)paper++
    }else if((x>=mw||y>top+mh)&&r<142&&g<167&&b<173)body++
   }
   if(header<W*17||letters<70||marker<5||paper<400||body<28)throw Error('blank')
  }finally{
   URL.revokeObjectURL(addr)
   img.removeAttribute('src')
   probe.width=probe.height=0
  }
 }
 async function checkedPNG(make,live){
  for(let attempt=0;attempt<2;attempt++){
   if(!live())throw new DOMException('取消製作','AbortError')
   try{
    const canvas=make(),{width,height}=canvas,area=areas.get(canvas)
    let blob
    try{
     blob=await new Promise((ok,no)=>{
      const t=setTimeout(()=>no(Error('encoding')),15000)
      try{canvas.toBlob(value=>{clearTimeout(t);ok(value)},'image/png')}
      catch(e){clearTimeout(t);no(e)}
     })
    }finally{canvas.width=canvas.height=0}
    if(!live())throw new DOMException('取消製作','AbortError')
    await inspect(blob,width,height,area)
    return blob
   }catch(e){
    if(!live()||e.name==='AbortError')throw e
    if(attempt)throw Error('請重新製作。圖像重畫後仍不完整，已停止匯出。請關閉其他分頁後再試。')
    await new Promise(resolve=>setTimeout(resolve,100))
   }
  }
 }
 return {draw,paginate,checkedPNG}
})()
