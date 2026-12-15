window.Plan44=(()=>{
 let db,places,task,layer,selected,enabled=false,filter='',district='',cat='',phase='',plans=false,limit=35,stars={},seq=0
 const key='atlas.planning.follow.v1'
 stars=PlanEntry.follows()
 const special={
  'A/YL/263':['恆香餅廠原址一帶 · 擬議安老院舍','3064088746','恆香製餅廠地標','大旗嶺 安老院 老人院 恒香 老餅家 hang heung'],
  'Y/YL/19':['恆香餅廠旁 · 私人住宅改劃','3063938224','十八鄉路與大樹下東路交界','新世界 大樹下東路 恒香 residential hang heung']
 }
 const verdict={expired:'已失效／撤銷',yes:'獲批／同意',partial:'部分同意',cond:'有條件批准',temp:'臨時批准',no:'拒絕／不同意',withdraw:'撤回',wait:'延期審議',check:'結果待核'}
 const bd={53:'圖則獲批',54:'獲准施工',55:'申報動工',56:'獲發佔用許可證'}
 const labels={expired:'已失效／撤銷',pending:'審議中',permit:'獲批／同意',zone:'改劃已核准',review:'待核實',ended:'拒絕／撤回'}
 const credit=()=>'<small class="pc44"><a href="plan-points.json" download>參考地標資料庫</a> · <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors · ODbL 1.0</a><br>'+esc(db.credit)+' <a href="https://data.gov.hk/tc-data/dataset/tpd-tpb1-planning-applications-considered-by-the-tpb" target="_blank" rel="noopener">資料集</a><br>只含 2019 年起已審議紀錄。超過兩年的許可列作待核實。圖則公告按圖號追蹤，不代表每宗申請已獲批准。</small>'
 const clean=s=>norm(s).replaceAll('安老院舍','安老').replaceAll('养老院','安老').replaceAll('護老院','安老').replaceAll('护老院','安老').replaceAll('長者院舍','安老').replaceAll('长者院舍','安老').replaceAll('恆','恒').replaceAll('老人院','安老').replaceAll('安老院','安老')
 const last=r=>r[4].at(-1)
 const title=r=>special[r[0]]?.[0]||r[2].join('、')+' · '+r[0]
 const point=r=>special[r[0]]?places?.nodes[special[r[0]][1]]:places?.points[r[5]]
 const refName=r=>special[r[0]]?.[2]||r[5]
 const quarter=q=>q.slice(0,4)+' Q'+q.slice(4)
 const url=(q,plan=false)=>'https://www.ozp.tpb.gov.hk/api/'+(plan?'OZPStatistic':'APPStatistic')+'?year='+q.slice(0,4)+'&quarter='+q[4]+'&type=xml'
 const link=(u,t)=>'<a href="'+esc(u)+'" rel="noopener noreferrer" target="_blank">'+esc(t)+' ↗</a>'
 const gazette='https://www.info.gov.hk/gia/general/202604/10/P2026041000195p.htm'
 function stage(r){
  const [date,s,d]=last(r)
  if(d==='expired')return 'expired'
  if(['no','withdraw'].includes(d))return 'ended'
  if(r[0]==='Y/YL/19'&&date==='2025-01-10'&&d==='partial'&&db.confirmed)return 'zone'
  if(d==='check'||d==='temp'||Date.parse(currentHK())-Date.parse(date)>365*2*86400000)return 'review'
  return d==='wait'?'pending':'permit'
 }
 const historical=r=>['expired','ended'].includes(r.state)
 const reason=r=>refName(r)?'參考地標 · '+refName(r)+'，只供辨認附近位置。':
  /多個地段|部分|政府土地|政府用地/.test(r[1])?'涉及多個地段、部分用地或政府土地，未核實申請範圍。':
  /地段|丈量約份/.test(r[1])?'地段編號未有可公開核實的對應位置。':'未能從地址確認唯一參考地標。'
 const group51=r=>historical(r)?'已結束／失效紀錄':r.state==='review'?'歷史或效力待核':'最近決定 · 非施工狀態'
 function index(r){
  r.text=clean([r[0],title(r),r[1],r[2].join(''),r[3],special[r[0]]?.[3],refName(r)].join(' '))
  r.state=stage(r)
  if(r[2].includes('小型屋宇'))r.text+='丁屋'
  if(r[2].includes('分層／私人住宅'))r.text+='分層住宅私人住宅'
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
   try{worker.postMessage({id,term})}catch{stop()}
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
  if(button.isConnected)button.textContent=(n?'另有 '+n+' 宗規劃地標':'未有可定位申請')+' · 查看地名線索 ›'
 }
 async function clues(box,y,x,m,exclude){
  if(!dictionary)dictionary=(await asset('localities5')).points
  const names=Object.entries(dictionary).filter(([k,p])=>map.distance([y,x],p)<=m).sort((a,b)=>map.distance([y,x],a[1])-map.distance([y,x],b[1]))
  const groups=[]
  for(const [k] of names){
   const rows=db.items.filter(r=>!exclude.includes(r)&&!point(r)&&r[1].includes(k))
   if(rows.length)groups.push([k,rows.length])
   if(groups.length===12)break
  }
  if(!box.isConnected)return
  box.innerHTML='<h3>附近地名相關申請</h3><small>按附近地名搜尋全港歷史地址，可能同名或重疊，距離未核實。以下不計入半徑統計。</small><div class="pair44">'+groups.map(([k,n])=>'<button data-name="'+esc(k)+'">'+esc(k)+' · '+n+'</button>').join('')+'</div>'+(!groups.length?'<p>未找到相符地名，仍可能有地段編號申請。</p>':'')+'<small><a download href="localities5.json">地名索引 · © OpenStreetMap contributors · ODbL 1.0</a></small>'
  for(const b of box.querySelectorAll('[data-name]'))b.onclick=async()=>{await open(b.dataset.name);if($('data44')){let k=b.dataset.name;let rows=db.items.filter(r=>!point(r)&&r[1].includes(k));$('data44').innerHTML='<h3>'+esc(k)+' · '+rows.length+' 宗未定位申請</h3><small>限地址原文相符，改動篩選即恢復全港搜尋。</small>'+rows.map(row).join('');bind($('data44'))}}
 }
 async function saved(){await open();if($('phase44')){phase='stars';$('phase44').value=phase;fill()}}
 function restore(v){stars=v}
 async function load(){
  if(!task)task=asset('planning').then(d=>{
   db=d;db.confirmed=d.plans.some(p=>p[0]==='S/YL/29'&&p[1]==='2026-04-10'&&p[2]===1)
   return prepare()
  }).catch(e=>{task=null;throw e})
  await task
 }
 async function geo(){if(!places)places=await asset('plan-points')}
 function match(r,t){return !t||r.text.includes(t)}
 function rank(r,t){return clean(r[0])===t?0:special[r[0]]&&t?1:2}
 function row(r){
  const [day,s,d]=last(r)
  return '<button class="drow rec44" data-case="'+r[0]+'"><span class="st44 '+r.state+'">'+labels[r.state]+'</span><b>'+esc(title(r))+(stars[r[0]]&&day>stars[r[0]]?' · 關注後有新決定':'')+'</b><small>'+esc(r[3])+' · '+day+' · '+verdict[d]+'</small><small>'+esc(r[1].slice(0,68))+'</small><small>'+group51(r)+' · '+(refName(r)?'僅有地標':'未定位')+'</small></button>'
 }
 function bind(box){for(const b of box.querySelectorAll('[data-case]'))b.onclick=()=>detail(b.dataset.case)}
 async function preview(box,t){
  await load();if(!box.isConnected)return
  const term=clean(t),rows=await find(term)
  if(!box.isConnected)return
  if(term)rows.sort((a,b)=>rank(a,term)-rank(b,term))
  const btn=$('ps44')
  if(btn)btn.textContent='規劃申請 · '+rows.length+' 宗（含歷史）　›'
  box.innerHTML=rows.slice(0,quickKey==='規劃'?8:term&&(/^[ay][a-z0-9]+$|香|安老|醫療|学校|商場|商场/.test(term)||!choices.length)?2:0).map(row).join('')
  if(rows.length)for(const el of $('results').querySelectorAll('p,.row'))if(el.textContent.includes('未找到項目')||el.textContent.includes('主要發展清單 · 0')||el.textContent.includes('主要清單未有')||el.textContent.includes('找不到相符地點'))el.hidden=true
  for(const el of box.querySelectorAll('[data-case]'))el.onclick=()=>{filter=t;district=cat=phase='';plans=false;detail(el.dataset.case)}

 }
 function detail(id){
  const r=db.byID.get(id);if(!r)return
  const [day,s,d]=last(r)
  const official=r[4].slice().reverse().map(([date,section,decision,q])=>{
   const x=(q==='20212'||q==='20213')&&section==='16'
   return '<li><strong>'+date+'　'+verdict[decision]+'</strong><br>第 '+section+' 條 · '+link(x?url(q).replace('&type=xml',''):url(q),quarter(q)+(x?' 試算表':' XML'))+'</li>'
  }).join('')
  const notice=id==='Y/YL/19'&&db.confirmed?'<li><strong>2026-04-10　分區計劃大綱圖獲核准</strong><p>十八鄉路與大樹下東路交界用地改劃為住宅（甲類）9。伙數、工程範圍及動工日期仍需另查。</p>'+link(gazette,'政府公告 · S/YL/29')+'</li>':''
  const addr=r[6].length?'<details><summary>同門牌屋宇署紀錄 · '+r[6].length+'</summary><p>可能屬其他單位或不同工程，不用作判定本案進度。</p>'+r[6].map(([date,n])=>date+'　'+bd[n]).join('<br>')+'<p>'+link('https://data.gov.hk/tc-data/dataset/hk-bd-opendata-monthly-digests','屋宇署月報')+'</p></details>':''
  panel('規劃紀錄','<div class="p44"><button id="back44">‹ 返回清單</button><h3>'+esc(title(r))+'</h3><span class="st44 '+r.state+'">'+labels[r.state]+'</span>'+esc(id)+'<div class="pair44 verify51"><button id="copy51">複製申請編號</button>'+link('https://www.tpb.gov.hk/tc/application-search.html','城規會查詢')+'</div><small id="msg51" role="status">在城規會網站貼上編號查閱個案。</small><p>'+esc(r[1])+'</p><p>'+esc(r[2].join(' · '))+'</p><small>地區及用途由本站推算。'+(r.state==='review'?'現時效力未核實。':'')+'規劃決定不等同施工或落成，未有後續紀錄也不代表許可已失效。</small>'+
   '<div class="pair44">'+(refName(r)?'<button id="pin44">查看參考地標</button>':'')+'<button id="follow44"></button></div>'+
   '<small class="age5">'+esc(reason(r))+' 不計入附近發展總數及分享圖。</small>'+
   '<h3>決定及公告</h3><ol>'+notice+official+'</ol>'+addr+credit()+'</div>')
  $('back44').onclick=list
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
  panel('規劃及改劃','<div class="p44"><div class="pair44"><button id="app44" aria-pressed="'+!plans+'">規劃申請</button><button id="oz44" aria-pressed="'+plans+'">法定圖則</button></div><input id="query44" aria-label="搜尋規劃紀錄" placeholder="恆香、街道、申請或圖則編號">'+
  (plans?'':'<div class="pair44"><select aria-label="按推算地區" id="area44">'+opt('','全港地區')+[...new Set(db.items.map(r=>r[3]))].sort().map(t=>opt(t,t)).join('')+'</select><select aria-label="按申請用途" id="use44">'+opt('','全部用途')+opt('excludeSmall','隱藏小型屋宇')+opt('otherHome','其他住宅（未細分）')+[...new Set(db.items.flatMap(r=>r[2]))].map(t=>opt(t,t)).join('')+'</select></div><select aria-label="按規劃狀態" id="phase44">'+opt('','全部狀態')+opt('stars','我的關注')+opt('recent','近期決定（效力另核）')+opt('history','歷史及待核實')+opt('missing','未定位')+opt('landmark','只有參考地標')+Object.entries(labels).map(([k,v])=>opt(k,v)).join('')+opt('address','同門牌屋宇署紀錄')+'</select>')+
  '<small>資料截至 '+quarter(db.through[plans?1:0])+' · '+(plans?'圖則公告':'按編號合併。住宅細分按用途字眼推算，未細分不代表大型發展。規劃紀錄不計入附近發展總數')+(db.issues.length?' · 部分來源待更新，沿用已驗證資料':'')+'</small><div id="data44"></div>'+credit()+'</div>')
  $('app44').onclick=()=>{plans=false;filter='';list()}
  $('oz44').onclick=()=>{plans=true;filter='';list()}
  const input=$('query44');input.value=filter;let timer
  input.oninput=()=>{filter=input.value;clearTimeout(timer);timer=setTimeout(()=>{if(input.isConnected)fill()},150)}
  if(!plans){
   const a=$('area44'),u=$('use44'),s=$('phase44')
   a.value=district;u.value=cat;s.value=phase
   a.onchange=u.onchange=s.onchange=()=>{district=a.value;cat=u.value;phase=s.value;fill()}
  }
  fill()
 }
 function fill(count=35){
  limit=count
  const term=clean(filter),box=$('data44')
  let a=plans?db.plans.filter(r=>clean(r[0]+r[3]).includes(term)):db.items.filter(r=>(!district||district===r[3])&&(!cat||(cat==='excludeSmall'?!r[2].includes('小型屋宇'):cat==='otherHome'?r[2].includes('住宅')&&!r[2].some(x=>['小型屋宇','分層／私人住宅'].includes(x)):r[2].includes(cat)))&&(!phase||(phase==='recent'?!historical(r)&&r.state!=='review':phase==='history'?historical(r)||r.state==='review':phase==='missing'?!refName(r):phase==='landmark'?!!refName(r):phase==='stars'?stars[r[0]]:phase==='address'?r[6].length:r.state===phase))&&match(r,term))
  if(term&&!plans)a.sort((r,s)=>rank(r,term)-rank(s,term))
  box.innerHTML='<h3 aria-live="polite">'+a.length+(plans?' 筆公告':' 宗申請')+'</h3>'+a.slice(0,limit).map(r=>plans?'<p><b>'+esc(r[0]+' · '+r[3])+'</b><br>'+r[1]+' · '+(r[2]?'核准圖':'草圖展示')+' · '+link(url(r[4],true),'公告資料')+'</p>':row(r)).join('')+(a.length>limit?'<button id="more44">再顯示 35 項</button>':'')
  bind(box)
  if($('more44'))$('more44').onclick=()=>fill(limit+35)
 }
 async function open(term='',area=''){
  const n=++seq;filter=term;cat=phase='';district=area;plans=false
  panel('規劃及改劃','<p id="wait44">正在核對季度資料…</p>')
  try{await load();if(n===seq&&pop.open&&$('wait44'))list()}
  catch{if(n===seq&&$('wait44')){$('wait44').innerHTML='規劃紀錄未能載入。<button id="retry44">重新載入</button>';$('retry44').onclick=()=>open(term,area)}}
 }
 async function nearby(y,x,m){
  await Promise.all([load(),geo()])
  const a=nearRows(y,x,m)
  panel('附近規劃參考','<div class="p44"><h3>'+fmt(m)+' 內 · '+(a.length?a.length+' 宗有參考地標':'未有可定位申請，仍可能有其他規劃')+'</h3><small>依地標直線距離篩選，不代表申請界線。未定位申請另見全港清單，不計入發展總數。</small>'+a.map(row).join('')+'<div id="clues5">正在核對附近地名…</div><button id="pAll44">全港規劃及改劃</button>'+credit()+'</div>')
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
 return {updates,saved,restore,hint,count,nearby,open,toggle,clear,chip,preview,active:()=>enabled}
})()
