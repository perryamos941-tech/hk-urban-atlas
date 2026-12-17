// Same candidates, filters and distance function for previews, pins and summaries.
window.District=(()=>{
 let boxes,serial=0,worker,job=0
 const indexed=new Set()
 // Derive the lifecycle view from the stable pid and append-only journal.
 function lifecycle(r){
  const events=eventsFor(r),src=meta.sources[r.origin]||{}
  const changed=events.find(e=>e[2]!=='rename')
  const names={approved:'審批',consent:'審批',started:'建造',build:'建造',forecast:'規劃',plan:'規劃',done:'完成',withdrawn:'撤回',stale:'待核'}
  return {project_id:r.pid,source_ids:[r.origin],aliases:r.aliases||[],stage:names[r.phase]||stageName(r),
   first_seen:events.find(e=>e[2]==='new')?.[0]||journal.baseline,last_changed:changed?.[0],last_verified:src.ok,
   milestones:[['開工',r.start],[r.origin==='de'?'預計供地':'預計落成',r.period]].filter(v=>v[1]),
   evidence:r.url,history:events,location_type:[...new Set(r.g.map(g=>g.type))]}
 }
 function proof(r){
  const m=lifecycle(r),stamp=t=>t?esc(t.slice(0,10)):'未有紀錄'
  return '<details class="audit32"><summary>本站追蹤紀錄 · '+esc(m.stage)+'</summary><p>首次收錄 '+stamp(m.first_seen)+'<br>最近變更 '+stamp(m.last_changed)+'<br>來源核對 '+stamp(m.last_verified)+'</p><small>由本站開始記錄起計，並非官方首次公布日期。</small></details>'
 }
 let posterTask
 async function poster(rows,filter='',impact=false,selection=[],saved=null,directPdf=false){
  if((privateView||anchor?.[3]==='關注地區')&&!confirm('圖片和 PDF 會顯示附近位置，QR Code 和分享連結會包含中心座標。請確認可以分享。'))return
  const near=!!(anchor&&radiusM),c=map.getCenter(),center=near?anchor.slice():['地圖中心',c.lat,c.lng]
  if(privateView||center[3]==='關注地區')center[0]='所選位置'
  const m=near?radiusM:1000
  if(!near&&!confirm('未選附近範圍。將以目前地圖中心 1 公里內全部現行項目製作圖片或 PDF，繼續嗎？'))return
  const privateArea=privateView||center[3]==='關注地區'
  const restricted=!!(near&&(onlyStars||watchFilter||$('days').value==='last'||salesFilter.value))
  // Freeze non-spatial choices while the controls still exist. In particular,
  // shown contains only the original circle and cannot be used to expand it.
  const allCurrent=!near||!!(saved?.dev&&!selection.length)
  const mapFilters=allCurrent?{}:Share55.filters()
  const choices=allCurrent?[]:selection.length?selection.slice():['全部','','',2030]
  const workMask=saved?(saved.o.workMask??0):(window.Work59?.selected()||0)
  const pool=allCurrent?data.filter(r=>!['done','stale','withdrawn'].includes(r.phase)):
   data.filter(r=>r.g.length&&!territoryPlan(r)&&(salesFilter.value||enabled.has(r.category))&&eligible32(r))
  const ref=saved?.day||currentHK()
  function nearby(meters){
   const [,y,x]=center
   const scoped=pool.filter(r=>r.site&&!allCurrent?areaAt59(r.site,null,meters,center):inside(r,y,x,meters))
   if(allCurrent)return scoped
   return selectSummary(sortNearby(scoped,center),choices,ref)
  }
  const original=allCurrent?nearby(m):selection.length?rows.slice():sortNearby(rows.slice(),center)
  const context={
   center,m,rows:original,filter:allCurrent?'全部現行項目':filter,impact,load,local,roadNames,
   back:()=>summary(null,selection),saved,selection:choices,mapFilters,restricted,privateArea,workMask,directPdf,
   async forRadius(meters){
    if(!radii.includes(meters))throw Error('距離超出支援範圍')
    return {...context,m:meters,rows:meters===m?original.slice():nearby(meters)}
   }
  }
  panel(directPdf?'一鍵 PDF':'一圖分享','<p id="loading41">載入製圖工具…</p>')
  const el=$('loading41')
  try{
   if(!window.Poster41)await(posterTask??=new Promise((ok,no)=>{
    const s=document.createElement('script'),hash=assets.poster
    s.src=rootURL+'poster.js?v='+hash
    s.integrity='sha256-'+btoa(String.fromCharCode(...hash.match(/../g).map(t=>parseInt(t,16))))
    s.onload=ok;s.onerror=no;document.head.append(s)
   }))
   if(el?.isConnected&&pop.open)Poster41.open(context)
  }catch{posterTask=null;if(el?.isConnected)el.textContent='無法載入製圖工具，請檢查連線並重試。'}
 }
 const catalog=new Map()
 function extent(r){
  let w=Infinity,e=-Infinity,s=Infinity,n=-Infinity
  function add(c){
   if(Array.isArray(c[0]))return c.forEach(add)
   w=Math.min(w,c[0]);e=Math.max(e,c[0]);s=Math.min(s,c[1]);n=Math.max(n,c[1])
  }
  for(const g of r.g)add(g.coordinates)
  return [w,s,e,n]
 }
 function overlaps([w,s,e,n],y,x,m){
  return w<=x+m/101000&&e>=x-m/101000&&s<=y+m/110000&&n>=y-m/110000
 }
 function inside(r,y,x,m){
  boxes??=new Map(data.map(r=>[r,extent(r)]))
  const b=boxes.get(r)
  return (!b||overlaps(b,y,x,m))&&distance(r,y,x)<=m
 }
 function preview(i){
  const a=choices[i]
  if(!a)return
  quickKey='全部';locate(i);around(1000);summary()
 }
 function title(){
  return anchor?anchor[0]+' · '+fmt(radiusM):viewBox?'指定畫面範圍':zone.value||'全港'
 }
 function action(){
  if(anchor&&!radiusM)around(1000)
  summary()
 }
 function scope(){
  const el=$('nearby')
  if(el&&!el.hidden){
   let b=$('scope32')
   if(!b){b=document.createElement('button');b.id='scope32';el.append(b)}
   b.textContent=anchor&&!radiusM?'查看 1 km 發展摘要 ›':'發展摘要 · '+shown.length+' 項 ›'
   b.onclick=action
  }
 }
 const groups={全部:()=>true,房屋:r=>quickGroups['房屋'](r),民生:r=>quickGroups['民生'](r),交通:r=>quickGroups['交通'](r),施工:r=>!r.missing&&['build','started'].includes(r.phase),規劃:r=>!r.missing&&['plan','forecast','pending','rezoning','deferred','appeal'].includes(r.phase),獲批:r=>!r.missing&&['approved','consent','granted','agreed'].includes(r.phase)}
 const period=r=>r.period?(r.origin==='de'?'預計供地 ':'預計落成 ')+r.period:'日期未明'
 const tenure=r=>{
  if(r.origin==='bd'&&r.tags?.includes('住宅'))return '私人住宅'
  if(!['ho','ha'].includes(r.origin))return ''
  if(r.label.endsWith(' · 公共租住房屋'))return '公屋'
  return r.label.includes('公共租住房屋')?'混合或未分類':'資助出售'
 }
 for(const name of ['公屋','資助出售','私人住宅','混合或未分類'])groups[name]=r=>tenure(r)===name
 for(const name of ['學校','安老','醫療','康體','商業']){
  const re={學校:/學校|幼稚園/,安老:/安老|長者/,醫療:/醫院|診所|健康中心/,康體:/公園|休憩|體育/,商業:/商場|零售/}[name]
  groups[name]=r=>Object.keys(r.facilities||{}).some(t=>re.test(t))
 }
 function housing(rows){
  return '<details><summary>住宅供應與披露比例</summary>'+['公屋','資助出售','私人住宅','混合或未分類'].map(n=>{
   const a=rows.filter(groups[n]),b=a.map(r=>r.origin==='bd'?r.units:r.flats).filter(v=>Number.isInteger(v)&&v>0)
   return '<button class="drow" data-tenure="'+n+'"><b>'+n+' · '+a.length+' 項</b><small>'+(b.length?b.reduce((a,b)=>a+b,0).toLocaleString()+' 伙':'伙數未列')+'　已披露 '+b.length+'/'+a.length+'</small></button>'
  }).join('')+'<small>按來源分列，未跨表加總。不包括供地和預售紀錄，屋宇署住宅類別可能包括混合用途。</small></details>'
 }
 function coverageNote(today){
  const start=Date.parse(journal.baseline),end=Date.parse(journal.checked)
  if(!Number.isFinite(start+end)||end<start)return '本站觀測期未能核實，未見變更不代表沒有新進展。'
  const hk=t=>new Date(t+28800000).toISOString().slice(0,10)
  const last=hk(end),range=hk(start)+' 至 '+last
  if(today-Date.parse(last)>=30*86400000)return '最近 30 日未有觀測資料。上次核對 '+last+'。'
  if(end-start<30*86400000)return '本站觀測期 '+range+'，未滿 30 日。未見變更不代表沒有新進展。'
  return '只計本站收錄的變更，最近核對 '+last+'。'
 }
 function reopen(saved){
  if(saved.selection.length)return summary(saved)
  if(!saved.dev)return poster(shown,'目前地圖篩選',true,[],saved)
  return poster([],'全部現行項目',false,[],saved)
 }
 function sortNearby(rows,at,distances=new Map()){
  for(const r of rows)distances.set(r,distance(r,at[1],at[2]))
  return rows.sort((a,b)=>Number(PlanEntry.months(a)>=36)-Number(PlanEntry.months(b)>=36)||distances.get(a)-distances.get(b))
 }
 function changesSince(r,n,today){
  return eventsFor(r).filter(e=>{const d=today-Date.parse(e[0].slice(0,10));return d>=0&&d<n*86400000})
 }
 // Shared predicate for the live summary and every re-scoped report.
 function selectSummary(rows,[category,t,horizon,end],ref){
  const y=Number(ref.slice(0,4)),today=Date.parse(ref),days=t.endsWith('d')?parseInt(t):0
  const selected=rows.filter(r=>{
   if(!groups[category](r))return false
   if(t==='land'||t==='eta')return !!r.period&&((r.origin==='de')===(t==='land'))
   if(days)return changesSince(r,days,today).length
   if(!horizon&&(!t||t==='known'||t==='unknown'))return !t||!!r.period===(t==='known')
   const m=/^(20\d\d)(?:-(\d\d))?$/.exec(r.period||'')
   if(!m)return false
   const last=m[2]?2000+Number(m[2]):+m[1]
   if(horizon)return horizon==='until'?last<=end:+m[1]<=end&&end<=last
   return last>=y&&+m[1]<=y+Number(t)
  })
  if(+t)selected.sort((a,b)=>String(a.period).localeCompare(String(b.period)))
  return selected
 }
 function summary(saved=null,preserved=[]){
  if(!saved?.o)saved=null
  const rows=shown.slice(),at=anchor&&radiusM?anchor:null
  const distances=new Map()
  if(at)sortNearby(rows,at,distances)
  const known=rows.filter(r=>r.period).length,fac=rows.filter(groups['民生']).length
  const ref=saved?.day||currentHK(),today=Date.parse(ref)
  const rolling=(r,n)=>changesSince(r,n,today)
  const label=title()
  const distances59=at?'<div class="distRadius59" role="group" aria-label="附近半徑">'+[500,1000,3000,5000].map(v=>'<button data-radius="'+v+'" aria-pressed="'+(radiusM===v)+'">'+fmt(v)+'</button>').join('')+'</div>':''
  panel('地區發展摘要','<div id="district32"><div class="dhead"><strong>'+esc(label)+'</strong><small>依目前地圖篩選 · '+esc(day)+'</small>'+distances59+
   '<div class="distActions59"><button id="share41">一圖分享</button><button id="directPdf59">一鍵 PDF</button></div>'+
   '<small id="distHint59">'+(at?'PDF 包括工程及發展總覽與清單。':'匯出以地圖中心 1 km 內全部現行項目為準。')+'</small><div class="dnums">'+
   [[rows.length,'發展項目'],[fac,'涉及設施'],[known,'有發展期'],[rows.length-known,'日期未明']].map(([n,t])=>'<button><b>'+n+'</b>'+t+'</button>').join('')+'</div></div>'+
   '<small>項目可涉及多種用途。按記錄位置計算，供地不等於落成。鐵路及許可證另列。社群施工圖形不計入總數。</small>'+
   '<div class="fpSteps">'+['規劃','獲批','施工'].map(k=>'<button data-step="'+k+'" aria-pressed="false">'+k+' · '+rows.filter(groups[k]).length+'</button>').join('')+'</div>'+
   '<div class="dlinks">'+(at?'<button id="watch32">＋ 關注範圍</button>':'')+'<button id="stops32">附近未來車站</button>'+(at?'<button id="works32">工程及環境</button>':'')+'<button id="view32">搜尋此畫面</button></div>'+
   '<div class="dopts"><select aria-label="發展分類" id="class32">'+Object.keys(groups).map(v=>opt(v,v)).join('')+'</select><select id="time32" aria-label="發展期">'+[['','全部日期'],['1','未來 1 年'],['3','未來 3 年'],['5','未來 5 年'],['10','未來 10 年'],['known','有發展期'],['unknown','日期未明'],['7d','近 7 日變更'],['30d','近 30 日變更'],['90d','近 90 日變更'],['eta','預計落成'],['land','預計供地']].map(([k,v])=>opt(k,v)).join('')+'</select></div><div id="sum32"></div></div>')
  const host=$('district32')
  const plans=document.createElement('button')
  plans.id='near44';plans.textContent=at?'附近規劃參考':'規劃及改劃'
  plans.onclick=()=>at?PlanEntry.go('nearby',at[1],at[2],radiusM):PlanEntry.go('open','',zone.value)
  host.querySelector('.dhead').append(plans)
  if(at)PlanEntry.go('hint',plans,at[1],at[2],radiusM)
  const old=rows.filter(r=>PlanEntry.months(r)>=24).length
  if(old)plans.insertAdjacentHTML('afterend','<small class="age5">'+old+' 項樓宇紀錄至少兩年未更新 · 只反映最後確認階段</small>')
  const supply=rows.filter(r=>r.period&&r.origin==='de').length
  host.querySelector('.dhead').insertAdjacentHTML('afterend','<div class="dlinks"><button id="completion04">預計落成 '+(known-supply)+'</button><button id="supply04">供地 '+supply+'</button><button id="recent04">近 30 日變更 '+rows.filter(r=>rolling(r,30).length).length+'</button><button id="land04">土地與預售</button></div><small id="coverage52">'+esc(coverageNote(today))+'</small>'+housing(rows))
  $('land04').onclick=()=>LandView.open(!!at||!!viewBox)
  host.querySelectorAll('[data-radius]').forEach(b=>b.onclick=()=>{
   const m=+b.dataset.radius
   if(radiusM===m)return
   const state=selection59()
   around(m);summary(null,state)
   pop.querySelector('[data-radius][aria-pressed="true"]')?.focus({preventScroll:true})
  })
  $('sum32').insertAdjacentHTML('beforebegin','<details id="future04"><summary>預計進度與歷史比較</summary><div class="future04"><select id="horizon04" aria-label="時間模式">'+[['','一般篩選'],['year','指定年份'],['until','截至該年']].map(([k,t])=>opt(k,t)).join('')+'</select><input type="number" id="year04" aria-label="自訂年份" min="2000" max="2100" value="2030" list="years04"><datalist id="years04">'+[2026,2028,2030,2035,2040].map(n=>'<option value="'+n+'">').join('')+'</datalist></div><small>跨年按可能涵蓋列出，累計按期末。未知年份另列，通車資料見鐵路卡。</small><p>本站變更紀錄由 '+esc(journal.baseline?.slice(0,10)||'未列明日期')+' 起。選日期比較當日及現時範圍。</p><div class="future04"><input aria-label="歷史日期" id="asof04" type="date" max="'+meta.checked.slice(0,10)+'" value="'+meta.checked.slice(0,10)+'"><button id="compare04">比較歷史</button></div><div id="diff04"></div></details>')
  const cls=$('class32'),time=$('time32'),list=$('sum32')
  for(const b of host.querySelectorAll('[data-step]'))b.onclick=()=>{
   cls.value=cls.value===b.dataset.step?'全部':b.dataset.step
   time.value='';$('horizon04').value='';fill();list.scrollIntoView({block:'nearest'})
  }
  const selection59=()=>[cls.value,time.value,$('horizon04').value,Math.min(2100,Math.max(2000,Math.round(+$('year04').value||2030)))]
  function fill(limit=40){
   for(const b of host.querySelectorAll('[data-step]'))b.setAttribute('aria-pressed',cls.value===b.dataset.step)
   if(time.value)$('horizon04').value=''
   const state=selection59(),[category,t,horizon,end]=state,days=t.endsWith('d')?parseInt(t):0
   const selected=selectSummary(rows,state,ref)
   const title=[category==='全部'?'':category,t?time.selectedOptions[0].textContent:'',horizon?$('horizon04').selectedOptions[0].textContent+end:''].filter(Boolean).join(' · ')
   if(at&&title)$('distHint59').textContent=title+' · '+selected.length+' 項發展，另列工程。'
   else if(at)$('distHint59').textContent='PDF 包括工程及發展總覽與清單。'
   const openReport=direct=>poster(selected,title||'目前地圖篩選',!!saved&&!saved.dev,state,saved,direct)
   $('share41').onclick=()=>openReport(false)
   $('directPdf59').onclick=()=>openReport(true)
   const labels=$('horizon04').value?'<p>預計落成 '+selected.filter(v=>v.origin!=='de').length+' · 供地 '+selected.filter(v=>v.origin==='de').length+' · 年期待定 '+rows.filter(v=>groups[cls.value](v)&&!v.period).length+'</p>':''
   list.innerHTML=labels+(cls.value==='獲批'?'<small>包括圖則獲批、獲准施工及規劃獲批。獲批不代表已動工。</small>':cls.value==='規劃'?'<small>包括規劃、預測及審議中的項目，方案可能更改。</small>':'')+'<h3 aria-live="polite">'+selected.length+' 項'+(days?' · 本站觀測紀錄':'')+'</h3>'+(days?'<small>新收錄指本站首次發現。只計目前範圍及篩選內的發展項目。</small>':'')+
    selected.slice(0,limit).map((r,i)=>'<button class="drow" data-j="'+i+'"><b>'+esc(r.title)+'</b><small>'+esc((at?Math.round(distances.get(r))+' 米 · ':'')+stageName(r)+' · '+period(r))+'</small>'+(days?rolling(r,days).map(e=>'<small>'+esc(e[0].slice(0,10)+' '+describe(e))+'</small>').join(''):'')+'</button>').join('')+(selected.length>limit?'<button id="more32">更多項目 ↓</button>':'')
   list.querySelectorAll('[data-j]').forEach(b=>b.onclick=()=>{pop.close();pick(selected[+b.dataset.j],true)})
   if($('more32'))$('more32').onclick=()=>fill(limit+50)
  }
  for(const [id,v] of [['completion04','eta'],['supply04','land'],['recent04','30d']])$(id).onclick=()=>{cls.value='全部';time.value=v;fill();list.scrollIntoView({block:'nearest'})}
  host.querySelectorAll('[data-tenure]').forEach(b=>b.onclick=()=>{$('horizon04').value='';cls.value=b.dataset.tenure;time.value='';fill();list.scrollIntoView({block:'nearest'})})
  cls.onchange=()=>fill()
  time.onchange=()=>{$('horizon04').value='';fill()}
  $('horizon04').onchange=()=>{time.value='';fill()}
  $('year04').onchange=()=>{if(!$('horizon04').value)$('horizon04').value='year';$('horizon04').onchange()}
  $('compare04').onclick=async()=>{
   const date=$('asof04').value,el=$('diff04')
   try{
    const a=await load('replay')
    if(!date||date<a.start.slice(0,10)||date>a.checked.slice(0,10)){el.textContent='可比較日期 '+a.start.slice(0,10)+' 至 '+a.checked.slice(0,10);return}
    const past={...a.last}
    for(const [stamp,key,r]of a.changes.slice().reverse())if(stamp.slice(0,10)>date){if(r)past[key]=r;else delete past[key]}
    const included=r=>r&&!['stale','done','withdrawn'].includes(r.phase)&&(at?distance(r,at[1],at[2])<=radiusM:viewBox?r.g.some(inArea):true)
    const keys=[...new Set([...Object.keys(past),...Object.keys(a.last)])].filter(k=>included(past[k])||included(a.last[k]))
    const changed=keys.filter(k=>JSON.stringify(past[k])!==JSON.stringify(a.last[k]))
    el.innerHTML='<p>'+(at||viewBox?'此範圍':'全港')+' · 不限類別 · 當時 '+keys.filter(k=>included(past[k])).length+' → 現時 '+keys.filter(k=>included(a.last[k])).length+' 項，變動 '+changed.length+' 項</p>'+changed.map(k=>'<p>'+esc((a.last[k]||past[k]).title)+'<br>'+[past[k],a.last[k]].map(r=>r?esc(stageName(r)+' · '+period(r)):'未收錄').join(' → ')+'</p>').join('')
   }catch{el.textContent='歷史資料未能載入，請重試'}
  }
  pop.querySelectorAll('.dnums button').forEach((b,i)=>b.onclick=()=>{$('horizon04').value='';cls.value=i===1?'民生':'全部';time.value=['','','known','unknown'][i];fill()})
  $('stops32').onclick=()=>railEntry.go('nearest')
  $('view32').onclick=()=>{pop.close();withinView()}
  if(at){
   $('watch32').onclick=()=>editArea()
   $('works32').onclick=()=>surround(at,radiusM)
  }
  if(saved||preserved.length){
   const [c,w,h,year]=saved?.selection||preserved
   if(!Object.hasOwn(groups,c)){alertText('分享分類已更新，請重新選擇');saved=null}
   else{cls.value=c;time.value=w;$('horizon04').value=h;$('year04').value=year}
  }
  fill()
  if(saved)$('share41').click()
 }
 function load(n){
  if(!catalog.has(n))catalog.set(n,asset(n).catch(e=>{catalog.delete(n);throw e}))
  return catalog.get(n)
 }
 const roadNames={surface:'路面重鋪',water:'水管',cable:'電纜及管道',drain:'排水及污水',light:'街燈及街道設施',walk:'行人路',road:'道路維修',cover:'井蓋',lift:'升降機',trial:'試坑',utility:'公用設施',gas:'燃氣',power:'供電',pipe:'管道',restore:'修復工程',slope:'斜坡',survey:'土地勘查',other:'挖掘工程'}
 function label(n,r){
  const kind=n==='permits'?[...new Set((r.sections||[r]).map(s=>Work59.label(s)))].join('、'):n==='cnp'?r.kind||'噪音許可證':'環評'
  return kind+' · '+(r.title||r.en||r.zone||'內容待核')
 }
 async function jump(n,id){
  if(n!=='permits')return Env.open(id)
  window.Deck??=initDeck();closeD();(await ensureWorks())?.locate(id)
 }
 function section(el,n,rows,limit=5){
  const title={permits:'挖掘准許證',cnp:'噪音許可證',eia:'環評紀錄（含歷史）'}[n]
  const container=document.createElement('div');el.append(container)
  function draw(){
   container.innerHTML='<h3>'+title+' · '+(rows?.length??'資料暫缺')+'</h3>'
   if(!rows)return
   for(const r of rows.slice(0,limit)){
    const b=document.createElement('button');b.className='drow';b.dataset.record=r.id
    b.innerHTML='<b>'+esc(label(n,r))+'</b><small>'+esc([r.zone,r.start&&r.end?r.start+' 至 '+r.end:r.status,r.id].filter(Boolean).join(' · '))+'</small>'
    b.onclick=()=>jump(n,r.id);container.append(b)
   }
   if(rows.length>limit){const b=document.createElement('button');b.textContent='顯示更多 ↓';b.onclick=()=>{limit+=15;draw()};container.append(b)}
  }
  draw()
 }
 async function local(n,y,x,m,rule=null){
  const d=await load(n),now=currentHK(),valid=r=>rule?rule(r):r.start<=now&&r.end>=now
  if(n!=='permits')return d.rows.filter(r=>!r.wide&&!r.missing&&(n==='eia'||valid(r))&&L.latLng(y,x).distanceTo([r.y,r.x])<=m)
  const rows=d.groups.filter(r=>valid(r)&&overlaps(r.bounds,y,x,m)),out=new Map(),parts=new Map()
  const keys=[...new Set(rows.map(r=>r.part))]
  await Promise.all(Array.from({length:Math.min(4,keys.length)},async()=>{
   while(keys.length){
    const part=keys.pop()
    parts.set(part,new Map(creditedItems(await asset(part))))
   }
  }))
  for(const r of rows){
   const g=parts.get(r.part).get(r.key)
   if(distance({g},y,x)<=m){
    if(!rule)out.set(r.id,r)
    else{
     const item=out.get(r.id)||{...r,sections:[],g:[]}
     item.sections.push({...r,geom510:g});item.g.push(...g);out.set(r.id,item)
    }
   }
  }
  return [...out.values()]
 }
 async function surroundings(el,y,x,m){
  const names=['cnp','permits','eia']
  const mask=Work59.selected(),day=currentHK()
  const rule=r=>r.start<=day&&r.end>=day&&Work59.match(r,mask)
  const values=await Promise.allSettled(names.map(n=>local(n,y,x,m,n==='permits'?rule:null)))
  if(!el.isConnected)return
  el.innerHTML='<small>只計有效期內的許可證，未必正在施工。挖掘按證號去重，環評另列。'+(mask?'挖掘篩選 · '+esc(Work59.text(mask)):'')+'</small>'
  values.forEach((v,i)=>section(el,names[i],v.value))
 }
 function surround(a,m){
  panel(a[0]+' · '+fmt(m),'<button id="back32">‹ 發展摘要</button><button class="entry41" id="impact41">分享工程影響圖　›</button><div id="local32">正在核對工程…</div>')
  $('impact41').onclick=()=>poster(shown,'目前地圖篩選',true)
  $('back32').onclick=summary
  surroundings($('local32'),a[1],a[2],m)
 }
 function terms(t){
  const groups=[['老人院','安老院','安老院舍'],['商場','購物中心','商業中心','零售設施'],['私樓','私人住宅'],['公屋','公共租住房屋','出租公屋']]
  return groups.find(a=>a.map(norm).includes(t))?.map(norm)||[t]
 }
 const external=t=>/^(?:掘路|挖掘|挖掘工程|道路工程|道路维修|挖掘许可证|掘路证|水管|电缆|噪音|噪音许可证|环评|环境评估|cnp|eia|gw[a-z]*\d*|\d{6,8}|eia\d+)$/.test(t)
 async function lookup(n,a,query){
  if(!query)return a
  const text=r=>[r.id,label(n,r),r.zone,r.en,r.zones].join(' ')
  try{
   worker??=new Worker(rootURL+'district_worker.js?v='+assets.district_worker)
   const w=worker,id=++job
   const indexes=await new Promise((resolve,reject)=>{
    function end(out){clearTimeout(timer);w.removeEventListener('message',listen);w.removeEventListener('error',bad);out?resolve(out):reject(Error())}
    function bad(){end()}
    function listen(e){if(e.data.job===id)end(e.data.out)}
    const timer=setTimeout(bad,4000)
    w.addEventListener('message',listen);w.addEventListener('error',bad)
    w.postMessage({job:id,n,rows:indexed.has(n)?null:a.map(text),q:query,vendor:rootURL+'vendor.js?v='+assets.vendor})
   })
   indexed.add(n)
   return indexes.map(i=>a[i])
  }catch{
   worker?.terminate();worker=null;indexed.clear()
   return a.filter(r=>norm(text(r)).includes(query))
  }
 }
 async function more(t,el,seq){
  const names=/^(gw|cnp|噪音)/.test(t)?['cnp']:/^(环|eia)/.test(t)?['eia']:external(t)?['permits']:['permits','cnp','eia']
  const vals=await Promise.allSettled(names.map(load))
  if(seq!==serial||!el.isConnected)return
  el.innerHTML='<small>全港工程紀錄 · 含歷史環評，許可期不等於施工時間</small>'
  const query=external(t)&&!/[0-9]|水管|电缆/.test(t)?'':t
  const entries=[]
  await Promise.all(vals.map(async({value:d},i)=>{
   if(!d)return
   const n=names[i],a=d.rows||d.groups,used=new Set()
   for(const r of await lookup(n,a,query)){
    if(used.has(r.id))continue
    const key=norm(r.id)
    used.add(r.id);entries.push({n,r,exact:key===query})
   }
  }))
  if(seq!==serial||!el.isConnected)return
  if(entries.length&&el.parentElement){
   el.parentElement.querySelectorAll(':scope>p,:scope>.note').forEach(e=>e.remove())
  }
  for(const [i,n]of names.entries())section(el,n,vals[i].value?entries.filter(e=>e.n===n).sort((a,b)=>b.exact-a.exact).map(e=>e.r):null,3)
 }
 function results(t,a){
  const seq=++serial,el=$('results')
  scope()
  if(!mode||near||reviewOnly||rail)return
  if(!t){
   if(viewBox||radiusM||zone.value)el.insertAdjacentHTML('afterbegin','<button id="summary32" onclick="District.action()">'+esc(title())+' · 發展摘要 ›</button>')
   return
  }
  const railHits=el.querySelector('.railSearch'),place=el.querySelector('.placeItem'),record=external(t)
  if(a.length&&norm(a[0].title)===t){
   const item=el.querySelector('.listitem')
   if(item){item.classList.add('best32');el.prepend(item)}
  }
  if(railHits||place||a.length||record){
   if(!a.length)el.querySelectorAll(':scope>p,:scope>.row,:scope>.related').forEach(e=>e.remove())
   if(!place)el.querySelectorAll(':scope>.subhead,:scope>.note').forEach(e=>e.remove())
  }
  const box=document.createElement('div')
  if(record){
   el.prepend(box);box.textContent='查找工程紀錄…';setTimeout(()=>{if(seq===serial)more(t,box,seq)},200)
  }else{
   const b=document.createElement('button');b.className='dmore';b.textContent='查找相關掘路、噪音許可證及環評 ›'
   b.onclick=()=>{box.textContent='查找工程紀錄…';more(t,box,seq)}
   box.append(b);const first=el.querySelector('.row');if(first&&a.length>3)el.insertBefore(box,first);else el.append(box)
  }
 }
 return {poster,reopen,lifecycle,proof,terms,inside,preview,scope,action,summary,results,surroundings}
})()
