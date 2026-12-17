// On-demand export. Only public geometry and labels are drawn, never map screenshots.
window.Poster41=(()=>{
 const ink='#0b3439',green='#007569',blue='#2455bc',violet='#823e85',orange='#b34c16',white='#fff'
 const colors={ho:blue,ha:blue,bd:violet,rd:orange,walk:orange,permits:orange,cnp:violet,eia:green,rail:'#b0274c'}
 const iso=t=>new Date(t).toISOString().slice(0,10),DAY=86400000
 const modes={now:'目前有效',7:'由今日起 7 日內有效',30:'由今日起 30 日內有效',90:'由今日起 90 日內有效',active:'工期內及未來 30 日',start0:'今日開始',start7:'未來 7 日開始',start30:'未來 30 日開始',start90:'未來 90 日開始',end:'今日至 7 日後到期',custom:'自訂日期'}
 const num=n=>n.toLocaleString('en-US')
 const developmentKind=r=>({ho:'房委會',ha:'房協',bd:'樓宇',rd:'道路',walk:'行人設施',ce:'基建',de:'供地',ac:'公共建築',noise:'隔音屏障',water:'供水工程'})[r?.category]||'其他'
 // Keep the same D/X/N/E codes as the image and PDF. Group the list only,
 // leaving the input array and ordering of legacy paged share links alone.
 function catalogue(d,ctx,o,renderRow,renderExtra){
  const bins=new Map(),extra=d.extra511
  const push=(name,html)=>{
   if(!bins.has(name))bins.set(name,[])
   bins.get(name).push(html)
  }
  function section(r){
   if(r.dev510)return developmentKind(ctx.rows[r.dev510.sourceIndex])
   if(r.k==='permits'){
    const id=r.tags.find(tag=>o.workMask & (1<<Work59.keys.indexOf(tag)))||r.tags[0]
    return '挖掘 · '+(Work59.names[id]||r.kind)
   }
   if(r.k==='cnp')return '噪音 · '+r.kind
   if(r.k==='eia')return '環評紀錄'
   return r.k==='railLine'?'未來鐵路走線':'未來鐵路站位'
  }
  const flat=o.layout==='all'
  d.records.forEach((r,i)=>push(flat?'按圖片編號':section(r),renderRow(r,i)))
  if(extra)for(const r of extra.rows)push(r.label,renderExtra(r))
  const priority=k=>k.includes('撞擊式打樁')?0:k.startsWith('挖掘')?1:k.startsWith('噪音')?2:3
  const list=[...bins].sort(([a,x],[b,y])=>priority(a)-priority(b)||y.length-x.length)
  const counts=list.map(([title,items])=>'<details class="category512"'+(list.length===1?' open':'')+'><summary>'+esc(title)+'<span>'+items.length+' 筆</span></summary>'+items.join('')+'</details>').join('')
  const hint=extra?'<small>'+esc(extra.summary+' · '+extra.label+'。'+extra.note)+'</small>':''
  return hint+(counts||'沒有符合條件的資料')
 }
 function range(k,t,a,b){
  const starts=k.startsWith('start'),days=starts?Number(k.slice(5)):0
  const x=k==='custom'?a:starts&&days?iso(Date.parse(t)+DAY):t
  const y=k==='custom'?b:iso(Date.parse(t)+(starts?days:k==='active'?30:k==='end'?7:(Number(k)||1)-1)*DAY)
  if(!x||!y||x>y||![x,y].every(s=>/^20\d\d-\d\d-\d\d$/.test(s)&&Number.isFinite(Date.parse(s))&&iso(Date.parse(s))===s))throw Error('請選擇正確日期，結束日不可早於開始日。')
  return {x,y,test:r=>!!r.start&&!!r.end&&r.start<=r.end&&r.start<=(k==='end'?t:y)&&r.end>=x&&(!starts||r.start>=x)&&(k!=='end'||r.end<=y)}
 }
 function state(r,t){
  const days=d=>(Date.parse(d)-Date.parse(t))/DAY
  return r.end<t?'已結束':r.start>t?days(r.start)+' 日後開始':r.end===t?'今日到期':'尚餘 '+days(r.end)+' 日'
 }
 // Independent requests share hash-verified caches but cannot abort visible map requests.
 async function roads([,y,x],m){
  const cells=[],seen=new Map(),indexes=new Map(),s=40
  if(!base.roadDate||m>5000)return []
  for(let i=Math.floor((x-m/52000)*s);i<=Math.floor((x+m/52000)*s);i++)
   for(let j=Math.floor((y-m/80000)*s);j<=Math.floor((y+m/80000)*s);j++){
    const n='net'+Math.floor(i/4)+'_'+Math.floor(j/4)
    if(assets[n])cells.push([n,'g40_'+i+'_'+j])
   }
  await Promise.all(Array.from({length:4},async()=>{
   while(cells.length){
    const [n,file]=cells.pop()
    if(!indexes.has(n))indexes.set(n,asset(n))
    const hashes=await indexes.get(n)
    if(hashes[file])for(const row of (await getAsset(file,hashes,rootURL)).lines)seen.set(row[0],row)
   }
  }))
  return [...seen.values()]
 }
 const counts=list=>{const out=new Map();for(const v of list)out.set(v,(out.get(v)||0)+1);return [...out].sort((a,b)=>b[1]-a[1])}
 // Keep stand-alone PNGs and text copies attributable even without a QR code.
 function credits({center,rows},o,extra){
  const providers=new Set()
  if(center[3]==='屋苑／地標')providers.add('數字政策辦公室')
  if(center[3]==='行政區')providers.add('民政事務總署')
  if(o.dev){
   for(const r of rows){
    const name=meta.policies?.[r.origin]?.provider
    if(name)providers.add(({房協:'香港房屋協會',房委會:'香港房屋委員會'})[name]||name)
   }
   if(o.rail){providers.add('路政署');providers.add('政府新聞處')}
  }else{
   if(o.permits)providers.add('路政署')
   if(o.cnp||o.eia)providers.add('環境保護署')
  }
  if(extra)providers.add(o.dev?'地政總署':'土木工程拓展署')
  return [
   '非官方整理'+(providers.size?' · '+[...providers].join('、'):''),
   '資料來源及知識產權　香港特別行政區政府、香港房屋協會（HKHS）及相關機構（如適用） · DATA.GOV.HK',
   'Common Spatial Data Infrastructure (CSDI) Portal · 條款 https://portal.csdi.gov.hk/csdi-webpage/doc/TNC',
   '© OpenStreetMap contributors · ODbL 1.0 · openstreetmap.org/copyright'
  ]
 }
 // These records never enter the development, permit or expiry totals.
 // Fetch only when explicitly selected. Do not export partial results as zero.
 async function supplement(ctx,o,t){
  const n=o.layer511||0
  const mask=o.dev?(n&255?n&767:0):n&256
  if(!mask)return null
  if(!window.Land511?.valid(mask))throw Error('請重新選擇附加圖層。')
  const rows=await Land511.nearby(mask,ctx.center,ctx.m,t)
  const stale=!!rows.stale,checked=rows.checked
  const label=Land511.label(mask)
  const scope=mask&512?'全部年份':mask===4?'預售待批不限日期':(mask&4?'近 365 日，預售待批不限日期':'近 365 日')
  const note=(o.dev?scope+'。土地紀錄不代表動工。':'按資料快照，另列進行中或待加固斜坡，不套用許可日期。')+(stale?'沿用較早資料。':'')
  const summary=(o.dev?'土地':'斜坡')+'另列 '+rows.length+' 筆'
  return {mask,rows,checked,stale,label,summary,note,scope:o.dev?scope:'快照 · 不限許可期'}
 }
 // Prefer the timestamp for this exact snapshot. A check, an observation
 // period and a successful fetch are different dates. Never infer a time
 // of day from a date-only observation, or use a later failed check.
 async function dates513(ctx,o,work,rail,extra){
  let health={}
  try{health=await ctx.load('health5')}catch{} // old offline snapshots
  const sources=[],periods=[],stale=new Map(),devDates=new Set()
  function stamp(s){
   if(!/^20\d\d-\d\d-\d\d(?:T\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:\d\d))?$/.test(s)||!Number.isFinite(Date.parse(s)))return ''
   if(s.length===10)return iso(Date.parse(s))===s?s:''
   return new Date(Date.parse(s)+28800000).toISOString().slice(0,16).replace('T',' ')
  }
  function add(key,label,source){
   const saved=health.recovery?.sources?.[key]
   // Excavation uses checked for the successful read. For CNP and EIA
   // this is an attempt date, never proof of a successful read.
   const day=stamp(source.ok||(key==='permits'?source.checked:''))
   const exact=stamp(source.okAt)
   const ok=day&&exact.startsWith(day)?exact:day
   const precise=stamp(saved?.ok)
   const matches=precise&&ok&&(precise.startsWith(ok)||ok.startsWith(precise))
   const last=matches&&precise.length>=ok.length?precise:ok
   if(source.stale||source.status==='fallback'||matches&&saved.status==='fallback'){
    const at=last||'日期待核'
    if(!stale.has(at))stale.set(at,[])
    stale.get(at).push(label)
   }
   return last
  }
  if(o.dev){
   const names={ho:'房委會',los:'附屬休憩用地',ha:'房協',bd:'樓宇',noise:'隔音屏障',de:'供地',ce:'基建',rd:'道路',walk:'行人設施',water:'供水',work:'工務',plan:'公共建築規劃'}
   // Include selected sources even in an empty radius. A failed refresh
   // must not turn a missing project into proof of no development.
   const layers=ctx.mapFilters?.l,origins=new Set(ctx.rows.map(r=>r.origin))
   const type=ctx.selection?.[0],when=ctx.selection?.[1]
   const scope=when==='land'?['de']:type==='交通'?['rd','walk']:type==='房屋'?['ho','ha','bd','de']:
    type==='私人住宅'?['bd']:['公屋','資助出售','混合或未分類'].includes(type)?['ho','ha']:null
   const subset=!scope&&origins.size&&(type&&type!=='全部'||ctx.mapFilters?.f)
   for(const [k,label]of Object.entries(names)){
    const src=meta.sources?.[k],key=k==='los'?'ho':k
    if(!src||layers&&!layers.includes(['plan','work'].includes(k)?'ac':key))continue
    if(scope&&!scope.includes(key)||subset&&!origins.has(key)||when==='eta'&&key==='de')continue
    const last=add(k,label,src)
    if(last)devDates.add(last)
    if(src.period)periods.push(label+'資料期 '+src.period)
   }
   const ds=[...devDates].sort()
   if(ds.length)sources.push('發展核對 '+ds[0]+(ds.length>1?' 至 '+ds.at(-1):''))
   if(rail.checked){
    add('rail-news','鐵路',{ok:rail.checked})
    sources.push('鐵路核對 '+rail.checked.slice(0,10))
   }
  }else for(const [k,label,src] of work){
   const last=add(k,label,src)
   sources.push(label+' '+(last||'日期待核'))
  }
  if(extra){
   const entries=health.inventory?.lines?.filter(r=>Land511.bits[r.id]&extra.mask)||[]
   const count=Array.from(stale.values()).flat().length
   for(const r of entries){
    const label=Land511.label(Land511.bits[r.id])
    add(r.id,label,r)
    if(r.period)periods.push(label+'紀錄至 '+r.period)
   }
   const name=o.dev?'土地':'斜坡'
   if(extra.stale&&Array.from(stale.values()).flat().length===count)add('',name,{ok:extra.checked,stale:true})
   sources.push(name+(extra.stale?'沿用 ':'核對 ')+(extra.checked||'日期待核'))
  }
  const warnings=[...stale].map(([when,names])=>'沿用 '+names.join('、')+' · 最後成功 '+when)
  return {sources,periods,warnings}
 }
 async function collect(ctx,o,network){
  const {center:[,y,x],m,rows,load,local}=ctx
  const t=o.asOf||currentHK(),period=range(o.dev||(!o.cnp&&!o.permits)?'now':o.time,t,o.a,o.b),records=[],work=[],legend=[]
  const project=r=>({name:r.title,g:r.g,c:colors[r.category]||green,sub:r.period?(r.origin==='de'?'供地 ':'預計落成 ')+r.period:stageName(r)})
  const groups=developmentKind
  let title,subtitle,metric,stats=[],detail=[],note
  if(o.dev){
   const housing=rows.filter(r=>['ho','ha'].includes(r.origin)&&Number.isInteger(r.flats)&&r.flats>0)
   const units=housing.reduce((n,r)=>n+r.flats,0)
   const dated=rows.filter(r=>r.period&&r.origin!=='de'),land=rows.filter(r=>r.period&&r.origin==='de')
   const f=ctx.mapFilters?.f
   const group=f?.startsWith('f511-')?window.Fac511?.label(f):''
   const facilities=counts(rows.flatMap(r=>group?Fac511.tags(r,f):Object.keys(r.facilities||{})))
   title='未來發展圖';metric=rows.length+' 項'
   subtitle=group?[group,ctx.filter==='目前地圖篩選'?'':ctx.filter].filter(Boolean).join(' · '):ctx.filter
   stats.push('預計落成 '+dated.length+' 項　供地 '+land.length+' 項　年期待定 '+(rows.length-dated.length-land.length)+' 項')
   if(o.units&&housing.length)stats.push('房委會／房協已披露 '+housing.length+' 項，約 '+num(units)+' 伙')
   if(o.fac&&facilities.length)stats.push(facilities.slice(0,3).map(([k,n])=>k+' '+n+' 項').join(' · '))
   for(const [name,n]of counts(rows.map(groups)))legend.push([name,n,project(rows.find(r=>groups(r)===name)).c])
   for(const r of rows)records.push(project(r))
   const byYear=counts(dated.map(r=>r.period)).sort((a,b)=>a[0].localeCompare(b[0]))
   if(o.timeline)for(const [year,n] of byYear){
    const list=dated.filter(r=>r.period===year),h=housing.filter(r=>list.includes(r))
    detail.push({name:year+'　預計落成 '+n+' 項'+(o.units&&h.length?'  ·  房屋約 '+num(h.reduce((v,r)=>v+r.flats,0))+' 伙':''),sub:list.map(r=>r.title).join('、'),members:list.map(r=>records[rows.indexOf(r)]),c:blue})
   }
   if(!detail.length)detail=records.slice()
   note='年期為預測，鐵路另列。不計規劃申請線索。位置僅供參考。'
  }else{
   title='工程影響圖'
   subtitle=o.permits||o.cnp?modes[o.time]+'　·　'+period.x+(period.y===period.x?'':' 至 '+period.y):'環評登記紀錄 · 包括歷史資料'
   if(!o.permits&&!o.cnp&&!o.eia&&!(o.layer511&256))throw Error('請至少選擇一個工程圖層。')
   const sets=await Promise.all(['permits','cnp','eia'].filter(k=>o[k]).map(async k=>[k,await local(k,y,x,m,k==='permits'&&o.workMask?r=>period.test(r)&&Work59.match(r,o.workMask):period.test),await load(k)]))
   for(const [k,raw,source]of sets){
    const batch=k==='eia'?raw.filter(r=>Share55.includeEIA(r,o.age510,t)):raw
    const name={permits:'挖掘准許證',cnp:'噪音許可證',eia:'環評'}[k]
    work.push([k,name,source])
    legend.push([name,batch.length,colors[k]])
    for(const r of batch){
     const sections=(r.sections||[r]).slice().sort((a,b)=>a.end.localeCompare(b.end)||a.start.localeCompare(b.start))
     const one=sections[0],extra=new Set(sections.map(s=>s.start+s.end)).size
     const tags=k==='permits'?[...new Set(sections.flatMap(s=>Work59.tags(s)))]:[]
     const desc=k==='permits'?[...new Set(sections.map(s=>Work59.label(s)))].join('、'):k==='cnp'?r.kind||'施工噪音':r.title||r.en
     const sub=k==='eia'?'登記 '+(r.reg?.match(/\d{4}$/)?.[0]||'年份未列')+' · '+r.status+' · 無有效期資料':
      (k==='permits'?'工期 ':'有效期 ')+one.start+' 至 '+one.end+' · '+state(one,t)+(extra>1?'（另有分段）':'')
     records.push({regYear:k==='eia'?Share55.eiaYear(r):0,id:k==='eia'?r.reg||r.id:r.id,tags,kind:desc,name:(k==='eia'?r.reg||r.id:r.id)+'　'+desc,g:r.g||[{type:'Point',coordinates:[r.x,r.y]}],c:colors[k],sub,k,order:one.end||'9999',sections})
    }
   }
   records.sort((a,b)=>a.order.localeCompare(b.order)||a.name.localeCompare(b.name))
   const codes={permits:0,cnp:0,eia:0}
   for(const r of records)r.code=({permits:'X',cnp:'N',eia:'E'})[r.k]+String(++codes[r.k]).padStart(2,'0')
   Geo510.decorate(records,ctx,await network)
   for(const r of records)if(r.k!=='eia'){
    // Distances and dates must refer to the same segment. The histogram
    // still uses the earliest end per ID across all qualifying segments.
    r.displaySection=r.nearSection||r.sections[0]
   }
   const permits=records.filter(r=>r.k!=='eia').length
   metric=records.length+' 筆'
   stats=['工期或有效期符合 '+permits+' 筆'+(o.eia?'　環評另列 '+(records.length-permits)+' 筆':''),'按證號去重，列最早到期分段。基準日 '+t]
   if(o.permits&&o.workMask)stats.push('挖掘篩選 · '+maskLabel(o.workMask))
   detail=records.slice()
   note='准許證不代表實際施工。環評含歷史紀錄，不套用日期。跨區未定位紀錄不計。位置僅供參考。'
  }
  if(o.dev)Dev510.decorate(records,ctx)
  const [rail,extra511]=await Promise.all([Rail58.collect(ctx,o),supplement(ctx,o,t)])
  const summary=o.dev?Snapshot58.development(ctx,records,rail):Snapshot58.works(records,period,o)
  if(o.dev&&o.rail){
   records.push(...Rail58.records(rail))
   if(rail.items.length)legend.push(['鐵路示意',rail.items.length,colors.rail])
   const [title]=Rail58.lines(rail)
   if(title&&o.layout!=='summary')stats.push('鐵路示意 · '+title)
  }
  if(o.layout==='summary'){
   metric=o.dev?summary.headline:(o.permits||o.cnp?summary.total+' 筆許可'+(o.eia?' · 環評另列 '+summary.eia+' 筆':''):summary.eia+' 筆環評')
  }
  if(extra511){
   const e=extra511
   if(!o.dev&&!o.permits&&!o.cnp&&!o.eia){
    metric=e.rows.length+' 筆斜坡'
    subtitle='斜坡加固 · 按資料快照'
    stats=[];note='合約可包括多個斜坡，位置僅供參考。'
    summary.headline='進行中或待加固斜坡 '+e.rows.length+' 筆'
    summary.note='完成時間按公布資料，未必代表目前施工。'
   }
  }
  const dates=await dates513(ctx,o,work,rail,extra511)
  const coverPeriods=dates.periods.filter(p=>p.includes('資料期'))
  if(coverPeriods.length)subtitle+='　·　'+coverPeriods.join(' / ')
  return {...Export58.issued(),...dates,extra511,eiaScope:Share55.eiaScope(o.age510,t),workMask:o.workMask||0,t,title,metric,subtitle,stats,detail,records,legend,note,period,rail,summary,credits:credits(ctx,o,extra511)}
 }
 const maskLabel=mask=>Work59.text(mask)
 function open(ctx){
  const {center,impact,saved}=ctx,initial=ctx
  let m=ctx.m,workMask=saved?.o.workMask??ctx.workMask??0,direct=!!ctx.directPdf
  const radii=[...new Set([500,1000,3000,5000,m])].sort((a,b)=>a-b)
  let asOf=saved?.day||currentHK(),dev=!impact,seq=0,file,network,page=saved?.page||0,outputURL,url,latestUrl
  const check=(id,title,yes=true)=>'<label><input type="checkbox" id="'+id+'41" '+(yes?'checked':'')+'>'+title+'</label>'
  // Freeze the map selection on entry; subsequent edits affect only this report.
  const inheritedLayers=saved?.o.layer511??window.Land511?.mask()??0
  const layer=(id,name)=>'<label><input type="checkbox" id="reportLayer'+id+'" data-mask511="'+id+'" '+(inheritedLayers&id?'checked':'')+'>'+name+'</label>'
  panel(direct?'一鍵 PDF':'一圖分享','<div id="post41"><div class="head55"><b id="place59">'+esc(center[0])+' · '+fmt(m)+'</b><button type="button" id="quick55" disabled>全螢幕</button><button type="button" id="change55">換地點</button></div>'+
   '<div id="radius59" role="group" aria-label="報告範圍">'+radii.map(r=>'<button type="button" data-metres="'+r+'">'+fmt(r)+'</button>').join('')+'</div>'+
   '<small id="scopeNote59" hidden></small>'+
   (ctx.privateArea?'<p class="warn55">圖中會顯示所選位置，連結會包含坐標。可改用附近公共地標再計算。</p>':'')+
   '<div class="grid41"><button id="dev41">未來發展圖</button><button id="work41">工程影響圖</button></div>'+
   '<div id="dates41"><div class="grid41"><select id="time41" aria-label="工程日期">'+['now','7','30','90','end','start0','start7','start30','start90','active','custom'].map(k=>opt(k,modes[k])).join('')+'</select>'+
   '<select id="workKind59" aria-label="挖掘工程類別"><option value="">全部挖掘工種</option></select></div>'+
   '<div class="grid41" id="custom41" hidden><input type="date" aria-label="開始日期" id="a41" min="2000-01-01" max="2099-12-31" value="'+asOf+'"><input type="date" aria-label="結束日期" id="b41" min="2000-01-01" max="2099-12-31" value="'+iso(Date.parse(asOf)+29*DAY)+'"></div></div>'+
   '<details id="settings55"><summary>版面、圖層與 QR Code</summary><div class="grid41"><select id="layout41" aria-label="圖片內容"><option value="summary">一圖總結</option><option value="all">逐組明細</option><option value="map">地圖版</option><option value="analysis">分析版</option></select><select id="size41" aria-label="圖片比例"><option value="p">直向 4:5</option><option value="w">橫向 16:9</option></select></div>'+
   '<div class="grid41" id="project41">'+check('units','住宅伙數')+check('fac','設施摘要')+check('timeline','落成年期表')+check('rail','未來鐵路及車站')+'</div>'+
   '<div class="grid41" id="layers41">'+check('permits','道路挖掘')+check('cnp','施工噪音')+check('eia','環評紀錄')+'<select id="age510" aria-label="環評登記年份"><option value="all">全部登記年份</option><option value="5">近 5 年登記</option><option value="10">近 10 年登記</option></select>'+layer(256,'斜坡加固')+'</div>'+
   '<small id="slopeNote511">斜坡按資料快照另列，不受許可日期篩選。</small>'+
   '<div id="landReport511"><b>土地及預售 · 另列</b><div class="grid41">'+layer(64,'契約修訂')+layer(128,'換地')+layer(1,'賣地')+layer(2,'收地等公告')+layer(4,'預售待批')+layer(8,'預售已批')+layer(16,'拒絕或撤回')+layer(32,'取消同意書')+'</div>'+layer(512,'包括較早紀錄')+'<small>預設近 365 日，預售待批不限日期。土地紀錄不代表動工。</small></div>'+
   check('qr','加入 QR Code 及分享文字連結',!ctx.privateArea)+
   '<small>日期包括首尾兩天。環評按登記年份另列，近年包括基準年，與實際工期無關。圖片及連結不含私人備註。連結包含中心坐標，關閉 QR 仍可從圖中辨認位置。</small></details>'+
   '<p id="restore55" class="warn55" hidden></p><button type="button" id="today55" hidden>用今日資料重算</button><p id="msg41" role="status"></p><button id="retry41" hidden>重新載入</button>'+
   '<div id="output41" hidden><div id="pages41" hidden><button id="prev41" aria-label="上一組">‹</button><strong id="page55"></strong><button id="next41" aria-label="下一組">›</button></div>'+
   '<button id="zoom41" aria-label="全螢幕查看分享圖" aria-expanded="false"><img id="img41" alt="分享圖預覽"></button>'+
   '<div id="commands55"><div class="grid41"><button id="send41">分享圖片</button><a id="save41">下載 PNG</a></div><p id="shareStatus41" role="status"></p></div>'+
   Export58.html+
   '<details id="links55"><summary>分享文字及地圖連結</summary><textarea readonly id="caption41" aria-label="摘要文字"></textarea><button id="copy41">複製分享文字</button>'+
   '<div id="linkOptions55"><div class="grid41"><button id="url41">複製相同篩選</button><button id="latest55">複製最新情況</button></div>'+
   '<small>連結含中心坐標。相同篩選保留基準日及組別。最新情況由開啟當日重算，從第一組開始，自訂日期改用當日有效。資料更新後結果可能不同，原圖保留發送時內容。</small></div>'+
   '<textarea readonly hidden id="link41" aria-label="地圖連結"></textarea></details>'+
   '<details><summary>查閱完整清單</summary><div id="list41"></div></details><details><summary>PDF 工具與字型授權</summary><a href="pdf58-licences.txt" target="_blank" rel="noopener noreferrer">查看授權文件</a></details></div><button id="back41">‹ 返回地區摘要</button></div>')
  const root=$('post41'),get=k=>root.querySelector('#'+k+'41')
  let preview
  const live=()=>root.isConnected&&pop.open
  const pdf=Export58.mount(root,collect,live),kind=$('workKind59')
  // Preserve a multi-selection from the layer panel or a recipient link.
  const age=$('age510')
  const years=saved?saved.o.age510:$('eE')?.checked?$('eYear')?.value:'all'
  if(years&&/^\d{4}$/.test(years))age.add(new Option(years+' 年登記',years))
  age.value=years||'all'
  age.onchange=()=>build()
  const inherited=workMask
  for(const k of Work59.keys)kind.add(new Option(Work59.names[k],k))
  kind.add(new Option('緊急工程','urgent'))
  if(inherited){
   if((inherited&(inherited-1))===0)kind.value=Work59.keys[Math.log2(inherited)]||'urgent'
   else{kind.add(new Option('已選 · '+maskLabel(inherited),'inherited'));kind.value='inherited'}
  }
  kind.onchange=()=>{
   workMask=kind.value==='inherited'?inherited:kind.value==='urgent'?1<<18:kind.value?1<<Work59.keys.indexOf(kind.value):0
   build()
  }
  if(direct){
   $('pdf58').hidden=true
   root.insertBefore($('pdf58'),$('dev41').parentElement)
  }
  if(!saved&&$('xpOn')?.checked){
   const k=$('xpTime').value,mode={due:'end',today:'start0',7:'start7',30:'start30',90:'start90',active:'active',now:'now'}[k]
   if(mode)get('time').value=mode
   else if(k==='custom'&&$('xpFrom').value&&$('xpTo').value){
    get('time').value=k;get('a').value=$('xpFrom').value;get('b').value=$('xpTo').value
   }else{
    $('scopeNote59').textContent='此時段只適用於主圖，報告暫按目前有效。'
    $('scopeNote59').hidden=false
   }
  }
  function cleanup(){
   pdf.reset()
   seq++;if(outputURL)URL.revokeObjectURL(outputURL)
   preview?.remove();watch.disconnect();pop.removeEventListener('close',close)
  }
  const watch=new MutationObserver(()=>{if(!root.isConnected)cleanup()})
  function close(){if(!pop.open)cleanup()}
  watch.observe(pop,{childList:true});pop.addEventListener('close',close)
  if(saved)for(const [id,value] of Object.entries(saved.o)){
   if(id==='workMask'||id==='age510'||id==='layer511')continue
   const el=get(id)
   if(el.type==='checkbox')el.checked=value
   else el.value=value
  }
  function layerMask(){
   let mask=0
   for(const box of root.querySelectorAll('[data-mask511]:checked'))mask|=Number(box.dataset.mask511)
   const all=$('reportLayer512')
   all.disabled=!(mask&255)
   if(all.disabled){all.checked=false;mask&=~512}
   return mask
  }
  const values=()=>({workMask,age510:age.value,layer511:layerMask(),...Object.fromEntries([...root.querySelectorAll('input[id$="41"],select[id$="41"]')].map(el=>[el.id.slice(0,-2),el.type==='checkbox'?el.checked:el.value]))})
  for(const button of $('radius59').children)button.onclick=()=>{
   const next=Number(button.dataset.metres)
   if(next===m)return
   m=next;network=null;build()
  }
  async function build(reset=true){
   if(reset)page=0
   const id=++seq
   if(reset)direct=false
   pdf.reset()
   $('pdf58').hidden=true
   if(outputURL)URL.revokeObjectURL(outputURL)
   outputURL=url=latestUrl=null
   get('save').removeAttribute('href');get('img').removeAttribute('src')
   $('place59').textContent=center[0]+' · '+fmt(m)
   for(const b of $('radius59').children)b.setAttribute('aria-pressed',+b.dataset.metres===m)
   file=null;get('output').hidden=true;get('retry').hidden=true
   get('work').setAttribute('aria-pressed',!dev);get('dev').setAttribute('aria-pressed',dev)
   get('project').hidden=!dev;get('layers').hidden=dev
   $('landReport511').hidden=!dev;$('slopeNote511').hidden=dev
   get('custom').hidden=get('time').value!=='custom'
   get('msg').textContent='整理資料及繪製圖片…'
   get('shareStatus').textContent=''
   const restricted=!!ctx.restricted
   get('qr').disabled=restricted
   const o={...values(),dev,wide:get('size').value==='w',page,asOf,qrLabel:'掃碼看相同篩選'}
   if(restricted)o.qr=false
   get('dates').hidden=dev||(!o.permits&&!o.cnp)
   kind.hidden=!o.permits;age.hidden=!o.eia
   $('quick55').disabled=true;$('today55').hidden=true
   if(!o.cnp&&!o.permits)o.time='now'
   if(o.time==='custom'&&dev){try{range(o.time,asOf,o.a,o.b)}catch{get('msg').textContent='請到工程影響圖設定有效的日期範圍。';return}}
   try{
    if(ctx.m!==m){
     const updated=m===initial.m?initial:await initial.forRadius(m)
     if(!live()||id!==seq)return
     ctx=updated
    }
    const mapNet=network??=roads(ctx.center,m).catch(()=>{if(network===mapNet)network=null;return []})
    const [d,net]=await Promise.all([collect(ctx,o,mapNet),mapNet,document.fonts.ready])
    if(!live()||id!==seq)return
    d.signature=Share55.stamp(d)
    const pg=Render55.paginate(ctx,o,d)
    const tag=pg.pages===1?'':'第 '+(pg.page+1)+' / '+pg.pages+' 組'
    page=o.page=pg.page
    url=restricted?'':Share55.encode(ctx,o,d,false)
    latestUrl=restricted?'':Share55.encode(ctx,o,d,true)
    const noCode=o.qr&&url.length>460
    if(noCode)o.qr=false
    const blob=await Render55.checkedPNG(()=>Render55.draw(ctx,o,d,net,url),()=>live()&&id===seq)
    if(!live()||id!==seq)return
    const filename='HK-Urban-Atlas-'+(dev?'development':'works')+'-'+m+'m-'+d.t+'-'+(page+1)+'-of-'+pg.pages+'.png'
    if(outputURL)URL.revokeObjectURL(outputURL)
    outputURL=URL.createObjectURL(blob)
    get('img').src=outputURL;get('save').href=outputURL;get('save').download=filename
    get('zoom').setAttribute('aria-label','全螢幕查看 '+center[0]+' '+d.title+' '+d.metric+' '+tag);get('img').alt=center[0]+' '+fmt(m)+' '+d.title+' '+d.metric+' '+tag
    if(typeof File==='function')file=new File([blob],filename,{type:'image/png'})
    get('pages').hidden=pg.pages<=1
    get('prev').disabled=page===0;get('next').disabled=page>=pg.pages-1
    $('page55').textContent=tag
    get('link').hidden=true;$('linkOptions55').hidden=restricted
    const original=saved&&m===initial.m&&workMask===(saved.o.workMask||0)&&!reset&&dev===saved.dev&&o.time===saved.o.time&&asOf===saved.day&&(!saved.custom||saved.latest||o.a===saved.o.a&&o.b===saved.o.b)
    const messages=[]
    if(original){
     const changed=saved.signature!==d.signature||parseInt(d.metric)!==saved.count
     messages.push(saved.latest?'按開啟當日重算'+(saved.custom?'，原自訂日期已改用目前有效。':'。'):'沿用原篩選 · 基準日 '+saved.original+'。')
     if(changed)messages.push('資料或結果已變，原為 '+saved.count+'，現為 '+d.metric+'。以原圖為準。')
     if(!saved.latest&&saved.page>=pg.pages)messages.push('原組別已不存在，顯示最後一組。')
    }
    if(restricted)messages.push('使用了個人化篩選，未加入地圖連結。')
    if(d.rail.status==='unavailable')messages.push('鐵路資料未能載入。可重新勾選鐵路再試。')
    if(d.warnings.length)messages.push(d.warnings.join('。')+'。可能未包括最新紀錄。')
    if(noCode)messages.push('連結過長，圖片不含 QR，請另複製連結。')
    if(!dev&&asOf!==currentHK())messages.push('日期按原基準日計。重新選日期可按今日計算。')
    $('restore55').textContent=messages.join(' ');$('restore55').hidden=!messages.length
    const details=pg.focus.map((r,i)=>{
     if(r.dev510)return r.dev510.code+'　'+r.dev510.name+' · '+r.dev510.date
     if(!r.displaySection)return (i+1)+'. '+r.name+' · '+r.sub
     const s=r.displaySection
     return [r.code+'　'+r.name,r.location,r.where,(r.k==='cnp'?'有效期 ':'工期 ')+s.start+' 至 '+s.end,
      r.sections.length>1?'另有分段，詳見清單':''].filter(Boolean).join(' · ')
    })
    if(!dev&&o.eia)details.push(d.summary.eiaLabel+' · '+d.eiaScope)
    if(!dev&&o.layout!=='map'&&(o.permits||o.cnp))details.push('直線距離按選點至申報範圍或噪音許可證代表點計算。* 街名屬推算。')
    const ex=d.extra511
    const extraLines=ex?[ex.summary+' · '+ex.label,...ex.rows.slice(0,2).map(r=>[r.code,r.label,r.title,r.where,r.dates].filter(Boolean).join(' · ')),ex.note]:[]
    const caption=['📍 '+center[0]+' · '+fmt(m)+' '+d.title+'｜'+d.metric,pg.pages>1?tag:'',...d.warnings,d.subtitle,...d.stats,...Snapshot58.lines(d,o),...Rail58.lines(d.rail).slice(o.layout==='summary'?0:1),...(o.layout==='map'?[]:details),...extraLines,d.note,'HK Urban Atlas · 基準日 '+d.t,'資料日期　'+d.sources.join(' / '),...d.periods.filter(p=>p.includes('紀錄至')),...d.credits,o.qr?url:'']
    get('caption').value=caption.filter(Boolean).join('\n')
    const info=(dev?d.t:d.period.x+(d.period.x===d.period.y?'':' 至 '+d.period.y))+' · '+(net.length?'按圖放大':m>5000?'大範圍示意':'街道暫缺，僅示意')
    get('msg').textContent=d.metric+' · '+info
    if(!dev&&o.permits&&o.workMask){
     const labels=[maskLabel(o.workMask)+' '+d.records.filter(r=>r.k==='permits').length+' 張']
     if(o.cnp)labels.push('另列噪音 '+d.records.filter(r=>r.k==='cnp').length+' 張')
     if(o.eia)labels.push('環評 '+d.summary.eia+' 筆')
     get('msg').textContent=labels.join(' · ')+' · '+info
    }
    if(!dev&&get('dates').hidden&&o.eia)get('msg').textContent=d.metric+' · 環評登記紀錄 · 不設有效期'
    if(ex&&(dev||o.permits||o.cnp||o.eia))get('msg').textContent+=' · '+ex.summary
    if(!dev&&o.eia&&d.summary.eia)get('msg').textContent=get('msg').textContent
     .replace(/環評(?:另列)? \d+ 筆/,d.summary.eiaLabel)
    get('list').innerHTML=catalogue(d,ctx,o,(r,i)=>{
     const v=r.dev510
     const name=v?.name||r.name
     const desc=v?[v.group,v.date,v.name!==r.name?'原名　'+r.name:'']:[r.location,r.where,
      r.k==='cnp'&&r.sections[0]?.title!==r.location?r.sections[0]?.title:'',
      ...(r.sections?.length>1?r.sections.map(s=>[s.section,s.start+' 至 '+s.end].filter(Boolean).join('　')):[r.sub])]
     return '<p data-share-order="'+i+'"'+(r.kind?.includes('撞擊式打樁')?' class="pile510"':'')+'><span>'+esc(v?.code||r.code||'')+'</span> <b>'+esc(name)+'</b><br>'+desc.filter(Boolean).map(esc).join('<br>')+'</p>'
    },r=>'<p><span>'+esc(r.code)+'</span> <b>'+esc(r.label+' '+r.title)+'</b><br>'+[r.location,r.where,r.use,r.contract,r.dates].filter(Boolean).map(esc).join('<br>')+'</p>')
    $('today55').hidden=!saved||saved.latest||restricted||asOf===currentHK()&&!saved.custom
    $('quick55').disabled=false
    pdf.ready({ctx,d,o,net,url,values:values()})
    get('output').hidden=false;$('pdf58').hidden=false
    if(direct){direct=false;pdf.run()}
   }catch(err){
    if(id!==seq||!live())return
    get('msg').textContent=/^請/.test(err.message)?err.message:!navigator.onLine?'此圖層需要連線，請上網後重試。':'資料或圖片未能完整載入，請檢查連線並重試。'
    get('retry').hidden=false
   }
  }
  get('dev').onclick=()=>{dev=true;build()}
  get('work').onclick=()=>{dev=false;build()}
  get('back').onclick=ctx.back
  $('change55').onclick=()=>{pop.close();clearArea();if(privateView)home();render();$('findAtlas').click()}
  $('quick55').onclick=()=>get('zoom').click()
  $('today55').onclick=()=>{if(latestUrl)location.hash=latestUrl.split('#')[1]}
  get('prev').onclick=()=>{page--;build(false)}
  get('next').onclick=()=>{page++;build(false)}
  get('retry').onclick=()=>build(false)
  root.onchange=e=>{if(!e.target.id.endsWith('41')&&!e.target.dataset.mask511)return;if(['time41','a41','b41'].includes(e.target.id)){asOf=currentHK();$('scopeNote59').hidden=true}build()}
  get('zoom').onclick=()=>{
   if(!outputURL||get('output').hidden)return
   preview=document.createElement('dialog');preview.id='full55'
   preview.innerHTML='<div><button id="fit55">顯示全圖</button><button id="close55">關閉 ×</button></div><section><img alt="放大分享圖"></section>'
   document.body.append(preview)
   const box=preview.querySelector('section'),img=box.querySelector('img')
   let fit=false
   function size(){
    img.style.width=(fit?Math.min(box.clientWidth,box.clientHeight*img.naturalWidth/img.naturalHeight):Math.max(box.clientWidth,Math.min(img.naturalWidth,box.clientWidth*2)))+'px'
    $('fit55').textContent=fit?'放大地圖':'顯示全圖'
    box.scrollLeft=Math.max(0,(get('size').value==='w'?.273:.5)*img.width-box.clientWidth/2)
    box.scrollTop=Math.max(0,(get('size').value==='w'?.46:.36)*img.height-box.clientHeight/2)
   }
   img.onload=size;img.src=outputURL
   $('fit55').onclick=img.onclick=()=>{fit=!fit;size()}
   $('close55').onclick=()=>preview.close()
   preview.onclose=e=>{e.target.remove();get('zoom').setAttribute('aria-expanded','false')}
   get('zoom').setAttribute('aria-expanded','true');preview.showModal()
  }
  for(const k of ['copy','url','latest'])(k==='latest'?$('latest55'):get(k)).onclick=async()=>{
   const text=k==='latest'?latestUrl:k==='url'?url:get('caption').value
   try{await navigator.clipboard.writeText(text);get('shareStatus').textContent='已複製'}
   catch{
    const field=get(k==='copy'?'caption':'link')
    field.value=text;field.hidden=false;field.select();get('shareStatus').textContent='請長按選取文字複製。'
   }
  }
  get('send').onclick=async()=>{
   if(!live()||get('output').hidden)return
   const status=get('shareStatus'),sending=seq
   try{
    if(!file||!navigator.share||!navigator.canShare?.({files:[file]}))throw Error()
    const share={files:[file],text:get('caption').value}
    await navigator.share(navigator.canShare(share)?share:{files:[file]})
    if(sending===seq)status.textContent='已交給系統分享。'
   }catch(e){if(sending===seq)status.textContent=e.name==='AbortError'?'已取消分享。':'此裝置未能直接分享，請下載 PNG 或長按圖片儲存。'}
  }
  build(false)
 }
 return {open,range,state,collect,draw:Render55.draw}
})()
