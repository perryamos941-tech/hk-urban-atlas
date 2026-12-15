window.Rail=(()=>{
 const phases={study:'研究／藍圖',plan:'規劃及設計',approved:'已批准',build:'建設階段',open:'已通車'}
 const colors={study:'#687782',plan:'#8546ab',approved:'#246bb0',build:'#bd5009',open:'#17734b'}
 const kinds={line:'新線及延線',station:'增設車站',cross:'跨境鐵路',green:'智慧綠色運輸'}
 const layer=L.layerGroup().addTo(map),ink=L.canvas({padding:.18,tolerance:9}),card=document.createElement('article')
 let news,geo,loading,on=false,selected=null,epoch=0,queued=0,opts={lines:true,points:true,study:false,past:false,year:0,kind:''},stars={}
 const prefs='atlas.rail.prefs',starKey='atlas.rail.stars'
 function save(k,v){try{localStorage.setItem(k,v)}catch{alertText('本機儲存不可用')}}
 try{
  stars=JSON.parse(localStorage.getItem(starKey))||{}
  const o=JSON.parse(localStorage.getItem(prefs))
  if(o&&[0,5,10,15].includes(o.year)&&(o.kind===''||Object.hasOwn(kinds,o.kind)))opts={...opts,...o}
 }catch{}
 card.id='railCard';card.hidden=true;card.setAttribute('aria-label','鐵路詳情');$('map').after(card)
 const rows=()=>Object.values(news.rows)
 const geom=r=>geo.layers[r.id]||{points:[],tracks:{}}
 const ll=p=>L.latLng(p.p[1],p.p[0])
 const stop=(r,j)=>geom(r).points.find(x=>x.order===j)
 const era=r=>r.year?r.year+' 年'+r.milestone:'日期待公布'
 const title=(r,s)=>s?s.n+'站':r.name
 const label=(r,s)=>s&&r.name!==title(r,s)?title(r,s)+' · '+r.name:r.name
 const phase=r=>phases[r.phase]
 const stale=(s,d)=>Date.now()-Date.parse(s)>d*86400000
 async function load(){
  if(!loading)loading=Promise.all([asset('rail-news'),asset('rail-osm')]).then(([n,g])=>{news=n;geo=g}).catch(e=>{loading=null;throw e})
  await loading
 }
 function close(){if(!selected)return;selected=null;card.hidden=true;update()}
 function reset(){on=false;close();layer.clearLayers();opts={lines:true,points:true,study:false,past:false,year:0,kind:''};save(prefs,JSON.stringify(opts));save('atlas.rail.on','0');epoch++;railEntry.chip()}
 function eligible(r){
  return (r.phase!=='study'||opts.study)&&(r.phase!=='open'||opts.past)&&(!opts.kind||r.kind===opts.kind)&&(!opts.year||r.year&&r.year<=Number(currentHK().slice(0,4))+opts.year)
 }
 function cover(r){
  if(zone.value&&!r.zones.includes(zone.value))return false
  if(!viewBox&&!radiusM)return true
  const g=geom(r)
  return g.points.some(p=>inArea({type:'Point',coordinates:p.p}))||Object.values(g.tracks).some(c=>inArea({type:'LineString',coordinates:c}))
 }
 function update(){
  if(!on||!geo){layer.clearLayers();return}
  if(!queued)queued=requestAnimationFrame(()=>{queued=0;draw()})
 }
 function draw(){
  layer.clearLayers()
  if(!on||!geo)return
  const z=map.getZoom(),bounds=map.getBounds().pad(.22),pins=[],cells=new Map()
  for(const r of rows()){
   const active=selected?.id===r.id
   if(!active&&(!eligible(r)||!cover(r)))continue
   const color=colors[r.phase],g=geom(r)
   if(opts.lines||active)for(const c of Object.values(g.tracks)){
    const coords=c.map(([x,y])=>[y,x])
    if(!bounds.intersects(L.latLngBounds(coords)))continue
    const dash=r.phase==='plan'?'8 5':r.phase==='study'?'3 6':r.phase==='approved'?'10 4':null
    if(active)L.polyline(coords,{renderer:ink,weight:9,color:'#ffffff',interactive:false}).addTo(layer)
    L.polyline(coords,{renderer:ink,color,weight:active?5:3.5,opacity:active?1:.86,dashArray:dash,bubblingMouseEvents:false}).on('click',()=>open(r.id)).addTo(layer)
   }
   if(!opts.points&&!active)continue
   for(const p of g.points){
    if(!bounds.contains(ll(p))||!active&&!inArea({type:'Point',coordinates:p.p}))continue
    const pt=map.latLngToContainerPoint(ll(p))
    pins.push({pt,r,p,active,color})
   }
  }
  const marked=[]
  pins.sort((a,b)=>Number(b.active)-Number(a.active))
  for(const item of pins){
   const {pt,p,r,color,active}=item
   const cluster=marked.find(m=>m.pt.distanceTo(pt)<(z<13?29:21))
   if(cluster){cluster.all.push(item);continue}
   marked.push({...item,all:[item]})
  }
  const taken=[],size=map.getSize()
  for(const {r,p,pt,color,active,all}of marked){
   const group=all.length>1,w=p.n.length*15+41,left=pt.x+10,top=pt.y-14
   const display=!group&&(z>=14||active||z>=12&&stars[r.id])&&left+w<size.x-4&&top>82&&top<size.y-115&&!taken.some(([x,y,v])=>Math.abs(y-top)<32&&left<x+v&&left+w>x)&&!marked.some(m=>m.pt!==pt&&Math.abs(m.pt.y-pt.y)<22&&m.pt.x>left&&m.pt.x<left+w)
   if(display)taken.push([left,top,w])
   const name=display?'<span>'+esc(p.n)+'站</span>':''
   const html='<i style="--rc:'+color+'" class="'+(group?'many':r.phase==='build'?'built':'')+'">'+(group?all.length:'')+'</i>'+name
   L.marker(ll(p),{title:group?all.length+' 個鐵路站位':label(r,p),keyboard:true,zIndexOffset:active?1800:850,icon:L.divIcon({className:'railPin',iconSize:[30,30],iconAnchor:[15,15],html})})
   .on('click',()=>group?results('相近站位',all.map(x=>[x.r,x.p])):open(r.id,p.order)).addTo(layer)
  }
 }
 map.on('moveend',update)
 function set(value,remember=true){
  on=value
  if(remember)save('atlas.rail.on',on?'1':'0')
  if(!on)close()
  window.Deck?.sync();railEntry.chip();update()
 }
 async function toggle(force){
  const n=++epoch
  if(on&&force!==true){set(false);return}
  if($('railSwitch'))$('railSwitch').setAttribute('aria-busy','true')
  try{await load();if(epoch===n)set(true)}finally{$('railSwitch')?.removeAttribute('aria-busy')}
 }
 function links(el,arr){
  el.innerHTML=arr.map(([r,p,d],i)=>'<button class="railRow" data-train="'+i+'"><b>'+esc(label(r,p))+'</b><small>'+esc((d!==undefined?Math.round(d).toLocaleString()+' 米 · ':'')+phase(r)+' · '+era(r)+(!geo.layers[r.id]?' · 位置待核':''))+'</small></button>').join('')||'<p>沒有符合條件的項目。</p>'
  el.querySelectorAll('[data-train]').forEach(b=>b.onclick=()=>{const [r,p]=arr[+b.dataset.train];open(r.id,p?.order,true)})
 }
 function results(t,a,note=''){panel(t,'<small>'+esc(note)+'</small><div id="railRows"></div>');links($('railRows'),a)}
 async function nearest(){
  await load()
  const c=anchor?L.latLng(anchor[1],anchor[2]):map.getCenter()
  const a=rows().filter(r=>r.phase!=='open').flatMap(r=>geom(r).points.map(p=>[r,p,c.distanceTo(ll(p))])).sort((a,b)=>a[2]-b[2])
  results('附近未來車站',a.slice(0,12),(anchor?anchor[0]:'地圖中心')+' · 按參考站位直線距離排序，並非步行距離。')
 }
 async function saved(){
  await load()
  const a=Object.keys(stars).flatMap(key=>{const [k,j]=key.split('.'),r=new Map(Object.entries(news.rows)).get(k);return r?[[r,stop(r,+j)]]:[]})
  results('鐵路收藏',a,'只儲存於此瀏覽器。可從路線或車站卡加入收藏。')
 }
 function status(){
  const n=Object.keys(geo.layers).length,m=Object.values(geo.layers).reduce((s,g)=>s+g.points.length,0)
  return '<details class="railStatus"><summary>資料覆蓋及更新 · '+n+' 項有位置，'+m+' 個站位</summary><p>公報檢查 '+esc(news.checked.slice(0,16).replace('T',' '))+' HKT'+(stale(news.checked,.5)?' · 可能延遲':'')+'<br>OSM '+esc(geo.stamp.slice(0,10))+' UTC'+(stale(geo.stamp,9)?' · 可能延遲':'')+'</p><p>待核公報 '+news.pending.length+' 篇 · 地圖待核 '+geo.review.length+' 項'+(news.gap?' · RSS 曾可能缺期 '+esc(news.gap):'')+'</p>'+news.pending.slice(-10).reverse().map(([date,url])=>'<a target="_blank" rel="noopener" href="'+esc(url)+'">'+esc(date)+' 公報待核 ↗</a><br>').join('')+'<p>'+esc(news.credit)+'</p><a href="rail-osm.json" download>© OpenStreetMap contributors · ODbL 1.0 下載</a></details>'
 }
 async function list(){
  await load()
  panel('未來鐵路','<div id="railFilters"><button id="railNear">附近車站</button><button id="railSaved">我的收藏</button><select aria-label="鐵路類別" id="railKind"><option value="">所有鐵路類別</option>'+Object.entries(kinds).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('')+'</select><select id="railHorizon" aria-label="目標年份"><option value="0">全部目標年份</option>'+[5,10,15].map(n=>'<option value="'+n+'">'+n+' 年內有工程目標</option>').join('')+'</select>'+
   ['lines','points','study','past'].map((k,i)=>'<label><input type="checkbox" data-rail="'+k+'" '+(opts[k]?'checked':'')+'>'+['參考走線','車站位置','研究中','已通車'][i]+'</label>').join('')+
   '<small>線色按工程階段區分。紫色虛線為規劃，藍色為獲批，橙色為建設。年份包括竣工及結構工程目標。</small></div><button class="railPrimary" id="railShow">套用並查看地圖</button>'+status()+'<h3 id="railTotal"></h3><div id="railRows"></div>')
  $('railNear').onclick=nearest;$('railSaved').onclick=saved
  $('railKind').value=opts.kind;$('railHorizon').value=opts.year
  function fill(){
   const a=rows().filter(r=>eligible(r)&&cover(r)).sort((a,b)=>(a.year||9999)-(b.year||9999))
   $('railTotal').textContent=(zone.value|| (viewBox||radiusM?'範圍內':'全港'))+' · '+a.length+' 項及分期'
   links($('railRows'),a.map(r=>[r]))
  }
  $('railFilters').onchange=e=>{
   const t=e.target
   if(t.dataset.rail)opts[t.dataset.rail]=t.checked
   opts.kind=$('railKind').value;opts.year=+$('railHorizon').value
   save(prefs,JSON.stringify(opts));fill();update()
  }
  $('railShow').onclick=()=>{if(!opts.lines&&!opts.points)return alertText('請選擇走線或站位');pop.close();hide();closeD();set(true)}
  fill()
 }
 function focus(r,p){
  const g=geom(r),all=g.points.map(ll)
  Object.values(g.tracks).forEach(c=>c.forEach(([x,y])=>all.push([y,x])))
  if(!all.length)return
  const size=map.getSize()
  const pad={paddingTopLeft:[36,119],paddingBottomRight:[mob()?36:410,Math.min(size.y*.44,380)],maxZoom:16,animate:false}
  map.fitBounds(L.latLngBounds(p?[ll(p)]:all),pad)
 }
 async function nearby(r,p){
  const c=ll(p)
  const local=data.filter(d=>!['done','stale','withdrawn'].includes(d.phase)&&d.g.length).map(d=>[d,distance(d,c.lat,c.lng)]).filter(x=>x[1]<=1000).sort((a,b)=>a[1]-b[1])
  panel('車站附近 1 公里','<p>'+esc(p.n)+'站 · 直線距離，附近項目未必與鐵路有關。</p><div id="railOther">正在核對附近工程…</div><h3>發展項目 · '+local.length+'</h3>'+local.slice(0,40).map(([d,m])=>'<button class="railRow" onclick="openProject('+d.idx+')">'+esc(d.title)+' · '+Math.round(m)+' 米</button>').join(''))
  const el=$('railOther')
  const [cnp,xp]=await Promise.allSettled([asset('cnp'),asset('permits')])
  if(!el.isConnected)return
  const noise=cnp.value?.rows.filter(v=>!v.wide&&!v.missing&&v.start<=currentHK()&&v.end>=currentHK()&&c.distanceTo([v.y,v.x])<=1000)
  const pts=xp.value?.groups.filter(v=>v.end>=currentHK()&&v.start<=currentHK()&&c.distanceTo([(v.bounds[1]+v.bounds[3])/2,(v.bounds[0]+v.bounds[2])/2])<=1000)
  const roads=pts?[...new Set(pts.map(x=>x.id))]:null
  el.innerHTML='<h3>有效噪音許可證 · '+(noise?.length??'未能取得')+'</h3>'+(noise||[]).slice(0,8).map((v,i)=>'<button data-rnoise="'+i+'">'+esc(v.id)+'</button>').join('')+'<h3>准許期內挖掘證 · '+(roads?.length??'未能取得')+'</h3><small>按分段範圍中心估算，僅列最近範圍內部分紀錄。</small>'+(roads||[]).slice(0,8).map(v=>'<button data-rroad="'+esc(v)+'">'+esc(v)+'</button>').join('')
  el.querySelectorAll('[data-rnoise]').forEach(b=>b.onclick=()=>Env.open(noise[+b.dataset.rnoise].id))
  el.querySelectorAll('[data-rroad]').forEach(b=>b.onclick=async()=>{window.Deck??=initDeck();close();(await ensureWorks())?.locate(b.dataset.rroad)})
 }
 async function open(k,j,move=false){
  await load()
  if(!Object.hasOwn(news.rows,k))return alertText('這個鐵路項目未獲確認')
  const r=news.rows[k],g=geom(r),p=stop(r,j),key=k+(p?'.'+p.order:'')
  if(j!==undefined&&!p)return alertText('此車站位置暫時待核')
  pop.close();hide();closeD()
  selected=r;set(true,false)
  const review=geo.review.filter(a=>a[0]===k).map(a=>a[1])
  const timeline=[...r.events,...r.history.map(([d,a,b,u])=>[d,(phases[a]||a)+' → '+(phases[b]||b),u]),...geo.history.filter(a=>a[1]===k).map(([d,,t])=>[d,t,''])].sort((a,b)=>b[0].localeCompare(a[0]))
  const proximity=anchor&&p?' · 距選定位置 '+Math.round(ll(p).distanceTo([anchor[1],anchor[2]]))+' 米':''
  card.innerHTML='<header><button id="railClose" aria-label="關閉鐵路詳情">×</button><button id="railExpand" aria-label="切換高度">↕</button><small>'+esc((p?r.name:r.parent||kinds[r.kind])+' · '+phase(r))+'</small><h2>'+esc(title(r,p))+'</h2></header>'+
   '<b>'+esc(era(r)+proximity)+'</b><p>'+(!geo.layers[k]?'位置待核，暫不繪製。':'OSM 參考'+(Object.keys(g.tracks).length?'走線及':'')+'站位，非官方工程界線。站名可能為暫稱。')+esc(review.join(' · '))+'</p>'+
   '<div><button id="railFull">'+(p?'查看全線':'查看位置')+'</button>'+(p?'<button id="railAround">附近工程</button>':'')+'<button id="railStar">'+(stars[key]?'★ 已關注':'☆ 關注')+'</button><button id="railShare">分享</button></div>'+
   (g.points.length?'<h3>項目站位 · '+g.points.length+'</h3>'+g.points.map(s=>'<button data-rstop="'+s.order+'" aria-pressed="'+(s===p)+'">'+esc(s.n)+'站</button>').join(''):'')+
   (r.eia?'<p><button id="railEIA">相關環評 · '+esc(r.eia)+'</button></p>':'')+
   (timeline.length?'<h3>發展紀錄</h3>'+timeline.map(([d,t,u])=>'<p>'+esc(d+'　'+t)+(u?' <a href="'+esc(u)+'" target="_blank" rel="noopener">原文 ↗</a>':'')+'</p>').join(''):'')+
   '<a href="'+esc(r.source)+'" target="_blank" rel="noopener">政府資料 ↗</a>　<button id="railAll">所有鐵路</button><small>階段與年份以所屬項目為準，未必代表每個站的個別工期。© OpenStreetMap contributors · 政府新聞處</small>'
  card.hidden=false;card.scrollTop=0;card.classList.remove('high')
  $('railClose').onclick=close;$('railExpand').onclick=()=>card.classList.toggle('high')
  $('railFull').disabled=!geo.layers[k];$('railFull').onclick=()=>open(k,undefined,true)
  $('railAll').onclick=list
  if(p)$('railAround').onclick=()=>nearby(r,p)
  $('railStar').onclick=()=>{if(stars[key])delete stars[key];else stars[key]=1;save(starKey,JSON.stringify(stars));$('railStar').textContent=stars[key]?'★ 已關注':'☆ 關注';update()}
  $('railShare').onclick=()=>{
   panel('分享鐵路','<p>只包含項目及站位編號。</p><input id="railURL" readonly aria-label="分享網址"><button id="railCopy">複製連結</button>')
   $('railURL').value=location.origin+location.pathname+'#rail='+key
   $('railCopy').onclick=async()=>{try{await navigator.clipboard.writeText($('railURL').value);$('railCopy').textContent='已複製'}catch{$('railURL').select()}}
  }
  if(r.eia)$('railEIA').onclick=()=>Env.open(r.eia)
  card.querySelectorAll('[data-rstop]').forEach(b=>b.onclick=()=>open(k,+b.dataset.rstop,true))
  if(move||p)focus(r,p)
  update()
 }
 return {enabled:()=>on,toggle,open,close,reset,list,nearest,saved,update}
})()
