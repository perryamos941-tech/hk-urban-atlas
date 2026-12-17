// On-demand A4 reports. Only consume the already filtered public rows and the
// standalone summary renderer. Do not serialise application or browser state.
window.Report58=(()=>{
 'use strict'
 const W=595.28,H=841.89,L=32,R=W-L,A=R-L,BOTTOM=780
 const ink='103942',teal='006D64',muted='466267',rose='A0254B',orange='A94612',plum='723D80'
 const phases={study:'研究中',plan:'規劃及設計',approved:'已批准',build:'建設中'}
 const categories={ho:'房委會',ha:'房協',bd:'樓宇',rd:'道路',walk:'行人設施',ce:'基建',de:'供地',ac:'公共建築'}
 const site='https://perryamos941-tech.github.io/hk-urban-atlas/'
 const clean=v=>String(v??'').replace(/[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/g,' ').replace(/\s+/gu,' ').trim()
 const label=({ctx})=>[ctx.privateArea?'所選位置':clean(ctx.center[0]),ctx.m>=1000?ctx.m/1000+' km':ctx.m+' m'].join('  /  ')
 const metre=n=>Number.isFinite(n)?(n<10?'不足 10 米':'約 '+Math.round(n/10)*10+' 米'):'距離待核'
 const source=href=>{
  try{
   const u=new URL(href)
   if(u.protocol==='https:'&&!u.username&&!u.password&&!u.port&&/(^|\.)gov\.hk$/.test(u.hostname))return u.href
  }catch{}
  return ''
 }
 const returnURL=({ctx,o,url})=>{
  if(!o.qr||ctx.restricted||!url)return ''
  // Accept only Atlas' public, URL-safe share fragment, never a page query.
  const hash=url.slice(url.indexOf('#'))
  return /^#atlas=[A-Za-z0-9_-]+={0,2}$/.test(hash)?site+hash:''
 }
 const interval=(a,b)=>a===b?a:[a,b].filter(Boolean).join(' 至 ')
 async function generate({parts,fontBytes,progress=()=>{},alive=()=>true}){
  const check=()=>{if(!alive())throw new DOMException('已取消製作報告','AbortError')}
  const pause=async()=>{check();await new Promise(resolve=>setTimeout(resolve,0));check()}
  if(!Array.isArray(parts)||!parts.length)throw Error('請選擇報告內容。')
  check()
  const {PDFDocument,rgb,PDFHexString,StandardFonts}=window.PDFLib
  const pdf=await PDFDocument.create({updateMetadata:false})
  pdf.registerFontkit(window.fontkit)
  const version=typeof atlasVersion==='string'?atlasVersion:''
  const {generatedAt,generatedHK}=parts[0].d
  const created=new Date(generatedAt||Date.now())
  pdf.setCreationDate(created)
  pdf.setModificationDate(created)
  const generated='生成 '+(generatedHK||new Date(+created+8*3600000).toISOString().slice(0,16).replace('T',' '))+' HKT'
  pdf.setTitle(label(parts[0])+' · '+parts.map(p=>p.o.dev?'未來發展':'工程影響').join('及')+' · '+parts[0].d.t)
  pdf.setCreator('HK Urban Atlas '+version)
  pdf.setLanguage('zh-HK')
  const font=await pdf.embedFont(fontBytes,{subset:false}),bold=await pdf.embedFont(StandardFonts.HelveticaBold)
  const glyphs=new Set(font.getCharacterSet()),advances=new Map()
  const safe=t=>Array.from(clean(t),ch=>glyphs.has(ch.codePointAt(0))?ch:'[U+'+ch.codePointAt(0).toString(16).toUpperCase()+']').join('')
  const width=ch=>{
   if(!advances.has(ch))advances.set(ch,font.widthOfTextAtSize(ch,1))
   return advances.get(ch)
  }
  // Keep words together when possible, then wrap by glyph for Chinese, long
  // unbroken codes and addresses. Never silently truncate a detail field.
  function wrap(value,space,z){
   const lines=[],max=space/z
   let line='',used=0
   for(const token of safe(value).match(/[A-Za-z0-9_./-]+|./gu)||[]){
    const n=Array.from(token).reduce((s,x)=>s+width(x),0)
    if(line&&used+n>max&&n<=max){lines.push(line.trimEnd());line='';used=0}
    for(const ch of token){
     const m=width(ch)
     if(line&&used+m>max){lines.push(line.trimEnd());line='';used=0}
     if(line||ch!==' '){line+=ch;used+=m}
    }
   }
   if(line)lines.push(line.trimEnd())
   return lines
  }
  const col=s=>rgb(...s.match(/../g).map(x=>parseInt(x,16)/255))
  let page,part,y
  function txt(s,x,top,z=10,c=ink,max=A,latin=false,right=false){
   if(!s)return
   const f=latin?bold:font,val=latin?s:safe(s)
   let w=f.widthOfTextAtSize(val,z)
   if(w>max){z*=max/w;w=max}
   page.drawText(val,{x:right?x-w:x,y:H-top,size:z,font:f,color:col(c)})
  }
  function rect(x,top,w,h,c){
   page.drawRectangle({x,y:H-top-h,width:w,height:h,color:col(c)})
  }
  function link(x,top,w,h,href){
   if(!href)return
   const annotation=pdf.context.obj({Type:'Annot',Subtype:'Link',Rect:[x,H-top-h,x+w,H-top],Border:[0,0,0],
    A:{Type:'Action',S:'URI',URI:PDFHexString.of(Array.from(href,ch=>ch.charCodeAt(0).toString(16).padStart(2,'0')).join(''))}})
   page.node.addAnnot(pdf.context.register(annotation))
  }
  function add(name){
   check()
   page=pdf.addPage([W,H])
   for(let i=0;i<3;i++)rect(L+9*i,i===1?28:25,6,13,teal)
   txt('HK URBAN ATLAS',L+32,37,11,ink,125,true)
   const area=label(part)
   txt((Array.from(area).length>20?Array.from(area).slice(0,12).join('')+'…  /  '+area.split('  /  ').at(-1):area)+'    ·    '+name,L+145,37,10,muted,A-368)
   txt(generated,R-65,37,11,teal,143,false,true)
   rect(L,50,A,.7,'A9C8BF');rect(L,789,A,.7,'A9C8BF')
   txt('篩選基準日 '+part.d.t+'   ·   HK Urban Atlas '+version+'   ·   非官方整理',L,806,9,muted,A-82)
   txt('開啟原站',R,806,10,teal,70,false,true)
   link(R-60,793,60,18,site)
   txt('香港特別行政區政府及相關權利人   ·   DATA.GOV.HK   ·   Common Spatial Data Infrastructure (CSDI) Portal',L,823,8.4,muted)
   link(L+198,811,A-198,15,'https://portal.csdi.gov.hk/csdi-webpage/doc/TNC')
   y=67
  }
  async function cover(){
   const {d,o}=part
   add(o.dev?'未來發展總覽':'工程影響總覽')
   const raw=await part.cover()
   check()
   const img=await pdf.embedPng(raw)
   const size=img.scaleToFit(A,662),u=L+(A-size.width)/2
   page.drawImage(img,{x:u,y:H-y-size.height,width:size.width,height:size.height})
   y+=size.height+21
   const url=returnURL(part)
   const summary=d.summary||{}
   const filter=!o.dev&&o.permits&&o.workMask&&window.Work59?Work59.text(o.workMask).split('、'):[]
   const selected=filter.length>2?filter[0]+'等 '+filter.length+' 類':filter.join('、')
   txt([d.subtitle,summary.headline||d.metric,selected&&'挖掘篩選 · '+selected].filter(Boolean).join('   ·   '),L,y,10.5,ink)
   txt('資料日期　'+(d.sources||[]).join('   ·   '),L,y+15,9,muted)
   if(url){
    txt('按此查閱原站相同篩選。資料更新後，結果可能不同。',L,y+30,10,teal)
    link(L,y+17,300,17,url);link(u,67,size.width,size.height,url)
   }else txt('未附位置連結。圖中仍可辨認所選範圍。',L,y+30,10,muted)
   if(size.height<550){
    y+=58
    const lines=o.dev?d.stats||[]:(summary.buckets||[]).map(b=>b.label+'   '+b.count+' 筆')
    for(const s of [...lines,d.note,...(d.credits||[])].filter(Boolean)){
     for(const row of wrap(s,A,10.5)){if(y>BOTTOM)break;txt(row,L,y,10.5,muted);y+=17}
    }
   }
   await pause()
  }
  // Rows of any length flow onto the next page. Keep regular records together
  // and repeat the heading, date scope and column titles after each break.
  function grid({name,count,caption,color,xs,headers,compact=false,following=false,breakdown=''}){
   const cols=xs.map((x,i)=>(xs[i+1]??A)-x-8)
   const z=compact?9.3:10,lead=compact?11.7:13,base=compact?8:7
   function start(continued=false){
    const inline=following&&!continued&&y+120<=BOTTOM
    if(!inline)add(part.o.dev?'發展明細':'工程明細')
    const head=name+'   /   '+count+' 筆'+(continued?'（續）':'')
    txt(head,L,y+(inline?25:20),inline?15:21,color)
    txt(caption,L,y+(inline?42:43),9.8,muted)
    y+=inline?51:56
    if(breakdown&&!continued){
     // Keep each work type and its count on the same line.
     const lines=[]
     let line=''
     for(const tag of breakdown.split('、')){
      const candidate=line?line+'、'+tag:tag
      if(line&&font.widthOfTextAtSize(safe(candidate),10)>A){
       lines.push(line)
       line=tag
      }else line=candidate
     }
     if(line)lines.push(line)
     for(const line of lines){
      txt(line,L,y+8,10,color)
      y+=14
     }
     y+=5
    }
    rect(L,y,A,24,ink)
    headers.forEach((s,i)=>txt(s,L+xs[i],y+16,9.8,'FFFFFF',cols[i]))
    y+=24
   }
   start()
   return (index,fields,{href='',target=2,highlight=false}={})=>{
    const blocks=fields.map((v,j)=>(Array.isArray(v)?v:[v]).flatMap(s=>wrap(s,cols[j],z)))
    const lines=Math.max(1,...blocks.map(b=>b.length))
    if(y+base+lead*lines>BOTTOM&&y>150)start(true)
    for(let offset=0;offset<lines;){
     let n=Math.min(lines-offset,Math.floor((BOTTOM-y-base)/lead))
     if(n<1){start(true);continue}
     let h=base+lead*n
     if(highlight||!(index%2))rect(L,y,A,h,highlight?'D6F3E9':'F2F6F5')
     blocks.forEach((rows,j)=>{
      const x=L+xs[j],c=href&&j===target?teal:j===0?muted:j===1?color:ink
      rows.slice(offset,offset+n).forEach((s,k)=>txt(s,x,y+base/2+lead*(k+.78),z,c,cols[j]))
      if(j===target&&href&&offset<rows.length)link(x,y,cols[j],h,href)
     })
     y+=h;offset+=n
     if(offset<lines)start(true)
    }
   }
  }
  const seq=i=>String(i+1).padStart(2,'0')
  const report=async(i,n)=>{
   if(i%32===0){progress('正在排版 '+(i+1)+' / '+n);await pause()}
  }
  async function works(){
   const {d,o}=part
   const end=new Date(Date.parse(d.t)+7*86400000).toISOString().slice(0,10)
   const soon=['now','end'].includes(o.time)
   let had=false
   for(const kind of ['permits','cnp','eia']){
    const rows=d.records.filter(r=>r.k===kind)
    if(!rows.length)continue
    const eia=kind==='eia',noise=kind==='cnp'
    const name=eia?'環評登記另列':noise?'施工噪音許可證':'挖掘准許證'
    const asOf=(d.sources||[]).find(s=>s.startsWith(eia?'環評':noise?'噪音':'挖掘'))||''
    const caption=eia?asOf+'   ·   包括歷史登記，不套用有效期，不計入許可宗數。':
     [asOf,d.subtitle,'同證分段依結束日排列'+(soon?'，淺綠底為 '+interval(d.t,end)+' 到期。':'。')].filter(Boolean).join('   ·   ')
    const tags=d.summary?.types?.[kind]||[]
    const filter=kind==='permits'&&o.workMask&&window.Work59?'挖掘篩選 · '+Work59.text(o.workMask)+' ｜ ':''
    const breakdown=filter+(tags.length?(noise?'噪音類別　':'挖掘工種（同證可重疊）　')+
     tags.map(t=>t.name+' '+t.count).join('、'):'')
    const row=grid({name,count:rows.length,caption,breakdown,color:eia?teal:noise?plum:orange,following:eia&&had,
     xs:eia?[8,43,162,390]:[8,43,167,307,420],
     headers:eia?['序號','登記編號','項目名稱','登記及狀態']:['序號','證號','工程類別',noise?'生效日期':'工期開始',noise?'到期日期':'工期結束']})
    for(const [i,item]of rows.entries()){
     await report(i,rows.length)
     const [token,...words]=String(item.name).split('　')
     if(eia){row(i,[seq(i),token,words.join(' '),item.sub]);continue}
     const intervals=[...new Set((item.sections||[]).map(s=>s.end+'|'+s.start))].sort().map(s=>s.split('|'))
     row(i,[seq(i),item.id||token,item.kind||words.join(' '),intervals.map(a=>a[1]),intervals.map(a=>a[0])],
      {highlight:soon&&item.order>=d.t&&item.order<=end})
    }
    had=true
   }
  }
  async function projects(){
   const {d,ctx,o}=part
   const rows=d.records.filter(a=>a.k!=='railStation'&&a.k!=='railLine')
   const rail=d.rail
   if(rows.length){
    const row=grid({name:'發展紀錄',count:rows.length,color:teal,compact:true,xs:[8,40,103,398],
     caption:d.subtitle+'   ·   同址可有多筆紀錄。綠色項目名稱可前往來源。年期屬預測。',headers:['序號','類別','地點或合約名稱','已收錄進度']})
    for(const [i,r]of rows.entries()){
     await report(i,rows.length)
     const meta=ctx.rows[i]||{}
     const units=o.units&&['ho','ha'].includes(meta.origin)&&Number.isInteger(meta.flats)&&meta.flats>0?'約 '+meta.flats+' 伙':''
     // The same site and title may appear at several approval stages.
     const id=/^p-[a-f0-9]{24}$/.test(meta.pid)?'ID '+meta.pid:''
     row(i,[seq(i),categories[meta.category]||'其他',[r.name,id],[r.sub,units]],{href:source(meta.url)})
    }
   }
   if(!o.rail||!rail||rail.status==='off')return
   if(!rows.length&&!rail.items.length)return
   const stamp=[rail.checked&&'核對 '+rail.checked.slice(0,10),'© OpenStreetMap contributors',rail.stamp?.slice(0,10)].filter(Boolean).join('   ·   ')
   const missing=rail.missing?'   ·   全港另有 '+rail.missing+' 項位置待核。':''
   if(rail.items.length){
    const row=grid({name:'未來鐵路另列',count:rail.items.length,color:rose,following:!!rows.length,
     xs:[8,43,219,358],headers:['序號','鐵路項目','進度及目標','圈內示意位置'],
     caption:stamp+'   ·   直線距離，並非實際步行距離。'+missing})
    for(const [i,r]of rail.items.entries()){
     await report(i,rail.items.length)
     const at=r.stations.map(a=>a.name.replace(/站$/,'')+'站  '+metre(a.distance))
     if(Number.isFinite(r.distance))at.push('走線最近  '+metre(r.distance))
     const timing=r.year?r.year+' 年 '+(r.milestone||'目標年期'):'年期待定'
     row(i,[seq(i),r.name,[phases[r.phase]||'階段待核',timing],at],{href:source(r.source),target:1})
    }
   }else{
    if(y+55>BOTTOM)add('發展明細')
    txt('未來鐵路',L,y+26,14,rose)
    txt(rail.status==='unavailable'?'未能載入鐵路資料，請稍後再查。':'已定位資料中未見符合項目。'+missing,L,y+45,10,muted)
   }
  }
  for(part of parts){
   progress(part.o.dev?'正在製作未來發展圖':'正在製作工程影響圖')
   await cover()
   if(!part.brief)await(part.o.dev?projects():works())
  }
  const pages=pdf.getPages()
  for(const [i,p]of pages.entries()){
   page=p
   txt(seq(i)+' / '+seq(pages.length-1),R,37,10.5,teal,70,true,true)
  }
  progress('正在儲存 '+pages.length+' 頁 PDF')
  await pause()
  const result=await pdf.save({objectsPerTick:35})
  check()
  return result
 }
 return {generate}
})()
