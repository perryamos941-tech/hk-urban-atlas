// Fetch planning on a search, a report, or neighbourhood zoom.
window.PlanEntry=(()=>{
 let task,timer
 function go(fn='open',...args){
  if(!task)task=new Promise((ok,bad)=>{
   const s=document.createElement('script')
   s.onload=()=>window.Plan44?ok(Plan44):bad(Error())
   s.onerror=bad;s.src=rootURL+'planning.js?v='+assets.planning_ui
   s.integrity='sha256-'+btoa(String.fromCharCode(...assets.planning_ui.match(/../g).map(t=>parseInt(t,16))))
   document.body.append(s)
  }).catch(e=>{task=null;throw e})
  return task.then(m=>m[fn](...args)).catch(err=>{
   if(fn==='local54'||fn==='index56')throw err
   if(fn==='hint'&&args[0].isConnected)args[0].textContent='規劃參考 · 載入失敗，按此重試'
   if(!['preview','hint','count','updates'].includes(fn))alertText('規劃資料暫時未能載入，請重試')
  })
 }
 function search(t){
  clearTimeout(timer)
  if(!mode||near||reviewOnly||rail||(!t&&quickKey!=='規劃'))return
  const term=q.value.trim()
  const el=document.createElement('button'),section=document.createElement('section'),box=document.createElement('div')
  el.id='ps44';el.className='dmore'
  el.textContent='規劃申請及法定圖則　›'
  el.onclick=()=>go('open',term)
  section.className='search5';section.append(el,box)
  if(quickKey==='規劃')$('results').replaceChildren(section)
  else $('results').prepend(section)
  if(t.length>1||quickKey==='規劃')timer=setTimeout(()=>{if(box.isConnected)go('preview',box,term)},125)
 }
 const key='atlas.planning.follow.v1'
 function follows(){
  try{return valid(JSON.parse(localStorage.getItem(key)||'{}'))}catch{return {}}
 }
 function valid(d){
  if(!d||typeof d!=='object'||Array.isArray(d)||Object.keys(d).length>8000)throw Error()
  for(const [k,t] of Object.entries(d))if(!/^[AY]\/[A-Z0-9/-]{1,70}$/.test(k)||typeof t!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(t))throw Error()
  return d
 }
 function restore(d){if(d){localStorage.setItem(key,JSON.stringify(valid(d)));window.Plan44?.restore(d)}}
 function months(r){
  if(r.category!=='bd'||!r.events?.length||['done','withdrawn'].includes(r.phase))return 0
  const end=meta.latest,s=r.events.at(-1)[0]
  return (+end.slice(0,4)-s.slice(0,4))*12+Number(end.slice(5,7))-s.slice(5,7)
 }
 function label(r){
  const age=months(r)
  return age>=36?'歷史進度待核':age>=24?'進度待更新':age>=12?'上次紀錄 '+r.events.at(-1)[0]:''
 }
 function ageNote(r){
  const age=months(r)
  return age>=12?'<p class="age5">'+label(r)+' · 截至 '+esc(meta.latest)+' 月報，距上次紀錄 '+age+' 個月。未核實最新施工或落成情況。</p>':''
 }
 function quarters57(d){
  const source=d.sources.find(s=>s.id==='tpb'), q=d.quarters
  const fmt=v=>v?.slice(0,4)+' Q'+v?.slice(4)
  const apps=q?fmt(q.through[0]):source?.period,plans=q?fmt(q.through[1]):''
  const checked=q?.checked?.apps||source?.fetch||'待核'
  const issues=d.issues||[],missing=new Set()
  for(const s of issues){
   const match=/^(?:withheld:)?apps(\d{4}[1-4])$/.exec(s)
   if(match)missing.add(fmt(match[1]))
  }
  const gaps=[...missing].sort().join('、')
  const note=[issues.includes('catalogue')?'季度目錄未能核對，沿用上次資料。':'',gaps?gaps+' 申請待核。':'',
   issues.some(s=>s.startsWith('legacy16:'))?'2021 年第二及第三季第 16 條補錄待核。':'',
   issues.some(s=>/^(?:withheld:)?plans/.test(s))?'部分圖則公告待核。':''].join('')
  const line='規劃申請收錄至 '+(apps||'待核')+' · 核對日 '+checked
  return {line,plans,checkedPlans:q?.checked?.plans||'待核',note}
 }
 function period57(target){
  asset('health5').then(d=>{
   if(!target.isConnected)return
   const {line,note}=quarters57(d)
   target.textContent=line+(note?'（部分資料待核）':'')
  }).catch(()=>{if(target.isConnected)target.textContent='規劃資料期未能讀取'})
 }
 async function health(){
  panel('資料與覆蓋','<div id="health5">正在核對資料…</div>')
  const host=$('health5')
  try{
   const d=await asset('health5')
   if(!host.isConnected)return
   const names5={als:'地址搜尋服務地標',bd:'屋宇署月報',tpb:'城規會季度決定',cnp:'施工噪音許可證',eia:'環評',permits:'挖掘許可證',closures:'臨時封路通告','rail-news':'鐵路發展',construction:'社群施工參考',los:'附屬休憩用地',north:'北部都會區',plan:'規劃',work:'工務工程'}
   const dt=t=>t?esc(String(t).slice(0,16).replace('T',' ')):'未列明'
   const info=d.evidence, lot=info.lot.counts, door=info.door.counts
   const checked=k=>(info[k].state==='ok'?'核對於 ':'沿用上次資料 ')+dt(info[k].checked)
   const bc='<article><b>規劃申請的地段和門牌</b><p>已配對地段 '+((lot.single||0)+(lot.multi||0))+' 宗，當中 '+(lot.multi||0)+' 宗涉及多個地段。<br>單一門牌參考 '+(door.exact||0)+' 宗。</p><small>地政總署 · '+checked('lot')+'<br>地址搜尋服務 · '+checked('door')+'<br>只供搜尋和比較，未確認地盤位置。</small><button id="references53" class="entry41">查閱規劃申請　›</button></article>'
   const q=quarters57(d)
   const period='<article id="quarters57"><b>'+esc(q.line)+'</b><p>法定圖則公告收錄至 '+esc(q.plans)+' · 核對日 '+esc(q.checkedPlans)+'</p><small>'+esc(q.note)+'每日檢查官方目錄，輪流覆核舊季度。只列已審議紀錄，未必包括新遞交申請。</small></article>'
   const gis=d.planningGIS
   const status=gis?.geometry===false?'<article id="rights54"><b>地名提示及申請地界</b><p>在「圖層」開啟「未來規劃」，按虛線標籤查看同區地名或屋苑相關申請。十八區清單亦可按地段、門牌或編號查找。藍色標記為有來源位置的項目。地名只供查找，不代表地盤位置。可在「圖層」關閉提示。</p><small>城規會 GIS · 專用條款待核實，暫不展示地界或推算距離。</small><p><a href="'+esc(gis.terms)+'" target="_blank" rel="noopener">官方使用條款提示 ↗</a>　<a href="'+esc(gis.search)+'" target="_blank" rel="noopener">查閱申請 ↗</a></p></article>':''
   host.innerHTML='<h3>'+d.visible+' 項預設顯示的發展 · '+d.total+' 宗規劃申請</h3>'+period+status+bc+'<p>發展資料庫共 '+d.count+' 項，包含歷史及暫未顯示的紀錄。</p><p>規劃紀錄包括歷史及被拒個案。只有 '+d.refs+' 宗有參考地標，不能用於判定申請地界。</p><p>屋宇署紀錄中有 '+((d.age[24]||0)+(d.age[36]||0))+' 項至少兩年沒有新事件。同步日期與資料期分開計算。</p><p><a href="sources52.json" target="_blank" rel="noopener">查看來源、季度核對表及使用條款（JSON）</a></p><small>只統計各資料集本身，附屬來源可能無獨立項目。屬不同統計單位，不應相加。</small>'+d.sources.filter(a=>a.id!=='tpb').map(a=>'<article><b>'+esc(names5[a.id]||cats[a.id]?.[0]||a.id)+' · '+a.count+'</b><p>資料期 '+dt(a.period)+'　'+(a.status==='partial'?'部分季度或補錄待核':a.status==='fallback'?'沿用上次資料':a.status==='ok'?'已同步':'快照')+'</p><small>檢查 '+dt(a.fetch)+' · 成功 '+dt(a.ok)+'<br>本版內容起始 '+dt(a.since)+'<br>內容版本 '+esc(a.content)+'</small></article>').join('')
   $('references53').onclick=()=>go('open')
  }catch{host.textContent='暫時未能讀取，請稍後重試。'}
 }
 return {go,search,months,label,ageNote,health,period57,follows,valid,restore}
})()
window.installAtlas5=async button=>{
 button.disabled=true;button.textContent='核對離線版本…'
 try{
  if(!('serviceWorker' in navigator))throw Error()
  const reg=await navigator.serviceWorker.register(rootURL+'offline5.js',{scope:rootURL,updateViaCache:'none'})
  await reg.update()
  const sw=reg.installing||reg.waiting||reg.active
  if(!sw)throw Error()
  if(sw.state!=='activated')await new Promise((ok,no)=>{
   const timer=setTimeout(no,60000)
   sw.addEventListener('statechange',()=>{
    if(sw.state==='activated'||sw.state==='redundant'){clearTimeout(timer);sw.state==='activated'?ok():no()}
   })
  })
  button.textContent='已儲存 · 離線時使用輕量底圖'
 }catch{button.textContent='未能核對完整版本 · 重試'}
 button.disabled=false
}
addEventListener('offline',()=>{chooseBase('simple');alertText('離線快照 · 資料可能滯後，部分圖層需要網絡')})
