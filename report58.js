// On-demand A4 reports. Only consume the already filtered public rows and the
// standalone summary renderer. Do not serialise application or browser state.
window.Report58=(()=>{
 'use strict'
 const W=595.28,H=841.89,L=32,R=W-L,A=R-L
 const ink='103942',teal='006D64',muted='466267',rose='A0254B',orange='A94612',plum='723D80'
 const phases={study:'研究中',plan:'規劃及設計',approved:'已批准',build:'建設中'}
 const categories={ho:'房委會',ha:'房協',bd:'樓宇',de:'供地',ac:'公共建築',ce:'基建',rd:'道路',walk:'行人設施',noise:'隔音屏障',water:'供水工程'}
 const site='https://perryamos941-tech.github.io/hk-urban-atlas/'
 const clean=v=>String(v??'').replace(/[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/g,' ').replace(/\u00ad/g,'').replace(/[\ue000-\uf8ff]/g,'[原文缺字]').replace(/\s+/gu,' ').trim()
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
 const projectURL=(part,id)=>returnURL(part)&&!part.ctx.privateArea&&/^p-[a-f0-9]{24}$/.test(id)
  ?site+'#atlas='+btoa(JSON.stringify({id})).replaceAll('+','-').replaceAll('/','_'):''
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
  // Resolve internal document links after the target rows have paginated.
  const jumps=[],targets=new Map()
  let page,part,y,bottom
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
  function add(name,cover=false){
   check()
   page=pdf.addPage([W,H])
   for(let i=0;i<3;i++)rect(L+9*i,i===1?28:25,6,13,teal)
   txt('HK URBAN ATLAS',L+32,37,11,ink,125,true)
   const area=label(part)
   txt((Array.from(area).length>20?Array.from(area).slice(0,12).join('')+'…  /  '+area.split('  /  ').at(-1):area)+'    ·    '+name,L+145,37,10,muted,A-368)
   txt(generated,R-65,37,11,teal,143,false,true)
   rect(L,50,A,.7,'A9C8BF')
   // A summary cover has no baked-in attribution. Its searchable footer
   // replaces the image credits. A non-summary snapshot retains its own.
   const {d,o}=part,embedded=cover&&!o.pdfCover
   const credits=embedded?[]:(d.credits||[]).flatMap(s=>wrap(s,A,8.6))
   const stamp=embedded?'':'篩選基準日 '+d.t+'   ·   '
   const dates=embedded?'':'   ·   資料日期　'+(d.sources||[]).join('  /  ')
   // An extra source date must not shrink the whole footer. Give every
   // component a line when necessary, then reserve that space above it.
   const stamps=wrap(stamp+'HK Urban Atlas '+version+dates,A-59,9)
   const warnings=wrap((d.warnings||[]).join('   /   '),A-12,9.5)
   const bar=816-(credits.length+stamps.length-1)*12
   bottom=Math.min(embedded?796:752,bar-16)-(warnings.length?warnings.length*13+6:0)
   if(warnings.length){
    rect(L,bottom+1,A,warnings.length*13+4,'FFF0DB')
    warnings.forEach((s,i)=>txt(s,L+6,bottom+12+i*13,9.5,'883810',A-12))
   }
   rect(L,bar-14,A,.7,'A9C8BF')
   stamps.forEach((s,i)=>txt(s,L,bar+i*12,9,muted,A-59))
   txt('開啟原站',R,bar,10,teal,55,false,true)
   link(R-52,bar-11,52,14,site)
   credits.forEach((s,i)=>{
    const top=bar+(i+stamps.length)*12
    txt(s,L,top,8.6,muted)
    if(s.includes('openstreetmap.org/copyright'))link(L,top-9,A,12,'https://www.openstreetmap.org/copyright')
    if(s.includes('portal.csdi.gov.hk'))link(L,top-9,A,12,'https://portal.csdi.gov.hk/csdi-webpage/doc/TNC')
   })
   y=cover?59:62
  }
  async function cover(){
   const {d,o,brief}=part
   add(o.dev?'未來發展總覽':'工程影響總覽',true)
   const raw=await part.cover()
   check()
   const img=await pdf.embedPng(raw)
   const url=returnURL(part),summary=d.summary||{}
   const filter=!o.dev&&o.permits&&o.workMask&&window.Work59?Work59.text(o.workMask):''
   const extra=d.extra511
   const first=extra?.rows[0],slopeOnly=!o.dev&&extra&&!o.permits&&!o.cnp&&!o.eia
   const filters=[d.subtitle,filter&&'挖掘篩選 · '+filter,!o.dev&&o.eia&&d.eiaScope&&'環評 · '+d.eiaScope,
    extra?.label&&!slopeOnly&&'另列 · '+extra.label,extra?.note].filter(Boolean).join('   ·   ')
   const filterLines=wrap(filters,A-118,9.5)
   const highlights=o.pdfCover&&!o.dev?(summary.highlights||[]).filter(r=>r.code&&r.k!=='eia').slice(0,2):[]
   const caveat=slopeOnly?'斜坡按資料快照列出，完成時間表可變。位置僅供參考，並非即時危險評估。':
    o.dev?'年期為預測。鐵路位置為示意，距離為直線。不計規劃申請線索。':
    '* 街名屬推算，位置僅供參考。直線量至申報範圍或噪音代表點。許可期內未必每日施工。環評另列。'
   const extraLines=extra?wrap([extra.summary,first&&'最近 '+first.code,first?.label,first?.where,first?.dates].filter(Boolean).join(' · '),A-100,9.6):[]
   const extraHeight=extraLines.length?extraLines.length*12+9:0
   const reserve=highlights.length*21+extraHeight+filterLines.length*12+(o.pdfCover?19:0)+12
   const size=img.scaleToFit(A,bottom-y-reserve),u=L+(A-size.width)/2
   page.drawImage(img,{x:u,y:H-y-size.height,width:size.width,height:size.height})
   if(url)link(u,y,size.width,size.height,url)
   y+=size.height+6
   for(const r of highlights){
    const section=r.displaySection||r.nearSection||r.sections?.[0]
    const dates=section?interval(section.start,section.end):''
    const color=r.k==='cnp'?plum:orange
    rect(L,y,A,20,r.kind?.includes('撞擊式打樁')?'FFF1D9':'EEF5F2')
    txt(r.code,L+6,y+14,10,color,31,true)
    txt(r.id,L+43,y+14,10,color,88)
    txt(r.where,L+139,y+14,10,ink,82)
    txt((r.k==='cnp'?'有效期 ':'工期 ')+dates+(r.sections?.length>1?'（分段）':''),L+228,y+14,10,ink,214)
    if(!brief){
     txt('查看明細  >',R-7,y+14,10,teal,73,false,true)
     jumps.push({page,code:r.code,top:y})
    }
    y+=21
   }
   if(extraHeight){
    rect(L,y,A,extraHeight-1,'E4EFF4')
    extraLines.forEach((s,i)=>txt(s,L+6,y+14+12*i,9.6,ink,A-100))
    if(first&&!brief){
     txt('查看明細  >',R-7,y+14,10,teal,73,false,true)
     jumps.push({page,code:first.code,top:y,height:extraHeight-1})
    }
    y+=extraHeight
   }
   y+=12
   txt(url?'開啟原站相同篩選':'未附位置連結',R,y,10,url?teal:muted,112,false,true)
   if(url)link(R-107,y-11,107,14,url)
   for(const line of filterLines){txt(line,L,y,9.5,ink,A-118);y+=12}
   if(o.pdfCover)txt(caveat,L,y+3,9.2,muted)
   await pause()
  }
  // Keep document navigation separate from the two cover links and stable
  // public map URLs. Native PDF bookmarks work offline and do not contain
  // the centre, user data or a URL. Resolve their targets after pagination.
  const toc=[]
  function bookmark(parent,title,top=y){
   const item={title,page,top,children:[]}
   ;(parent?parent.children:toc).push(item)
   return item
  }
  function writeOutline(){
   if(pdf.getPageCount()<2)return
   const {PDFName}=window.PDFLib
   const db=pdf.context,root=db.nextRef()
   function children(parent,items){
    const refs=items.map(()=>db.nextRef())
    let count=items.length
    items.forEach((entry,i)=>{
     const item={Parent:parent,Title:PDFHexString.fromText(clean(entry.title)),
      Dest:[entry.page.ref,'XYZ',0,H-Math.max(0,entry.top-12),null]}
     if(i)item.Prev=refs[i-1]
     if(i+1<refs.length)item.Next=refs[i+1]
     if(entry.children.length){
      const sub=children(refs[i],entry.children)
      Object.assign(item,sub)
      count+=sub.Count
     }
     db.assign(refs[i],db.obj(item))
    })
    return {First:refs[0],Last:refs.at(-1),Count:count}
   }
   db.assign(root,db.obj({Type:'Outlines',...children(root,toc)}))
   pdf.catalog.set(PDFName.of('Outlines'),root)
  }
  // Reorder the view only. E.g. X04 still points to its original certificate
  // even when the water group is printed before X01. Multi-trade permits
  // keep all their tags, but are assigned to one group only.
  function buckets(rows,key,order=[]){
   const sets=new Map()
   for(const [i,r] of rows.entries()){
    const name=key(r,i)||'其他'
    if(!sets.has(name))sets.set(name,{name,rows:[]})
    sets.get(name).rows.push({r,i})
   }
   const rank=a=>order.includes(a.name)?order.indexOf(a.name):order.length
   return [...sets.values()].sort((a,b)=>rank(a)-rank(b)||b.rows.length-a.rows.length)
  }
  function trade(row,mask){
   const schema=window.Work59
   const ids=row.tags||[]
   const id=ids.find(k=>schema?.keys.some((key,i)=>k===key&&(mask&(1<<i))))||ids[0]
   return schema?.names[id]||row.kind||'其他挖掘'
  }
  // One noise class can contain hundreds of certificates. Divide it into
  // non-overlapping distance bands and retain expiry order within each.
  function bands(group){
   if(group.rows.length<30)return [group]
   const labels=['500 米內','超過 500 米至 1 公里','超過 1 至 2 公里','超過 2 至 3 公里','超過 3 公里','距離待核']
   const slices=labels.map(band=>({name:group.name,band,rows:[],parent:group}))
   for(const item of group.rows){
    const d=item.r.distance
    slices[!Number.isFinite(d)?5:d<=500?0:d<=1000?1:d<=2000?2:d<=3000?3:4].rows.push(item)
   }
   const nonempty=slices.filter(g=>g.rows.length)
   return nonempty.length>1?nonempty:[group]
  }
  // Repeat the headings and the active category on every page. Keep the
  // section title and group banner with their first record, even when a
  // second section shares the previous one's last page.
  function grid({name,count,caption,color,xs,headers,compact=false,following=false,groups=[],note='',tip=''}){
   const cols=xs.map((x,i)=>(xs[i+1]??A)-x-8)
   const z=compact?9.5:10,lead=compact?12:13,base=compact?7:8
   const captionLines=wrap(caption,A,9.8)
   const notes=wrap(note,A,9.4)
   const index=groups.length>=2&&groups.length<=18&&count>=20
   const indexCols=groups.some(g=>g.name.length>6)?3:4
   const indexH=index?Math.ceil(groups.length/indexCols)*19+6:0
   const tips=wrap(tip,A,9.5)
   const titleH=36+captionLines.length*13+notes.length*13
   const bannerH=24
   let section,active,filled=false
   function start(continued,firstH){
    const inline=!continued&&following&&y+titleH+24+indexH+tips.length*13+firstH<=bottom
    if(!inline)add(part.o.dev?'發展明細':'工程明細')
    const head=name+'   /   '+count+' 筆'
    if(!continued)section=bookmark(null,head)
    txt(head+(continued?'（續）':''),L,y+(inline?23:19),inline?16:20,color)
    if(!continued&&groups.length>1)txt('可用 PDF 書籤跳到各類',R,y+19,9.4,muted,132,false,true)
    y+=36
    for(const s of captionLines){txt(s,L,y,9.8,muted);y+=13}
    for(const s of notes){txt(s,L,y,9.4,muted);y+=13}
    if(!continued){
     for(const s of tips){txt(s,L,y,9.5,color);y+=13}
     if(index){
      // A small page locator for print and viewers without bookmark UI.
      // Fill in the page numbers as each group reaches its final position.
      const step=A/indexCols
      groups.forEach((g,i)=>{
       const x=L+i%indexCols*step,t=y+19*Math.floor(i/indexCols)
       rect(x,t,step-3,17,'EDF4F2')
       txt(g.name+' '+g.rows.length,x+5,t+12,9.6,ink,step-49)
       g.locator={page,x:x+step-8,top:t+12}
      })
      y+=indexH
     }
    }
    rect(L,y,A,24,ink)
    headers.forEach((s,i)=>txt(s,L+xs[i],y+16,9.8,'FFFFFF',cols[i]))
    y+=24
    filled=false
    active=null
   }
   function banner(group){
    const parent=group.parent||group
    const title=parent.name+' · '+parent.rows.length+' 筆'
    const band=group.band&&group.band+' · '+group.rows.length+' 筆'
    const cont=!!group.mark
    if(!parent.mark){
     parent.mark=bookmark(section,title)
     if(parent.locator){
      const loc=parent.locator,here=page,n=pdf.getPageCount()
      page=loc.page
      txt('頁 '+n,loc.x,loc.top,9.2,color,35,false,true)
      page=here
     }
    }
    if(band&&!cont)group.mark=bookmark(parent.mark,band)
    rect(L,y,A,bannerH,'E3EFED')
    rect(L,y,4,bannerH,color)
    txt(title+(cont?'（續）':''),L+10,y+16,11.7,color,band?301:A-20)
    if(band)txt(band,R-8,y+16,10.5,ink,202,false,true)
    else if(group.overlap)txt(group.overlap,R-8,y+16,9.8,muted,292,false,true)
    y+=bannerH
    active=group
   }
   return (index,fields,{href='',target=2,highlight=false,piling=false,code='',project='',group}={})=>{
    const blocks=fields.map((v,j)=>(Array.isArray(v)?v:[v]).flatMap(s=>wrap(s,cols[j],z)))
    const lines=Math.max(1,...blocks.map(b=>b.length))
    const firstH=base+lead*lines+(group?bannerH:0)
    if(!section)start(false,firstH)
    if(filled&&y+base+lead*lines+(group&&active!==group?bannerH:0)>bottom)start(true)
    for(let offset=0;offset<lines;){
     if(group&&active!==group)banner(group)
     const n=Math.min(lines-offset,Math.floor((bottom-y-base)/lead))
     if(n<1)throw Error('報告欄首超出可列印範圍')
     const h=base+lead*n
     if(!offset&&code)targets.set(code,{page,top:y})
     if(highlight||piling||!(index%2))rect(L,y,A,h,highlight?'D6F3E9':piling?'FFF1D9':'F2F6F5')
     if(piling){
      rect(L+xs[2]-3,y,cols[2]+6,h,'FFE1AB')
      rect(L,y,3,h,'B85313')
     }
     blocks.forEach((rows,j)=>{
      const x=L+xs[j],c=piling&&j===2?'763108':href&&j===target?teal:j===0||j===1?color:ink
      rows.slice(offset,offset+n).forEach((s,k)=>txt(s,x,y+base/2+lead*(k+.78),z,c,cols[j]))
      if(j===0&&project&&!offset)link(x,y,cols[j],h,project)
      if(j===target&&href&&offset<rows.length)link(x,y,cols[j],h,href)
     })
     if(offset&&blocks[0].length<=offset)txt(blocks[0][0]+' 續',L+xs[0],y+base/2+lead*.78,z,color,cols[0])
     y+=h;offset+=n;filled=true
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
    const caption=eia?[asOf,d.eiaScope||'全部登記年份','年份按登記編號。不套用有效期，不計入許可宗數。'].join('   ·   '):
     [asOf,d.subtitle,soon?'淺綠底為 '+interval(d.t,end)+' 到期。':''].filter(Boolean).join('   ·   ')
    const note=eia?d.summary?.eiaLabel:noise?'距離按許可證代表點計算，地址為簡稱。橙色標示撞擊式打樁，許可期內未必每日施工。':
      '* 街名屬推算。距離按最近申報範圍計算。同證分段依結束日排列，工期內未必每日施工。'
    const filter=kind==='permits'&&o.workMask&&window.Work59?'挖掘篩選 · '+Work59.text(o.workMask)+'。':''
    const year=Number(d.t.slice(0,4))
    const ages=[(year-4)+'–'+year+' 年登記',(year-9)+'–'+(year-5)+' 年登記',(year-10)+' 年及以前登記','年份待核']
    const when=r=>ages[!r.regYear?3:r.regYear>year-5?0:r.regYear>year-10?1:2]
    const groups=eia?buckets(rows,when,ages):noise?buckets(rows,r=>r.kind,['撞擊式打樁工程']):
     buckets(rows,r=>trade(r,o.workMask),d.summary?.types?.permits?.map(t=>t.name))
    if(eia)for(const g of groups)g.rows.sort((a,b)=>b.r.regYear-a.r.regYear)
    if(kind==='permits')for(const g of groups){
     const total=d.summary?.types?.permits?.find(t=>t.name===g.name)?.count
     if(total>g.rows.length)g.overlap='涉及'+g.name+'共 '+total+' 筆，其中 '+(total-g.rows.length)+' 筆列於其他工種'
    }
    const cuts=noise?groups.flatMap(bands):groups
    const tip=eia?'':noise?(cuts.length>groups.length?'大類再按距離分組，各組按到期日排列。':'各類按到期日排列。'):
     filter+'同證只列一次，按首個工種分類，已選工種優先。總覽可重複計入不同工種。'
    const row=grid({name,count:rows.length,caption,note,groups,tip,color:eia?teal:noise?plum:orange,following:eia&&had,
     compact:true,xs:eia?[8,47,143,345]:noise?[6,42,130,205,316,393]:[6,42,108,197,316,393],
     headers:eia?['編號','登記編號','項目名稱','登記及狀態']:['編號','證號','工程類別',noise?'地點簡稱':'位置參考','方向及直線距離',noise?'有效期（生效至到期）':'工期（開始至結束）']})
    let printed=0
    for(const group of cuts)for(const {i,r:item}of group.rows){
     await report(printed++,rows.length)
     const [token,...words]=String(item.name).split('　')
     if(eia){row(printed,[item.code||'E'+seq(i),token,words.join(' '),item.sub],{group});continue}
     // Keep a start/end pair on the same line, also when a permit's sections
     // differ only by their work period. Never infer a single combined range.
     const sections=(item.sections||[]).slice().sort((a,b)=>a.end.localeCompare(b.end)||a.start.localeCompare(b.start))
     const dates=sections.map(s=>s.start+' 至 '+s.end)
     const code=item.code||(noise?'N':'X')+seq(i)
     const where=item.where||'距離待核'
     const kindName=item.kind||words.join(' ')
     row(printed,[code,item.id||token,kindName,[item.location||'未列街名',sections.length>1?sections.length+' 個分段':''],where,dates],
      {group,code,piling:noise&&kindName.includes('撞擊式打樁'),highlight:soon&&item.order>=d.t&&item.order<=end})
    }
    had=true
   }
  }
  async function projects(){
   const {d,ctx,o}=part
   const rows=d.records.filter(a=>a.k!=='railStation'&&a.k!=='railLine')
   const rail=d.rail
   if(rows.length){
    const canLink=returnURL(part)&&!ctx.privateArea
    const list=window.Dev510?.grouped?Dev510.grouped(rows):rows
    const groups=buckets(list,(r,i)=>categories[ctx.rows[r.dev510?.sourceIndex??i]?.category]||'其他',Object.values(categories))
    const row=grid({name:'發展紀錄',count:rows.length,groups,color:teal,compact:true,xs:[6,47,110,357],
     caption:d.subtitle+'   ·   同名紀錄可屬不同工程。'+(canLink?'按編號開啟地圖，':'')+'按綠色名稱查閱來源。年期屬預測。',
     headers:['編號','類別','地點或合約名稱','進度及日期']})
    let printed=0
    for(const group of groups)for(const {i,r}of group.rows){
     await report(printed++,list.length)
     const view=r.dev510||{}
     const meta=ctx.rows[view.sourceIndex??i]||{}
     const units=o.units&&['ho','ha'].includes(meta.origin)&&Number.isInteger(meta.flats)&&meta.flats>0?'約 '+meta.flats+' 伙':''
     const dates=view.dates?.length?view.dates:[view.date||r.sub]
     const selected=ctx.mapFilters?.f
     const tags=selected?.startsWith('f511-')&&window.Fac511?.tags?Fac511.tags(meta,selected):[]
     const kind=[categories[meta.category]||'其他',...tags]
     row(printed,[view.code||'D'+seq(i),kind,[view.name||r.name,view.group],[...dates,units]],
      {group,href:source(meta.url),project:projectURL(part,meta.pid)})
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
    if(y+55>bottom)add('發展明細')
    txt('未來鐵路',L,y+26,14,rose)
    txt(rail.status==='unavailable'?'未能載入鐵路資料，請稍後再查。':'已定位資料中未見符合項目。'+missing,L,y+45,10,muted)
   }
  }
  // Extra layers are independent of permit, development and rail counts.
  // Only print the exact nearby rows selected for this particular cover.
  async function supplements(){
   const extra=part.d.extra511
   if(!extra?.rows.length)return
   const {rows}=extra,dev=part.o.dev
   const name=dev?'土地與預售另列':'政府斜坡加固另列'
   const note=dev?'地點按代表點或簡化公告範圍。簽契、收地或預售都不代表動工。':
    '按斜坡編號列出，同一合約可包括多個斜坡。完成時間表可變，並非即時危險評估。'
   const groups=buckets(rows,r=>dev?r.label:r.contract?'合約 '+r.contract:'合約待核')
   const caption=[extra.label,extra.note,...(part.d.periods||[]).filter(p=>p.includes('紀錄至')),'各組按直線距離排列。按綠色類別查閱來源。'].filter(Boolean).join(' · ')
   const row=grid({name,count:rows.length,groups,color:'205B78',compact:true,
    xs:[6,44,119,317,393],headers:['編號','類別',dev?'地點、地段及用途':'斜坡、地點及合約','方向及距離',dev?'紀錄日期及年期':'工程時間表及核對日'],
    caption,note})
   let printed=0
   for(const group of groups)for(const {r}of group.rows){
    await report(printed++,rows.length)
    const lot=r.lot&&!r.location?.includes(r.lot)?r.lot:''
    const place=[...new Set([r.title,r.location,lot,r.use,r.contract&&'合約 '+r.contract].map(clean).filter(Boolean))]
    const dates=[r.dates||'日期待核',r.asOf&&(r.stale?'沿用 ':'核對 ')+r.asOf]
    row(printed,[r.code,r.label,place,r.where||metre(r.distance),dates],
     {group,code:r.code,target:1,href:source(r.url)})
   }
  }
  for(part of parts){
   progress(part.o.dev?'正在製作未來發展圖':'正在製作工程影響圖')
   await cover()
   bookmark(null,part.o.dev?'未來發展總覽':'工程影響總覽',0)
   if(!part.brief){
    await(part.o.dev?projects():works())
    await supplements()
   }
  }
  for(const jump of jumps){
   const target=targets.get(jump.code)
   if(!target)throw Error('找不到工程明細')
   const annotation=pdf.context.obj({Type:'Annot',Subtype:'Link',Rect:[L,H-jump.top-(jump.height||20),R,H-jump.top],Border:[0,0,0],
    Dest:[target.page.ref,'XYZ',0,H-target.top+16,null]})
   jump.page.node.addAnnot(pdf.context.register(annotation))
  }
  writeOutline()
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
