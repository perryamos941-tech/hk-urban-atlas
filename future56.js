// Dedicated planning view. Project geometry is read from the existing release.
// Place labels are search anchors only. Never pass them to project or distance APIs.
window.Future56=(()=>{
 const layer=L.layerGroup().addTo(map),centres=new Map()
 const records=[...new Map(data.filter(r=>['plan','forecast'].includes(r.phase)&&r.g?.length&&!r.missing&&!territoryPlan(r)).map(r=>[r.pid,r])).values()]
 const ids=new Set(records.map(r=>r.pid))
 const points=[],paths=[]
 for(const r of records)for(const g of r.g){
  if(['Point','MultiPoint'].includes(g.type)){
   for(const [x,y] of g.type==='Point'?[g.coordinates]:g.coordinates)points.push({r,ll:L.latLng(y,x)})
  }else if(['LineString','MultiLineString'].includes(g.type)){
   const route=L.geoJSON(g,{renderer:projects,style:{color:'#1860b0',weight:5,dashArray:'9 5',opacity:.9},bubblingMouseEvents:false})
   route.on('click',()=>pick(r,false))
   paths.push({r,route,parts:g.type==='LineString'?[g.coordinates]:g.coordinates})
  }
 }
 // Use a segment/box test, not just the route's overall bounding box.
 function intersects(bounds,parts){
  const box=L.bounds([bounds.getWest(),bounds.getSouth()],[bounds.getEast(),bounds.getNorth()])
  for(const part of parts)for(let i=1;i<part.length;i++)
   if(L.LineUtil.clipSegment(L.point(part[i-1]),L.point(part[i]),box))return true
  return false
 }
 let state=0,groups=null,task=null,revision=0,frame=0,visible=[],labels=[],failed=false
 const status=()=>state
 const other=rows=>state&4?rows.filter(r=>!ids.has(r.pid)):[]
 const count=a=>new Set(a.flatMap(g=>g.rows.map(r=>r[0]))).size
 const title=r=>(r.phase==='plan'?'規劃／研究':'房屋預測')+(r.period?' · '+(r.category==='de'?'預計供地 ':'預計落成 ')+r.period:'')
 function list(rows,heading='項目位置'){
  panel(heading,'<div id="projects56"><p>'+rows.length+' 筆來源紀錄 · 按項目編號去重。供地與落成屬不同階段，預計年份可能更改。</p>'+
   [...rows].sort((a,b)=>a.title.localeCompare(b.title,'zh-HK')).map(r=>'<button type="button" class="record56" data-id56="'+esc(r.pid)+'"><small>'+esc(title(r))+' · '+esc(cats[r.category][0])+'</small><b>'+esc(r.title)+'</b></button>').join('')+'</div>')
  for(const el of pop.querySelectorAll('[data-id56]'))el.onclick=()=>{pop.close();pick(idx.get(el.dataset.id56),true)}
 }
 function districts(subset=null){
  const places=state&2&&groups?groups:[],rs=state&1?records:[]
  const clues=state&2&&groups?window.Clues57?.current?.():null
  const rows=clues?.rows||[],totals=new Map()
  for(const r of rows)totals.set(r[3],(totals.get(r[3])||0)+1)
  const hits=clues?rows.filter(r=>Local54.hasClue57(clues.byID.get(r[0]))).length:0
  const areas=(subset||Object.keys(base.zones)).sort((a,b)=>a.localeCompare(b,'zh-HK'))
  const entries=areas.map(n=>({n,rs:rs.filter(r=>r.districts.includes(n)),gs:places.filter(g=>g.district===n)}))
  panel(subset?'選擇行政區':'未來規劃 · 十八區','<div id="areas56"><b>全港　'+[state&1?rs.length+' 筆項目紀錄':'',state&2&&groups?(clues?rows.length:count(places))+' 宗申請':''].filter(Boolean).join('　')+'</b>'+
   (clues?'<button type="button" class="primary" id="allClues57">搜尋全港申請　›</button>'+
    '<small>'+hits+' 宗有地名、屋苑、地段或門牌線索。'+(totals.has('待核實')?totals.get('待核實')+' 宗分區待核，只列於全港。':'')+'線索只供查找，不計入附近項目或距離。</small>'+
    (clues.partial?'<small class="age5">部分索引未能載入，仍可查覽已收錄的申請。</small>':''):'')+
   '<p>按區名放大地圖，按數字看清單。跨區項目可在多區出現，全港按編號去重。</p>'+
   (state&2&&!groups?'<button id="retry56">'+(failed?'地名未能載入，按此重試':'正在核對地名…')+'</button>':'')+
   entries.map(({n,rs,gs},i)=>{
    const total=clues?(totals.get(n)||0):count(gs)
    return '<div><button data-zone56="'+i+'">'+esc(n)+' ›</button>'+
     (state&1?'<button data-project56="'+i+'" aria-label="'+esc(n)+'項目 '+rs.length+' 筆" '+(!rs.length?'disabled':'')+'>'+rs.length+' 筆</button>':'')+
     (state&2?'<button data-names56="'+i+'" aria-label="'+esc(n)+'申請 '+total+' 宗" '+(!total?'disabled':'')+'>'+(groups?total+' 宗':'…')+'</button>':'')+'</div>'
   }).join('')+
   '<p>本站只收錄已審議紀錄，部分季度待核。<a href="https://www.tpb.gov.hk/tc/plan_application/application_comment.html" target="_blank" rel="noopener">城規會公布的申請 ↗</a></p></div>')
  const host=$('areas56')
  host.onclick=e=>{
   const d=e.target.dataset
   if(d.zone56!==undefined){
    const n=areas[d.zone56];pop.close();closeD();hide();clearArea()
    map.fitBounds(L.geoJSON(base.zones[n]).getBounds(),{padding:[22,102],animate:false});render()
   }
   if(d.project56!==undefined)list(entries[d.project56].rs,areas[d.project56]+' · 項目')
   if(e.target.id==='allClues57')Local54.explore57()
   if(d.names56!==undefined){
    if(clues)Local54.explore57(areas[d.names56])
    else Local54.open56(entries[d.names56].gs)
   }
  }
  if($('retry56')){
   $('retry56').onclick=()=>{failed=false;districts(subset);schedule()}
   if(!failed)ready().then(()=>{if(pop.open&&host.isConnected)districts(subset)}).catch(()=>{if(pop.open&&host.isConnected)districts(subset)})
  }
 }
 function ready(){
  if(groups)return Promise.resolve(groups)
  if(!task){
   failed=false
   task=PlanEntry.go('index56').then(a=>{groups=a;return a}).catch(e=>{failed=true;task=null;throw e})
  }
  return task
 }
 function mount(){
  if($('future56'))return
  $('deck0').querySelector('.modes5').insertAdjacentHTML('afterend',
   '<section id="future56"><button type="button" role="switch" id="toggle56" aria-checked="false"><b>未來規劃</b><span>項目及地名</span><i aria-hidden="true"></i></button>'+
   '<div id="options56" hidden><div><button type="button" id="positions56" role="checkbox">項目位置</button><button type="button" id="names56" role="checkbox">地名相關申請</button></div>'+
   '<small>虛線地名及屋苑只供查找，地盤待核。地段和門牌見十八區清單。這個圖層不套用發展篩選。</small>'+
   '<div><button type="button" id="mix56" role="checkbox">疊加其他發展</button><button type="button" id="browse56">十八區清單 ›</button></div>'+
   '</div></section>')
  $('toggle56').onclick=()=>set(state?0:3)
  for(const [n,bit]of [['positions56',1],['names56',2],['mix56',4]])$(n).onclick=()=>set(state^bit)
  $('browse56').onclick=()=>districts()
  sync()
 }
 function sync(){
  if(!$('future56'))return
  $('toggle56').setAttribute('aria-checked',!!state)
  $('toggle56').querySelector('span').textContent=state?'已開啟':'項目及地名'
  $('options56').hidden=!state
  for(const [n,bit]of [['positions56',1],['names56',2],['mix56',4]])$(n).setAttribute('aria-checked',!!(state&bit))
  $('switch54').hidden=!!state
  $('deck0').classList.toggle('solo56',!!state&&!(state&4))
 }
 const dock=document.createElement('div')
 dock.id='bar56';dock.hidden=true
 dock.innerHTML='<div id="row56"><button id="areasBtn56" type="button" aria-label="未來規劃十八區清單">未來規劃 ›</button><button id="viewProjects56" type="button"></button><button id="viewNames56" type="button"></button><button id="close56" type="button" aria-label="關閉未來規劃">×</button></div><div id="quick56" hidden></div>'
 document.querySelector('main').append(dock)
 $('close56').onclick=()=>set(0)
 $('areasBtn56').onclick=()=>districts()
 $('viewProjects56').onclick=()=>list(visible,'畫面內項目')
 $('viewNames56').onclick=()=>{if(failed){failed=false;schedule()}else if(labels.length)Local54.open56(labels)}
 function quick(){
  const host=$('quick56')
  host.replaceChildren();host.hidden=true
  if(!labels.length||map.getZoom()<13)return []
  const centre=map.getCenter()
  // A broad place or estate is a lookup label, never a 1 km suggestion.
  const evidence=window.Clues57?.current?.()?.byID
  const local=labels.filter(g=>!g.kind||g.kind==='name').map(g=>({g,d:centre.distanceTo([g.lat,g.lng])})).filter(v=>v.d<=1000).sort((a,b)=>a.d-b.d)
   .map(({g})=>evidence?{...g,rows:g.rows.filter(r=>evidence.get(r[0])?.kind==='name')}:g)
  const picks=Local54.suggestions(local).filter(e=>e.use).slice(0,3)
  for(const {name,use,n} of picks){
   const b=document.createElement('button')
   b.type='button';b.dataset.quick56=use
   b.textContent=name+' · '+use+' '+n
   b.title='地名相關申請 · 地盤位置待核'
   b.onclick=()=>Local54.open56([local.find(g=>g.name===name)],use)
   host.appendChild(b)
  }
  host.hidden=!picks.length
  return picks.map(e=>e.name)
 }
 function bar(){
  dock.hidden=!state
  if(!labels.length)$('quick56').hidden=true
  const a=$('viewProjects56'),b=$('viewNames56')
  a.hidden=!(state&1);b.hidden=!(state&2)
  a.disabled=!visible.length
  a.textContent='項目 '+visible.length
  b.disabled=!failed&&!labels.length
  b.textContent=failed?'重試地名':!groups?'讀取地名…':'地名 '+labels.length
  a.title='畫面內項目，按編號去重';b.title='畫面內的地名線索，非地盤位置'
 }
 function set(value,refresh=true){
  const next=(value&3)?(value&7):0
  if(!next&&!state)return
  state=next;revision++;cancelAnimationFrame(frame);layer.clearLayers();visible=[];labels=[]
  window.Near54?.schedule(0)
  if(next&2)failed=false
  sync();bar()
  if(refresh){closeD();render();window.Deck?.sync()}
  schedule()
 }
 function mix(){if(state&&!(state&4))set(state|4,false)}
 const size=(s,n)=>Math.min(133,n+Array.from(s).length*14)
 // Cluster in screen pixels. Keep every member in the lists, including
 // different applications at one name and multi-point projects.
 function cluster(items,dx,dy){
  const out=[]
  for(const item of items){
   const p=map.latLngToContainerPoint(item.ll)
   let c=out.find(b=>Math.abs(p.x-b.p.x)<dx&&Math.abs(p.y-b.p.y)<dy)
   if(!c){c={ll:item.ll,p,items:[]};out.push(c)}
   c.items.push(item)
  }
  return out
 }
 function icon(ll,cls,html,aria,w,h,open,dx=0,dy=0){
  const m=L.marker(ll,{title:aria,alt:aria,zIndexOffset:cls==='name56'?1100:900,
   icon:L.divIcon({className:'marker56 '+cls,html,iconSize:[w,h],iconAnchor:[w/2-dx,h/2-dy]})})
  m.on('click',open).addTo(layer)
  m.getElement().setAttribute('aria-label',aria)
 }
 function draw(){
  if(!state)return
  const bounds=map.getBounds(),zoom=map.getZoom(),sz=map.getSize()
  const pts=state&1?points.filter(p=>bounds.contains(p.ll)):[]
  const routes=state&1?paths.filter(p=>p.route.getBounds().intersects(bounds)&&intersects(bounds,p.parts)):[]
  visible=[...new Set([...pts,...routes].map(p=>p.r))]
  labels=state&2&&groups?groups.filter(g=>bounds.contains([g.lat,g.lng])):[]
  layer.clearLayers();bar()
  const priority=quick(),taken=[]
  for(const el of [dock,$('areaSearch'),$('mapHint'),$('findAtlas'),$('mobile')]){
   if(!el?.offsetHeight)continue
   const r=el.getBoundingClientRect(),b=map.getContainer().getBoundingClientRect()
   taken.push([r.left+r.width/2-b.left,r.top+r.height/2-b.top,r.width,r.height])
  }
  if(anchor){const p=map.latLngToContainerPoint([anchor[1],anchor[2]]);taken.push([p.x,p.y-16,136,56])}
  const fits=(x,y,w,h)=>x>w/2&&x<sz.x-w/2&&y>h/2&&y<sz.y-h/2&&!taken.some(([a,b,c,d])=>Math.abs(a-x)<(c+w)/2+3&&Math.abs(b-y)<(d+h)/2+3)
  if(zoom<12.5){
   // A zoom target is a district overview, never a site or an application pin.
   if(!centres.size)for(const n of Object.keys(base.zones))centres.set(n,L.geoJSON(base.zones[n]).getBounds().getCenter())
   const units=Object.keys(base.zones).map(n=>{
    const gs=labels.filter(g=>g.district===n),rs=visible.filter(r=>r.districts.length===1&&r.districts[0]===n||bounds.contains(centres.get(n))&&r.districts.includes(n))
    const center=centres.get(n)
    const pt=pts.find(p=>p.r.districts.includes(n))
    const ll=bounds.contains(center)?center:gs.length?L.latLng(gs[0].lat,gs[0].lng):pt?.ll||center
    return {ll,n,rs,gs}
   }).filter(d=>(d.rs.length||d.gs.length)&&bounds.contains(d.ll))
   for(const c of cluster(units,86,45)){
    const name=c.items.length===1?c.items[0].n:c.items.length+' 區'
    icon(c.ll,'area56',esc(name)+' ›',name+' · 放大查看',78,38,()=>{
     if(c.items.length>1)districts(c.items.map(i=>i.n))
     else map.setView(c.ll,13,{animate:false})
    })
   }
   return
  }
  for(const p of routes)p.route.addTo(layer)
  for(const c of cluster(pts,zoom>=17?42:47,zoom>=17?42:47)){
   const rs=[...new Set(c.items.map(v=>v.r))]
   const n=rs.length,aria=n>1?n+' 筆項目紀錄':rs[0].title
   taken.push([c.p.x,c.p.y,36,36])
   icon(c.ll,'project56',n>1?String(n):'<span aria-hidden="true"></span>',aria,38,38,()=>n>1?list(rs,'相鄰項目'):pick(rs[0],false))
  }
  const names=labels.map(g=>({ll:L.latLng(g.lat,g.lng),g})).sort((a,b)=>b.g.rows.length-a.g.rows.length)
  const rank=g=>priority.includes(g.name)?priority.indexOf(g.name):-1
  names.sort((a,b)=>(rank(b.g)>=0)-(rank(a.g)>=0)||rank(a.g)-rank(b.g))
  for(const c of cluster(names,zoom>=16?86:106,zoom>=16?41:48)){
   const gs=c.items.map(t=>t.g),name=gs.length===1?gs[0].name:gs[0].name+' 等'+gs.length+'處'
   const w=size(name,27),h=34
   const offset=[[0,0],[0,-40],[0,40],[-48,0],[48,0],[-48,-40],[48,40]].find(([x,y])=>fits(c.p.x+x,c.p.y+y,w,h))
   if(!offset)continue
   const [dx,dy]=offset;taken.push([c.p.x+dx,c.p.y+dy,w,h])
   icon(c.ll,'name56','<span>'+esc(name)+'</span>',name+' · 地名相關申請，地盤待核',w,h,()=>Local54.open56(gs),dx,dy)
  }
 }
 function schedule(){
  const n=++revision
  cancelAnimationFrame(frame)
  if(!state)return
  frame=requestAnimationFrame(()=>{
   if(n!==revision)return
   draw()
   if(state&2&&!groups&&!failed)ready().then(()=>{if(n===revision)draw()}).catch(()=>{if(n===revision)bar()})
  })
 }
 map.on('movestart',()=>{revision++;cancelAnimationFrame(frame)})
 map.on('moveend resize',schedule)
 return {mask:status,ready,other,set,sync,mount,mix,districts}
})()
