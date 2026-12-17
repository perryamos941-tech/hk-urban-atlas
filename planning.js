window.Plan44=(()=>{
 let db,places,task,layer,selected,enabled=false,filter='',district='',cat='',phase='',plans=false,limit=35,stars={},seq=0
 const refs=window.Reference53
 let chosen53='', missingRefs=false
 const key='atlas.planning.follow.v1'
 stars=PlanEntry.follows()
 const verdict={expired:'已失效／撤銷',yes:'獲批／同意',partial:'部分同意',cond:'有條件批准',temp:'臨時批准',no:'拒絕／不同意',withdraw:'撤回',wait:'延期審議',check:'結果待核'}
 const bd={53:'圖則獲批',54:'獲准施工',55:'申報動工',56:'獲發佔用許可證'}
 const labels={expired:'已失效／撤銷',pending:'審議中',permit:'獲批／同意',partial:'部分同意',review:'待核實',ended:'拒絕／撤回'}
 const credit=()=>refs.credit()+'<small class="pc44"><a href="plan-points.json" download>參考地標資料庫</a> · <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors · ODbL 1.0</a><br>'+esc(db.credit)+' <a href="https://data.gov.hk/tc-data/dataset/tpd-tpb1-planning-applications-considered-by-the-tpb" target="_blank" rel="noopener">資料集</a><br>地名及屋苑線索另參考政府地址搜尋服務、民政事務總署及 <a href="https://portal.csdi.gov.hk/csdi-webpage/doc/TNC" target="_blank" rel="noopener noreferrer">Common Spatial Data Infrastructure (CSDI) Portal</a>。只含 2019 年起已審議紀錄。超過兩年的許可列作待核實。圖則公告按圖號追蹤，不代表每宗申請已獲批准。</small>'
 // Use the same simplified-Chinese normalization for both the dictionary and queries.
 const clean=s=>norm(s).replace(/安老院舍|安老院|养老院|护老院|长者院舍|老人院|长者住宿/g,'安老').replace(/恆/g,'恒')
 const districtNames={'元朗區':'Yuen Long','北區':'North','大埔區':'Tai Po','沙田區':'Sha Tin','西貢區':'Sai Kung','屯門區':'Tuen Mun','離島區':'Islands','葵青區':'Kwai Tsing','荃灣區':'Tsuen Wan','觀塘區':'Kwun Tong','深水埗區':'Sham Shui Po','九龍城區':'Kowloon City','黃大仙區':'Wong Tai Sin','油尖旺區':'Yau Tsim Mong','東區':'Eastern','南區':'Southern','灣仔區':'Wan Chai','中西區':'Central and Western'}
 const uses={'安老':'RCHE elderly care nursing home','學校':'school','住宅':'housing residential','小型屋宇':'丁屋 small house','分層／私人住宅':'分層住宅 私人住宅 flats','醫療':'medical hospital clinic','商場':'mall','福利':'welfare','酒店':'hotel'}
 const suffixes=Object.keys(uses).concat(['私人住宅','分層住宅','丁屋']).map(clean).sort((a,b)=>b.length-a.length)
 function terms(value){
  const ref=refs.query(value)
  if(ref)return [ref]
  const out=[]
  for(const w of value.trim().split(/[\s,，、]+/)){
   const token=clean(w)
   if(!token)continue
   // Also accept a place immediately followed by a use without whitespace.
   const suffix=suffixes.find(t=>token.length>=t.length+2&&token.endsWith(t))
   if(suffix)out.push(token.slice(0,-suffix.length),suffix)
   else out.push(token)
  }
  return [...new Set(out)]
 }
 const last=r=>r[4].at(-1)
 const title=r=>r[2].join('、')+' · '+r[0]
 const point=r=>r[5]?places?.points[r[5]]:null
 const refName=r=>r[5]
 const quarter=q=>q.slice(0,4)+' Q'+q.slice(4)
 const url=(q,plan=false)=>'https://www.ozp.tpb.gov.hk/api/'+(plan?'OZPStatistic':'APPStatistic')+'?year='+q.slice(0,4)+'&quarter='+q[4]+'&type=xml'
 const link=(u,t)=>'<a href="'+esc(u)+'" rel="noopener noreferrer" target="_blank">'+esc(t)+' ↗</a>'
 function stage(r){
  const [date,s,d]=last(r)
  if(d==='expired')return 'expired'
  if(['no','withdraw'].includes(d))return 'ended'
  if(d==='check'||d==='temp'||Date.parse(currentHK())-Date.parse(date)>365*2*86400000)return 'review'
  return d==='wait'?'pending':d==='partial'?'partial':'permit'
 }
 const historical=r=>['expired','ended'].includes(r.state)
 function reason(r){
  const ref=refName(r)?'參考地標 · '+refName(r)+'，只供辨認附近位置。':''
  if(/政府土地|政府用地|部[份分]|多個地段/.test(r[1]))return ref+'地址涉及部分用地、多個地段或政府土地，不能單憑一幅地段確認範圍。'
  return ref||(/地段|丈量約份/.test(r[1])?'地段編號未有可公開核實的對應位置。':'未能從地址確認唯一參考地標。')
 }
 const group51=r=>historical(r)?'已結束／失效紀錄':r.state==='review'?'歷史或效力待核':'最近決定 · 非施工狀態'
 function index(r){
  r.text=[r[0],r[1],r[3],districtNames[r[3]],refName(r),...r[2],...r[2].map(t=>uses[t])].filter(Boolean).map(clean).join('|')+'|'+refs.index(r)
  r.state=stage(r)
  return r
 }
 let worker,queryId=0,dictionary
 const queue=new Map()
 function stop(){
  worker?.terminate();worker=null
  for(const resolve of [...queue.values()])resolve(null)
 }
 async function find(term){
  if(!worker)return db.items.filter(r=>match(r,term))
  const id=++queryId
  const hits=await new Promise(ok=>{
   const timeout=setTimeout(()=>stop(),1200)
   queue.set(id,a=>{queue.delete(id);clearTimeout(timeout);ok(a)})
   try{worker.postMessage({id,terms:term})}catch{stop()}
  })
  return hits?hits.map(i=>db.items[i]):db.items.filter(r=>match(r,term))
 }
 async function prepare(){
  for(let i=0;i<db.items.length;i+=300){
   db.items.slice(i,i+300).forEach(index)
   if(i+300<db.items.length)await new Promise(ok=>setTimeout(ok,0))
  }
  db.byID=new Map(db.items.map(r=>[r[0],r]))
  try{
   worker=new Worker(rootURL+'search5.js?v='+assets.search5)
   worker.onerror=e=>{e.preventDefault();stop()}
   worker.onmessage=e=>queue.get(e.data.id)?.(e.data.rows)
   worker.postMessage({docs:db.items.map(r=>r.text)})
  }catch{stop()}
 }
 function nearRows(y,x,m){return db.items.filter(r=>point(r)&&map.distance([y,x],point(r))<=m)}
 async function count(y,x,m){
  await Promise.all([load(),geo()])
  const a=nearRows(y,x,m)
  return {n:a.length,period:quarter(db.through[0]),ids:a.slice(0,3).map(r=>r[0])}
 }
 async function hint(button,y,x,m){
  const {n}=await count(y,x,m)
  if(button.isConnected)button.textContent=(n?'另有 '+n+' 宗規劃地標':'未有相符參考地標')+' · 查看地名線索 ›'
 }
 async function clues(box,y,x,m,exclude){
  if(!dictionary)dictionary=(await asset('localities5')).points
  const skip=new Set(exclude)
  const found=new Map((await Local54.nearby(db,dictionary,y,x,m)).map(g=>[g.name,g.rows.filter(r=>!skip.has(r)&&!point(r))]))
  const groups=[...found].filter(([,rows])=>rows.length).map(([name,rows])=>[name,rows.length])
  if(!box.isConnected)return
  box.innerHTML='<h3>附近地名相關申請</h3><small>按附近地名和路名搜尋同區歷史地址。道路可能跨區，同名或重疊也可能誤配。未核實申請位置，不計入半徑統計。</small><div class="pair44">'+groups.map(([k,n])=>'<button data-name="'+esc(k)+'">'+esc(k)+' · '+n+'</button>').join('')+'</div>'+(!groups.length?'<p>未找到相符地名，仍可能有地段編號申請。</p>':'')+'<small><a download href="localities5.json">地名索引 · © OpenStreetMap contributors · ODbL 1.0</a></small>'
  for(const b of box.querySelectorAll('[data-name]'))b.onclick=async()=>{await open(b.dataset.name);if($('data44')){let k=b.dataset.name;let rows=found.get(k);$('data44').innerHTML='<h3>'+esc(k)+' · '+rows.length+' 宗未定位申請</h3><small>限地址原文相符，改動篩選即恢復全港搜尋。</small>'+rows.map(row).join('');bind($('data44'))}}
 }
 async function saved(){await open();if($('phase44')){phase='stars';$('phase44').value=phase;fill()}}
 function restore(v){stars=v}
 async function load(){
  if(!task)task=Promise.all([asset('planning'),asset('evidence53').catch(()=>null)]).then(([d,e])=>{
   db=d
   missingRefs=!e?.rows||!e?.meta
   refs.init(missingRefs?null:e,d.items)
   return prepare()
  }).catch(e=>{task=null;throw e})
  await task
 }
 async function geo(){if(!places)places=await asset('plan-points')}
 function match(r,t){return t.every(w=>r.text.includes(w))}
 function rank(r,t){return clean(r[0])===t?0:1}
 function row(r){
  const [day,s,d]=last(r)
  return '<button class="drow rec44" data-case="'+r[0]+'"><span class="st44 '+r.state+'">'+labels[r.state]+'</span><b>'+esc(title(r))+(stars[r[0]]&&day>stars[r[0]]?' · 關注後有新決定':'')+'</b><small>'+esc(r[3])+' · '+day+' · '+verdict[d]+'</small><small>'+esc(r[1].slice(0,68))+'</small><small>'+group51(r)+' · '+(refName(r)?'僅有地標':'地盤未定位')+'</small>'+refs.brief(r)+'</button>'
 }
 function bind(box){for(const b of box.querySelectorAll('[data-case]'))b.onclick=()=>detail(b.dataset.case)}
 async function preview(box,t){
  await load();if(!box.isConnected)return
  const term=clean(t),words=terms(t),rows=await find(words)
  if(!box.isConnected)return
  if(term)rows.sort((a,b)=>rank(a,term)-rank(b,term))
  const btn=$('ps44')
  if(btn)btn.textContent='規劃申請 · '+rows.length+' 宗（含歷史）　›'
  box.innerHTML=rows.slice(0,quickKey==='規劃'?8:words.length&&(/^[ay][a-z0-9]+$/.test(term)||words.length>1||suffixes.some(t=>term.endsWith(t))||!choices.length)?2:0).map(row).join('')
  if(rows.length)for(const el of $('results').querySelectorAll('p,.row'))if(el.textContent.includes('未找到項目')||el.textContent.includes('主要發展清單 · 0')||el.textContent.includes('主要清單未有')||el.textContent.includes('找不到相符地點'))el.hidden=true
  for(const el of box.querySelectorAll('[data-case]'))el.onclick=()=>{filter=t;district=cat=phase=chosen53='';plans=false;detail(el.dataset.case)}

 }
 // These are external searches from the TPB's public application-page controls.
 // Never derive a site point, fetch the viewer, or send a user's map location.
 function portal57(id,section){
  if(!/^[AY]\/[A-Z0-9]+(?:-[A-Z0-9]+)*\/[0-9]+(?:[A-Z]|-\d+)?$/.test(id))return null
  const kind=id.startsWith('A/')&&section==='16'?'perm':id.startsWith('Y/')&&section==='12A'?'amend':''
  if(!kind)return null
  const page=new URL('https://www.ozp.tpb.gov.hk/')
  page.search=new URLSearchParams({page:'search',searchType:'AdvSearch',type:kind,caseNo:id,layers:kind+'-1',lang:'tc'})
  return page.href
 }
 function map57(r){
  const href=portal57(r[0],last(r)[1])
  if(!href)return '<small id="review57">請複製編號，到城規會搜尋並核對條文及審議日期。覆核結果請以官方紀錄為準。</small>'
  return '<a id="portal57" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer" href="'+esc(href)+'">到城規會地圖查詢　↗</a>'+
   '<small id="route57">帶同編號開啟官方網站。若只見首頁或未找到舊案，可用下方搜尋，放寬日期再核對編號。'+(last(r)[1]==='12A'?'申請範圍未必等同獲同意的修訂。':'')+'</small>'
 }
 function coverage57(){
  return {checked:db.checked?.apps,partial:db.issues.some(s=>/^(?:apps|legacy16:|withheld:apps|catalogue)/.test(s))}
 }
 function clue57(r){
  const hit=window.Clues57?.current()?.byID.get(r[0])
  if(!hit||hit.kind==='unknown'||hit.kind==='name'||hit.kind==='lot'||hit.kind==='door')return ''
  const reason=hit.kind==='estate'?'屋苑名稱相符，未確定涉及哪一幢或哪一層。':hit.kind==='place'?'同區地名只供查找，可能包含多個地段。':'同名地點有多個可能，未自動選點。'
  return '<small id="match57">'+esc(hit.label)+' · '+reason+'</small>'
 }
 function detail(id,back=list,notice=''){
  const r=db.byID.get(id);if(!r)return
  const [day,,result]=last(r)
  const official=r[4].slice().reverse().map(([date,section,decision,q])=>{
   return '<li><strong>'+date+'　'+verdict[decision]+'</strong><br>第 '+section+' 條 · '+link(url(q),quarter(q)+' XML')+'</li>'
  }).join('')
  const addr=r[6].length?'<details><summary>同門牌屋宇署紀錄 · '+r[6].length+'</summary><p>可能屬其他單位或不同工程，不用作判定本案進度。</p>'+r[6].map(([date,n])=>date+'　'+bd[n]).join('<br>')+'<p>'+link('https://data.gov.hk/tc-data/dataset/hk-bd-opendata-monthly-digests','屋宇署月報')+'</p></details>':''
  panel('規劃紀錄','<div class="p44"><button id="back44">‹ 返回清單</button>'+(notice?'<small class="age5" id="change56">'+esc(notice)+'</small>':'')+'<h3>'+esc(title(r))+'</h3><span class="st44 '+r.state+'">'+verdict[result]+'</span><b>末次審議 '+day+'</b>'+map57(r)+'<div class="pair44 verify51"><button id="copy51">複製申請編號</button>'+link('https://www.tpb.gov.hk/tc/application-search.html','城規會查詢')+'</div><small id="msg51" role="status"></small><p>'+esc(r[1])+'</p>'+clue57(r)+'<small>地區及用途由本站推算。'+(r.state==='review'?'現時效力未核實。':'')+'截至 '+quarter(db.through[0])+' 的已核實紀錄。'+(coverage57().partial?'部分季度待核。':'')+'規劃決定不等同施工或落成，未有後續紀錄也不代表許可已失效。</small>'+
   '<button type="button" id="shareCase56">分享規劃申請卡　›</button>'+
   '<div class="pair44">'+(refName(r)?'<button id="pin44">查看參考地標</button>':'')+'<button id="follow44"></button></div>'+
   '<small class="age5">地盤位置待核。'+esc(reason(r))+' 不計入附近發展總數及工程影響圖。</small>'+
   refs.detail(r)+'<h3>審議紀錄</h3><ol>'+official+'</ol>'+addr+credit()+'</div>')
  $('back44').onclick=back
  $('shareCase56').onclick=()=>Card56.show(r,verdict,quarter(db.through[0]),db.credit,()=>detail(id,back,notice),coverage57())
  for(const b of pop.querySelectorAll('[data-related53]'))b.onclick=()=>detail(b.dataset.related53,back)
  for(const b of pop.querySelectorAll('[data-refquery53]'))b.onclick=()=>open(b.dataset.refquery53)
  const msg=$('msg51')
  $('copy51').onclick=async()=>{
   try{await navigator.clipboard.writeText(id);msg.textContent='已複製 '+id+'，可貼到城規會網站。'}
   catch{
    const field=document.createElement('input')
    field.readOnly=true;field.value=id;field.setAttribute('aria-label','手動複製申請編號')
    msg.textContent='請長按或選取以下編號複製。';msg.append(field);field.focus();field.select()
   }
  }
  const button=$('follow44')
  const mark=()=>button.textContent=stars[id]?'取消關注':'＋ 關注申請'
  mark();button.onclick=()=>{try{const next={...stars};if(next[id])delete next[id];else next[id]=day;localStorage.setItem(key,JSON.stringify(next));stars=next;mark()}catch{alertText('未能儲存至此裝置')}}
  if($('pin44'))$('pin44').onclick=()=>locate(r).catch(()=>alertText('參考地標未能載入'))
 }
 function list(){
  panel('規劃及改劃','<div class="p44"><div class="pair44"><button id="app44" aria-pressed="'+!plans+'">規劃申請</button><button id="oz44" aria-pressed="'+plans+'">法定圖則</button></div><input id="query44" aria-label="搜尋規劃紀錄" placeholder="地名＋用途、地段、門牌或編號">'+
  (plans?'':'<div class="pair44"><select aria-label="按推算地區" id="area44">'+opt('','全港地區')+[...new Set(db.items.map(r=>r[3]))].sort().map(t=>opt(t,t)).join('')+'</select><select aria-label="按申請用途" id="use44">'+opt('','全部用途')+opt('excludeSmall','隱藏小型屋宇')+opt('otherHome','其他住宅（未細分）')+[...new Set(db.items.flatMap(r=>r[2]))].map(t=>opt(t,t)).join('')+'</select></div><div class="pair44"><select aria-label="按規劃狀態" id="phase44">'+opt('','全部狀態')+opt('stars','我的關注')+opt('recent','近期決定（效力另核）')+opt('history','歷史及待核實')+opt('missing','未定位')+opt('landmark','只有參考地標')+Object.entries(labels).map(([k,v])=>opt(k,v)).join('')+opt('address','同門牌屋宇署紀錄')+'</select>'+refs.select()+'</div>')+
  '<small>資料截至 '+quarter(db.through[plans?1:0])+' · '+(plans?'圖則公告':'按編號合併，用途由本站推算。地段及門牌配對不計入附近發展總數。')+(db.issues.some(k=>!k.startsWith('legacy16:'))?' · 部分季度待核，沿用已核實紀錄':'')+(!plans&&db.issues.some(k=>k.startsWith('legacy16:'))?' · 部分季度的第 16 條紀錄待核，缺漏詳見「資料日期及覆蓋」':'')+'</small><div id="data44"></div>'+credit()+'</div>')
  $('app44').onclick=()=>{plans=false;filter='';list()}
  $('oz44').onclick=()=>{plans=true;filter='';list()}
  const input=$('query44');input.value=filter;let timer
  input.oninput=()=>{filter=input.value;clearTimeout(timer);timer=setTimeout(()=>{if(input.isConnected)fill()},150)}
  if(!plans){
   const a=$('area44'),u=$('use44'),s=$('phase44')
   a.value=district;u.value=cat;s.value=phase
   const e=$('evidenceFilter53')
   if(e)e.value=chosen53
   const apply=()=>{district=a.value;cat=u.value;phase=s.value;chosen53=e?.value||'';fill()}
   a.onchange=u.onchange=s.onchange=apply
   if(e)e.onchange=apply
  }
  fill()
 }
 function fill(count=35){
  limit=count
  const term=clean(filter),words=terms(filter),box=$('data44')
  const held=phase==='stars'&&!plans?Object.keys(stars).filter(k=>!db.byID.has(k)).length:0
  let a=plans?db.plans.filter(r=>words.every(t=>clean(r[0]+r[3]).includes(t))):db.items.filter(r=>refs.accept(r,chosen53)&&(!district||district===r[3])&&(!cat||(cat==='excludeSmall'?!r[2].includes('小型屋宇'):cat==='otherHome'?r[2].includes('住宅')&&!r[2].some(x=>['小型屋宇','分層／私人住宅'].includes(x)):r[2].includes(cat)))&&(!phase||(phase==='recent'?!historical(r)&&r.state!=='review':phase==='history'?historical(r)||r.state==='review':phase==='missing'?!refName(r):phase==='landmark'?!!refName(r):phase==='stars'?stars[r[0]]:phase==='address'?r[6].length:r.state===phase))&&match(r,words))
  if(term&&!plans)a.sort((r,s)=>rank(r,term)-rank(s,term))
  box.innerHTML='<h3 aria-live="polite">'+a.length+(plans?' 筆公告':' 宗申請')+'</h3>'+(held?'<small class="age5">另有 '+held+' 宗關注暫未收錄於公開資料，裝置仍保留關注。</small>':'')+(!a.length&&!plans?'<p>可試用申請編號、街道或地名加用途搜尋。資料未必列出俗名及所有處理中個案。</p>':'')+a.slice(0,limit).map(r=>plans?'<p><b>'+esc(r[0]+' · '+r[3])+'</b><br>'+r[1]+' · '+(r[2]?'核准圖':'草圖展示')+' · '+link(url(r[4],true),'公告資料')+'</p>':row(r)).join('')+(a.length>limit?'<button id="more44">再顯示 35 項</button>':'')
  bind(box)
  if($('more44'))$('more44').onclick=()=>fill(limit+35)
 }
 async function open(term='',area=''){
  const n=++seq;filter=term;cat=phase=chosen53='';district=area;plans=false
  panel('規劃及改劃','<p id="wait44">正在核對季度資料…</p>')
  try{await load();if(n===seq&&pop.open&&$('wait44'))list()}
  catch{if(n===seq&&$('wait44')){$('wait44').innerHTML='規劃紀錄未能載入。<button id="retry44">重新載入</button>';$('retry44').onclick=()=>open(term,area)}}
 }
 async function nearby(y,x,m){
  await Promise.all([load(),geo()])
  const a=nearRows(y,x,m)
  panel('附近規劃參考','<div class="p44"><h3>'+fmt(m)+' 內 · '+(a.length?a.length+' 宗有參考地標':'未有相符參考地標，仍可能有其他規劃')+'</h3><small>依地標直線距離篩選，不代表申請界線。未定位申請另見全港清單，不計入發展總數。</small>'+a.map(row).join('')+'<div id="clues5">正在核對附近地名…</div><button id="pAll44">全港規劃及改劃</button>'+credit()+'</div>')
  const box=$('clues5')
  clues(box,y,x,m,a).catch(()=>box.textContent='地名索引暫時未能載入')
  $('pAll44').onclick=()=>open();bind(pop)
 }
 function clear(){
  seq++;enabled=false;selected=null;layer?.remove();layer=null
  $('planChip44')?.remove();$('planOn44')?.setAttribute('aria-checked','false');window.Deck?.sync()
 }
 function chip(){
  $('planChip44')?.remove()
  if(!enabled||!$('chips30'))return
  const x=document.createElement('button');x.id='planChip44';x.textContent='規劃參考 ×';x.onclick=clear;$('chips30').prepend(x)
 }
 function render(){
  layer?.remove();layer=L.layerGroup().addTo(map)
  $('planOn44')?.setAttribute('aria-checked','true');chip()
  if(map.getZoom()<14){
   const cells=[]
   for(const [d,g] of Object.entries(base.zones)){
    const ll=L.geoJSON(g).getBounds().getCenter(),pt=map.latLngToContainerPoint(ll)
    if(cells.some(p=>Math.abs(pt.x-p.x)<96&&Math.abs(pt.y-p.y)<33))continue
    cells.push(pt)
    const total=db.items.filter(r=>r[3]===d).length
    const icon=L.divIcon({className:'zonePlan44',iconSize:[96,30],html:'<b>'+esc(d)+' '+total+'</b>'})
    L.marker(ll,{icon,title:d+'歷年規劃申請（按推算地區）'}).on('click',()=>open('',d)).addTo(layer)
   }
   return
  }
  const seen=new Set()
  for(const r of db.items){
   const pt=point(r)
   if(!pt||seen.has(pt))continue
   seen.add(pt)
   const all=db.items.filter(s=>point(s)===pt)
   const m=L.marker(pt,{icon:L.divIcon({className:'pinPlan44',iconSize:[34,34],html:'<b>規</b>'}),title:refName(r)+' · 參考地標',zIndexOffset:1000})
   m.on('click',()=>all.length===1?detail(r[0]):open(refName(r))).addTo(layer)
   if(selected&&point(selected)===pt)m.bindTooltip(refName(selected)+' · 參考地標',{permanent:true,direction:'top',offset:[0,-15]})
  }
 }
 async function locate(r){
  const n=++seq;await geo();if(n!==seq||!pop.open||!point(r))return
  pop.close();hide();closeD();enabled=true;selected=r;render();map.setView(point(r),17,{animate:false})
 }
 async function toggle(){
  if(enabled){clear();return}
  const n=++seq
  await Promise.all([load(),geo()]);if(n!==seq)return
  enabled=true;render();window.Deck?.sync()
 }
 map.on('zoomend',()=>{if(enabled)render()})
 async function updates(button){
  await load()
  const a=db.items.filter(r=>stars[r[0]]&&last(r)[0]>stars[r[0]])
  if(button.isConnected&&a.length)button.textContent='規劃關注 · '+a.length+' 宗有新決定 ›'
 }
 const hooks57=()=>({row,detail,credit,verdict,terms,match,through:quarter(db.through[0])})
 async function index56(){
  await load()
  if(!dictionary)dictionary=(await asset('localities5')).points
  if(!Object.keys(dictionary).length)throw Error('empty place index')
  const [groups,names,landmarks57]=await Promise.all([
   Local54.index56(db,dictionary,hooks57()),
   searchReady&&locs.length?{places:locs.slice()}:asset('names').catch(()=>null),
   searchReady&&estates.length?{places:estates.slice()}:asset('landmarks').catch(()=>null)
  ])
  return (await Clues57.build(db.items,groups,base.zones,undefined,names,landmarks57,missingRefs)).groups
 }
 // Resolve solely by the public application number. A place name cannot be substituted.
 async function detail56(id,back,shared){
  if(shared&&shared.hash!==location.hash)return
  panel('規劃紀錄','<p id="wait56">正在核對申請編號…</p>')
  const host=$('wait56')
  const live=()=>host.isConnected&&pop.open&&(!shared||shared.hash===location.hash)
  try{await load()}catch{
   if(live()){
    host.innerHTML='規劃紀錄未能載入。<button id="retryCase56">重新載入</button>'
    $('retryCase56').onclick=()=>detail56(id,back,shared)
   }
   return
  }
  if(!live())return
  const r=db.byID.get(id)
  if(!r){
   host.innerHTML='此版本未收錄這宗申請。<button id="findCase56">查看全港申請</button>'
   $('findCase56').onclick=()=>open()
   return
  }
  const [date,,result]=last(r)
  const changed=shared?.day&&(shared.day!==date||shared.result&&shared.result!==result)
  detail(id,back||(()=>open(id)),changed?'目前紀錄與分享時的審議日期或結果不同，請核對下方審議紀錄。':'')
 }
 function case56(hash){
  if(hash!==location.hash)return
  const ref=Card56.parse(hash,verdict)
  if(!ref){alertText('規劃申請連結無效');return}
  return detail56(ref.id,null,ref)
 }
 async function local54(y,x){
  await load()
  if(!dictionary)dictionary=(await asset('localities5')).points
  if(!Object.keys(dictionary).length)throw Error('empty place index')
  return Local54.prepare(db,dictionary,hooks57(),y,x)
 }
 return {case56,detail56,index56,local54,updates,saved,restore,hint,count,nearby,open,toggle,clear,chip,preview,active:()=>enabled}
})()
