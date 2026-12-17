const Env=(()=>{
 const el=id=>document.getElementById(id),today=()=>currentHK(),byId=new Map(),pending={},cache={},stars=new Set(read('saved',[]))
 let fetching59=false
 let layer,active=[],visible=[],watch=[],serial=0,month='',lastError='',watchSeq=0,exactGood=''
 function read(k,d){try{return JSON.parse(localStorage.getItem('hk24.'+k))??d}catch{return d}}
 function save(k,v){try{localStorage.setItem('hk24.'+k,JSON.stringify(v));return true}catch{alertText('未能儲存至此裝置');return false}}
 const cn=r=>!!r.issue,expired=r=>cn(r)&&r.end<today(),days=s=>(Date.parse(s)-Date.parse(today()))/86400000
 function state(r){
  if(!cn(r)){
   const y=Share55.eiaYear(r),gap=Number(today().slice(0,4))-y
   return (!y?'年份待核':(gap>=10?'歷史環評':gap>=5?'過往環評':'環評')+' · '+y+' 年登記')+' · '+r.status
  }
  return expired(r)?'已到期':r.start>today()?'未生效':days(r.end)<=7?'7 日內到期':'有效期內'
 }
 // A stale snapshot can still prove that a permit was observed, but cannot
 // certify that there are no new permits or justify sending an alert.
 const dateOK=s=>/^\d{4}-\d\d-\d\d$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString().slice(0,10)===s
 function verifiedDay(){
  const day=cache.cnp?.ok
  return dateOK(day)&&day<=today()?day:''
 }
 const known=r=>r.new===true&&dateOK(r.first)&&r.first<=cache.cnp.ok
 // First-ever imports cannot prove zero additions. Before the baseline flag,
 // a verified addition is evidence that a comparison actually took place.
 function comparable(){
  const d=cache.cnp
  return !!verifiedDay()&&Array.isArray(d.rows)&&d.rows.length>0&&(d.baseline??d.rows.some(known))===true
 }
 const noComparison=()=>el('eTime').value==='new'&&(!comparable()||days(cache.cnp.ok)<=-7)
 const unknown='暫未能核實'
 function fresh(){const day=verifiedDay();return !!day&&cache.cnp.status==='ok'&&days(day)>=-1}
 function lastGood(){
  const day=verifiedDay()
  if(!day)return '最近成功日期待核實'
  const age=-days(day)
  return '最後成功 '+day+(exactGood?' '+exactGood+' HKT':'')+'（'+(age===0?'今日':age===1?'昨日':age+' 日前')+'）'
 }
 // A telemetry file can add precision, never supply or override a permit date.
 async function readPrecision(){
  if(!window.Recovery513?.data)return
  try{
   const ts=(await window.Recovery513.data())?.sources?.cnp?.ok
   if(!/^\d{4}-\d\d-\d\dT.*(?:Z|[+-]\d\d:\d\d)$/.test(ts))return
   const at=Date.parse(ts)
   if(!Number.isFinite(at)||at>Date.now())return
   const hk=new Date(at+28800000).toISOString()
   if(hk.slice(0,10)!==verifiedDay())return
   exactGood=hk.slice(11,16)
   if(el('eC').checked&&!fetching59)showStatus()
  }catch{} // Dates in the verified asset remain usable offline.
 }
 function permitCount(n){
  if(fetching59)return '載入中'
  if(noComparison())return unknown
  if(!cache.cnp||lastError.includes('CNP')||lastError.includes('歷史資料'))return '資料暫缺'
  if(fresh())return n+' 張'
  return n?'已知 '+n+' 張 · 舊資料':unknown
 }
 function totals(n=visible.filter(cn).length){
  return [el('eC').checked?'許可證 '+permitCount(n):'',el('eE').checked?'環評 '+el('eRows').dataset.eia:''].filter(Boolean).join(' · ')||'未開啟環境圖層'
 }
 const dist=(r,a=anchor)=>a?L.latLng(a[1],a[2]).distanceTo([r.y,r.x]):0
 const pt=r=>({type:'Point',coordinates:[r.x,r.y]})
 const fmtD=r=>anchor?' · 約 '+Math.round(dist(r)).toLocaleString()+' 米':''
 function load(k){
  if(cache[k])return Promise.resolve(cache[k])
  if(!pending[k])pending[k]=asset(k).then(d=>{cache[k]=d;for(const r of d.rows||[])byId.set(r.id,r);if(k==='cnp')void readPrecision();return d}).finally(()=>delete pending[k])
  return pending[k]
 }
 const metaKey='environment-meta'
 function match(r,canCompare){
  if(zone.value&&zone.value!==r.zone||!inArea(pt(r)))return false
  if(!cn(r)){
   const yr=el('eYear').value
   return Share55.includeEIA(r,yr,today())&&(el('eOld').checked||r.pid&&!['done','withdrawn','stale'].includes(idx.get(r.pid)?.phase))
  }
  if(el('ePile').checked&&!r.kind.includes('打樁'))return false
  switch(el('eTime').value){
   case 'old':return expired(r)&&(!month||r.end.startsWith(month))
   case 'next':return r.start>today()&&days(r.start)<=7
   case 'new':return canCompare&&!expired(r)&&known(r)&&days(r.first)>-7
   case '7':case '30':return r.start<=today()&&!expired(r)&&days(r.end)<=Number(el('eTime').value)
   default:return !expired(r)&&r.start<=today()
  }
 }
 function health(k){
  const v=cache[k];if(!v)return ''
  const issues=v.bad||{},bad=Object.values(issues).reduce((a,b)=>a+b,0)
  const stamp=k==='cnp'?lastGood()+(!fresh()?' · 沿用舊資料，可能尚有更新，新證提醒暫停':!comparable()?' · 未有可比較的紀錄，新證提醒暫停':''):v.ok+' 取得'+(v.status!=='ok'||days(v.ok)<-9?' · 沿用舊資料':'')
  return k.toUpperCase()+' · '+stamp+(bad?' · '+bad+' 項待核實':'')+(issues.lateIssue?' · 簽發晚於生效 '+issues.lateIssue:'')+(issues.futureIssue?' · 簽發日未到 '+issues.futureIssue:'')
 }
 async function refresh(){
  const seq=++serial,ks=[];active=[];visible=[];spot?.clearLayers()
  if(el('eC').checked)ks.push('cnp')
  if(el('eE').checked)ks.push('eia')
  el('cOptions').hidden=!el('eC').checked;el('eOptions').hidden=!el('eE').checked
  fetching59=!!ks.length
  el('eRows').dataset.cnp=el('eRows').dataset.eia='載入中'
  if(ks.length)el('eRows').textContent=el('eStatus').textContent='載入中…'
  layer?.clearLayers()
  const results=await Promise.allSettled(ks.map(load))
  if(seq!==serial)return
  lastError=ks.filter((k,i)=>results[i].status==='rejected').map(k=>k.toUpperCase()+' 未能載入，請重試').join(' ')
  if(cache.eia&&!el('eYear').dataset.filled){
   for(const n of ['5','10'])el('eYear').add(new Option('近 '+n+' 個登記年份',n))
   for(const y of [...new Set(cache.eia.rows.map(Share55.eiaYear).filter(Boolean))].sort().reverse())el('eYear').add(new Option(y,y))
   el('eYear').dataset.filled='1'
  }
  let history=[]
  if(ks.includes('cnp')&&el('eTime').value==='old'){
   try{let m=await load(metaKey)
    if(!el('eMonth').options.length)for(let x of [...new Set([...m.months,...(cache.cnp?.rows||[]).filter(expired).map(r=>r.end.slice(0,7))])].sort().reverse())el('eMonth').add(new Option(x,x))
    month=el('eMonth').value
    if(month&&m.months.includes(month))history=(await load('cnp-'+month)).rows
   }catch{lastError='歷史資料暫時未能載入'}
  }
  if(seq!==serial)return
  el('eMonth').hidden=el('eTime').value!=='old'||!month
  fetching59=false
  active=ks.flatMap(k=>cache[k]?.rows||[]).concat(history)
  update()
 }
 function showStatus(){
  const note=el('eC').checked&&el('eTime').value==='new'&&el('eRows').dataset.cnp===unknown?'近 7 日新收錄'+unknown:''
  el('eStatus').textContent=fetching59?'載入中…':[note,lastError,el('eC').checked?health('cnp'):'',el('eE').checked?health('eia'):''].filter(Boolean).join(' ｜ ')
 }
 function update(){
  if(!layer)return
  const canCompare=!noComparison()
  visible=active.filter(r=>match(r,canCompare))
  if(anchor)visible.sort((a,b)=>dist(a)-dist(b))
  const n=visible.filter(cn).length
  const eia=cache.eia
  el('eRows').dataset.cnp=permitCount(n)
  el('eRows').dataset.eia=fetching59?'載入中':!eia||lastError.includes('EIA')?'資料暫缺':visible.length-n+' 份'+(eia.status!=='ok'||days(eia.ok)<-9?' · 舊資料':'')
  showStatus()
  el('eRows').textContent=totals(n)+' ›'
  el('eRows').hidden=!el('eE').checked&&!el('eC').checked
  el('eRetry').hidden=!lastError
  el('eSummary').textContent='地區摘要 · '+shown.length+' 項發展 ›'
  draw()
 }
 function draw(){
  layer.clearLayers()
  const bounds=map.getBounds().pad(.1),groups=new Map(),w=map.getZoom()<14?56:38
  for(const r of visible){
   if(!bounds.contains([r.y,r.x]))continue
   const p=map.project([r.y,r.x]),k=Math.floor(p.x/w)+','+Math.floor(p.y/w)
   if(!groups.has(k))groups.set(k,[])
   groups.get(k).push(r)
  }
  for(const rows of groups.values()){
   const r=rows[0],multi=rows.length>1,kind=rows.some(t=>cn(t)&&t.kind.includes('打樁'))?'pile':rows.every(t=>!cn(t))?'leaf':rows.every(expired)?'past':'noise'
   const sym=multi?rows.length:kind==='leaf'?'⬡':kind==='pile'?'▲':'◖))'
   const cls='epDot '+kind+(rows.some(t=>cn(t)&&!expired(t)&&days(t.end)<=7)?' dueSoon':'')
   const icon=L.divIcon({className:cls,iconSize:[33,33],html:String(sym)})
   L.marker([r.y,r.x],{icon,title:multi?rows.length+' 份環境紀錄':r.id,alt:multi?'展開環境紀錄':r.title,zIndexOffset:650}).on('click',()=>multi?list(rows,'相近位置'):card(r)).addTo(layer)
  }
 }
 function row(r){
  return '<button class="epRow" data-env="'+esc(r.id)+'"><small>'+esc((cn(r)?r.kind:'環評')+' · '+r.id+fmtD(r))+'</small><strong>'+esc(r.title)+'</strong><small>'+esc(state(r)+(cn(r)?'　'+r.start+' 至 '+r.end:''))+'</small></button>'
 }
 function bind(){
  pop.querySelectorAll('[data-env]').forEach(b=>b.onclick=()=>open(b.dataset.env))
 }
 function list(rows=visible,title='環境及施工',notice=''){
  const uncertain=rows===visible?el('eC').checked&&(!fresh()||noComparison()||fetching59):rows.some(cn)&&!fresh()
  const warning=(notice?'<p>'+esc(notice)+'</p>':'')+(uncertain?'<p>'+esc(health('cnp')||'噪音許可證資料暫缺')+'</p>':'')
  const count=uncertain?(rows===visible?totals():'已知 '+rows.length+' 筆'):rows.length
  panel(title+' · '+count,warning+'<input id="epFind" aria-label="篩選環境紀錄" placeholder="地址、合約、許可證或環評編號"><div id="epMatches"></div><button id="epMore">顯示更多</button>')
  let limit=35
  function fill(){
   let term=norm(el('epFind').value),a=term?rows.filter(r=>norm([r.id,r.title,r.contract,r.en,r.reg].join(' ')).includes(term)):rows
   el('epMatches').innerHTML=a.slice(0,limit).map(row).join('')||(uncertain?'<p>現有資料未見符合條件的紀錄，最新情況暫未能核實。</p>':'<p>所選範圍及條件沒有紀錄。</p>')
   el('epMore').hidden=a.length<=limit;bind()
  }
  el('epFind').oninput=()=>{limit=35;fill()};el('epMore').onclick=()=>{limit+=35;fill()};fill()
 }
 async function open(id){
  if(!byId.has(id))try{
   await load(id.startsWith('EIA-')?'eia':'cnp')
   const key=read('months',{})[id]||new URLSearchParams(location.hash.slice(1)).get('month')
   if(!byId.has(id)&&key&&/^\d{4}-\d\d$/.test(key)&&assets['cnp-'+key])await load('cnp-'+key)
  }catch{alertText('未能下載環境資料')}
  if(byId.has(id))card(byId.get(id));else panel('環境紀錄','這項紀錄已離開公開清單或暫時未能取得。')
 }
 function card(r){
  let related=byId.size&&r.contract?[...byId.values()].filter(t=>t!==r&&t.contract===r.contract&&!expired(t)):[]
  let pid=r.pid&&idx.get(r.pid)
  const link='https://data.gov.hk/en-data/dataset/hk-epd-'+(cn(r)?'rngteam-issued-construction-noise-permit':'tnteameiao-eia')
  panel(cn(r)?r.kind:'環境影響評估','<small>'+esc(r.id+' · '+state(r)+fmtD(r))+'</small><h3>'+esc(r.title)+'</h3>'+
  (cn(r)?'<p>簽發　'+r.issue+'<br>有效期　'+r.start+' 至 '+r.end+'</p><p>許可證不代表每日施工、實際時段或噪音水平。</p>':'<p>'+esc(r.reg)+' · '+esc(r.en)+'</p><p>年份取自申請編號。環評批准不代表已動工。</p>')+
  '<small>'+esc(health(cn(r)?'cnp':'eia'))+'<br>'+(r.wide?'跨區或多地點 · ':'')+'官方代表點，不能反映工程邊界或受影響範圍。</small>'+
  '<div class="actions"><button id="epGo">地圖定位</button><button id="epFav">'+(stars.has(r.id)?'★ 已收藏':'☆ 收藏')+'</button><button id="epShare">分享紀錄</button></div><div id="epLink"></div>'+
  (pid?'<h3>相關發展 · '+(cn(r)?'合約編號相同':'工程全名相同')+'</h3><button id="epProject">'+esc(pid.title)+' ›</button><p>本站配對，並非官方確認。</p>':'')+
  (r.contract?'<h3>同一合約 · '+esc(r.contract)+'</h3>'+related.map(row).join(''):'')+
  '<p><a target="_blank" rel="noopener" href="'+link+'">環保署官方資料 ↗</a></p><small>© 香港特別行政區政府及相關機構 · 環境保護署 · <a href="https://portal.csdi.gov.hk/csdi-webpage/doc/TNC" target="_blank" rel="noopener">CSDI</a></small>')
  bind()
  if(pid)el('epProject').onclick=()=>{pop.close();openProject(pid.idx)}
  el('epGo').onclick=()=>{pop.close();hide();closeD();spot.clearLayers();map.setView([r.y,r.x],17,{animate:false});L.marker([r.y,r.x],{icon:L.divIcon({className:'epDot target',html:'◎',iconSize:[36,36]})}).on('click',()=>card(r)).addTo(spot)}
  el('epFav').onclick=()=>{if(stars.has(r.id))stars.delete(r.id);else stars.add(r.id)
   if(cn(r)){let a=read('months',{});a[r.id]=r.end.slice(0,7);save('months',a)}
   if(save('saved',[...stars]))card(r)}
  el('epShare').onclick=async()=>{
   let url=rootURL+'#env='+encodeURIComponent(r.id)+(cn(r)?'&month='+r.end.slice(0,7):'')
   el('epLink').innerHTML='<input readonly aria-label="紀錄網址" value="'+esc(url)+'">'
   try{await navigator.clipboard.writeText(url);el('epShare').textContent='已複製'}catch{el('epLink').firstChild.select()}
  }
 }
 let spot
 function housing(r){
  if(['ha','ho'].includes(r.origin))return /公共租住/.test(r.label)?'公屋':/資助出售/.test(r.label)?'資助出售':'公營及資助房屋'
  if(r.origin!=='bd')return ''
  const t=r.label||''
  const rental=/public rental housing|公共租住房屋/i.test(t),sale=/subsidised sale flat|資助出售/i.test(t)
  if(rental&&sale)return '公營及資助房屋'
  if(rental)return '公屋'
  if(sale)return '資助出售'
  if(/private (residential|domestic|housing|flats?)|私人住宅/i.test(t))return '私人住宅'
  if(r.tags?.includes('住宅')||/\bapartments?\b|residential development/i.test(t))return /commercial|retail|shops?\b/i.test(t)?'商住混合':'住宅（業權未明）'
  return ''
 }
 function years(r){
  if(r.origin==='de')return []
  const m=/^(20\d\d)(?:-(\d\d))?$/.exec(r.period||'')
  return m?[+m[1],m[2]?2000+Number(m[2]):+m[1]]:[]
 }
 function pass(r){
  const h=el('epHome').value,v=el('epYear').value,t=years(r),y=+today().slice(0,4)
  if(h&&housing(r)!==h)return false
  if(!v)return true
  if(v==='land')return r.origin==='de'
  if(r.origin==='de')return false
  if(v==='unknown')return !t.length
  if(!t.length)return false
  const a=v==='custom'?+el('epFrom').value||y:y,b=v==='custom'?+el('epTo').value||a:y+Number(v)-1
  return b>=a&&t[0]<=b&&t[1]>=a
 }
 function summary(){
  const groups=new Map()
  for(const r of shown){let k=housing(r)||cats[r.category][0];groups.set(k,(groups.get(k)||0)+1)}
  panel('地區摘要 · '+(anchor?.[0]||zone.value||(viewBox?'指定範圍':'全香港')),'<h3>'+shown.length+' 項發展</h3><p>'+[...groups].map(([k,n])=>esc(k)+' '+n).join('　')+'</p><p>有預計落成年份 '+shown.filter(r=>years(r).length).length+' 項 · 供地 '+shown.filter(r=>r.origin==='de').length+' 項</p><button onclick="pop.close();tab(1)">查看發展清單 ›</button><h3>已開啟的環境圖層</h3><p>'+esc(totals())+'</p><button onclick="Env.list()">查看環境紀錄 ›</button><p>按代表點及目前篩選統計，文件不計入發展項目。</p>')
 }
 async function related(r){
  const block=document.createElement('section');block.className='history'
  if(!r.events){
   const h=eventsFor(r).slice().reverse()
   block.innerHTML='<b>發展階段</b><p>'+esc(stageName(r))+' · '+esc(r.period?(r.origin==='de'?'預計供地 ':'預計落成 ')+r.period:'日期未定')+'</p>'+h.filter(e=>['start','progress','done','withdrawn'].includes(e[2])).map(e=>'<small>'+esc(e[0].slice(0,10)+' 本站記錄 · '+describe(e))+'</small><br>').join('')
  }
  if(housing(r))block.innerHTML+='<p>房屋分類 · '+esc(housing(r))+'</p>'
  block.insertAdjacentHTML('beforeend','<button>查閱相關環評及許可證 ›</button>')
  detail.appendChild(block)
  block.querySelector('button').onclick=async()=>{
   try{const d=await load(metaKey),ids=Object.keys(d.links).filter(i=>d.links[i]===r.pid)
    await Promise.all([...new Set(ids.map(i=>i.startsWith('EIA')?'eia':'cnp'))].map(load))
    list(ids.map(i=>byId.get(i)).filter(Boolean),'工程關聯 · 全名或合約相同')
   }catch{alertText('環境關聯未能載入')}
  }
 }
 // Delivery and read state are independent. A failed refresh must change neither.
 const permitIds=key=>{const ids=read(key,[]);return Array.isArray(ids)?ids.filter(id=>typeof id==='string'):[]}
 const announced=new Set()
 async function alerts(){
  const seq=++watchSeq
  watch=[]
  if(!model.areas.length||!read('watch',false)){el('epAlerts').textContent='關注範圍新證';return}
  try{
   const d=await load('cnp')
   if(seq!==watchSeq)return
   if(!comparable()){el('epAlerts').textContent='關注範圍 · 暫未能核實，暫停提醒並保留未讀紀錄';return}
   const seen=new Set(permitIds('seen'))
   watch=d.rows.filter(r=>!r.wide&&!expired(r)&&known(r)&&!seen.has(r.id)&&model.areas.some(a=>dist(r,['',a.y,a.x])<=a.r))
   if(!fresh()){
    el('epAlerts').textContent='關注範圍 · 新證提醒暫停，保留'+(watch.length?' '+watch.length+' 張':'')+'未讀紀錄'
    return
   }
   el('epAlerts').textContent='關注範圍 · '+watch.length+' 張未讀新證'
   const notified=new Set(permitIds('announced'))
   const added=watch.filter(r=>!notified.has(r.id)&&!announced.has(r.id))
   if(added.length){
    for(const r of added){announced.add(r.id);notified.add(r.id)}
    // Keep receipts for all active permits, even across large refreshes.
    const activeIds=new Set(d.rows.filter(r=>!expired(r)).map(r=>r.id))
    const previous=[...notified].filter(id=>!activeIds.has(id)).slice(-5000)
    if(save('announced',previous.concat([...notified].filter(id=>activeIds.has(id)))))
     alertText('關注範圍 · '+added.length+' 張新收錄許可證')
   }
   return true
  }catch{if(seq===watchSeq)el('epAlerts').textContent='關注資料未能載入'}
 }
 async function saved(){
  let ids=[...stars]
  panel('環境收藏 · '+ids.length,ids.map((i,j)=>'<article><button data-env="'+esc(i)+'">'+esc(i)+'</button><button data-remove="'+j+'">移除</button></article>').join('')||'未有收藏')
  bind();pop.querySelectorAll('[data-remove]').forEach(b=>b.onclick=()=>{stars.delete(ids[b.dataset.remove]);save('saved',[...stars]);saved()})
 }
 function reset(){
  for(const i of ['eC','eE','eOld','ePile'])el(i).checked=false
  for(const i of ['eTime','eYear','epYear','epHome'])el(i).selectedIndex=0
  el('yearRange').hidden=true;spot?.clearLayers();if(layer)refresh()
 }
 function route(){
  const id=new URLSearchParams(location.hash.slice(1)).get('env')
  if(id&&/^(EIA-\d+\/\d{4}|[A-Z]{2}-[A-Z0-9-]+)$/.test(id))open(id)
 }
 function init(){
  layer=L.layerGroup().addTo(map);spot=L.layerGroup().addTo(map)
  map.on('moveend',draw);map.on('click',()=>spot.clearLayers())
  for(const i of ['eC','eE','eOld','ePile','eTime','eYear','eMonth'])el(i).onchange=refresh
  for(const i of ['epYear','epFrom','epTo','epHome'])el(i).onchange=()=>{el('yearRange').hidden=el('epYear').value!=='custom';render()}
  el('eWatch').checked=read('watch',false)
  el('eWatch').onchange=()=>{save('watch',el('eWatch').checked);el('epAlerts').textContent='關注範圍新證';alerts()}
  el('epAlerts').onclick=async()=>{
   if(!model.areas.length)return alertText('請先搜尋地點並儲存關注範圍')
   if(!read('watch',false))return alertText('請先勾選新證提醒')
   if(!await alerts()){
    if(!read('watch',false)||!model.areas.length)return
    if(watch.length&&!fresh())return list(watch,'關注範圍新證','新證提醒暫停。以下未讀紀錄已保留，待更新後再核實。')
    return panel('新證提醒暫停','<p>'+esc(health('cnp')||'暫時無法取得噪音許可證資料。')+'</p><p>未讀紀錄已保留，待資料更新後再核實。</p>')
   }
   const shownIds=watch.map(r=>r.id)
   list(watch,'關注範圍新證')
   if(shownIds.length){let b=document.createElement('button');b.textContent='以上全部標記已讀';b.onclick=()=>{if(fresh())save('seen',[...new Set([...permitIds('seen'),...shownIds])]);pop.close();alerts()};pop.querySelector('section').prepend(b)}}
  el('eView').onclick=()=>{hide();closeD()}
  addEventListener('hashchange',route);route();update();alerts()
  let d=today()
  function tick(){if(today()!==d){d=today();render();refresh();alerts()}}
  setInterval(tick,60000);document.addEventListener('visibilitychange',tick)
 }
 function shareFilters(){
  return ['epYear','epFrom','epTo','epHome','eTime','eYear'].map(k=>el(k).value).concat(['eC','eE','ePile','eOld'].map(k=>el(k).checked))
 }
 async function applyFilters(a){
  if(!Array.isArray(a)||a.length!==10||!a.slice(0,6).every(v=>typeof v==='string'&&v.length<48)||!a.slice(6).every(v=>typeof v==='boolean'))return
  for(const [i,k] of ['epYear','epFrom','epTo','epHome','eTime'].entries()){el(k).value=a[i];if(el(k).selectedIndex===-1)el(k).selectedIndex=0}
  el('yearRange').hidden=el('epYear').value!=='custom'
  for(const [i,k] of ['eC','eE','ePile','eOld'].entries())el(k).checked=a[i+6]
  el('epLayers').open=a[6]||a[7]
  await refresh()
  if(a[7]){el('eYear').value=a[5];if(el('eYear').selectedIndex<0)el('eYear').selectedIndex=0;update()}
 }
 return {open,shareFilters,applyFilters,init,pass,update,reset,refresh,summary,list,related,saved,alerts,years,housing,state}
})()
