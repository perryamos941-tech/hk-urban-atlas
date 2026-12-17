window.Works=(()=>{
 const colors={surface:'#b34d04',water:'#0062c2',cable:'#7333bc',drain:'#007661',light:'#996400',walk:'#816324',road:'#ad4233',cover:'#805237',lift:'#12627a',trial:'#485569',utility:'#695947',gas:'#b35415',power:'#6841a3',pipe:'#315e81',restore:'#98603c',slope:'#67722c',survey:'#347b6b',other:'#586573'}
 const xp=$('xpOn'),td=$('tdOn'),time=$('xpTime'),group=L.layerGroup().addTo(map)
 const enabled=()=>xp.checked||td.checked,parts=new Map(),renderer=L.canvas({padding:.18,tolerance:5})
 const url='https://resource.data.one.gov.hk/td/roadworks-location/get_all_the_roadworks.geojson'
 const backup='https://portal.csdi.gov.hk/server/rest/services/common/td_rcd_1760062790897_57588/MapServer/0/query?where=1%3D1&outFields=*&outSR=4326&f=geojson'
 let index,loading,live=[],seenAt=0,source='',seq=0,task,loadError='',tdError='',visible=[],session,day=currentHK()
 function clock(t){return new Date(t+28800000).toISOString().slice(0,16).replace('T',' ')}
 // Use Hong Kong calendar dates. Friday itself remains available for retries.
 function permitStatus(checked,today=currentHK()){
  const day=Date.parse(today),date=Date.parse(checked)
  if(!Number.isFinite(date)||new Date(date).toISOString().slice(0,10)!==checked||date>day)return '路政署 · 准許證快照日期待核'
  const lastFriday=day-((new Date(day).getUTCDay()+1)%7+1)*86400000
  return '路政署 '+checked+' 快照'+(date<lastFriday?'（更新逾期，請查閱官方資料）':'（逢星期五更新）')
 }
 function noticeStatus(checked,now=Date.now()){
  const stamp=Date.parse(checked)
  if(!/(Z|[+-]\d\d:\d\d)$/.test(checked)||!Number.isFinite(stamp)||stamp>now)return '運輸署 · 通告核對時間待核，請查閱官方資料。'
  const hours=(now-stamp)/3600000
  const warning=hours>=24?'已達 24 小時未更新，請查閱運輸署最新通告。':hours>=12?'已達 12 小時未更新，可能有新通告。':''
  return '運輸署 · '+clock(stamp)+'（香港時間）取得。'+warning
 }
 function refreshNotice(){
  const el=$('noticeStatus52')
  if(el)el.textContent=noticeStatus(el.dataset.checked)
 }
 function instant(s){
  if(typeof s==='number')return s
  return Date.parse(String(s).trim().replace(' ','T')+'+08:00')
 }
 function parse(d){
  if(d.type!=='FeatureCollection'||!Array.isArray(d.features)||d.exceededTransferLimit)throw Error()
  const seen=new Map()
  for(const f of d.features){
   const a=f.properties,[x,y]=f.geometry.coordinates,start=instant(a.starttime),end=instant(a.endtime)
   if(!a.roadworks_id||f.geometry.type!=='Point'||!Number.isFinite(start+end)||start>end||!(x>113.7&&x<114.6&&y>22.1&&y<22.62))throw Error()
   const id=String(a.roadworks_id)
   if(end<Date.now()||start>Date.now()+12*3600000)continue
   const state=start>Date.now()?'預備中':'已到預定時段'
   seen.set(id,{live:true,id,stamp:start,until:end,start:clock(start),end:clock(end),bounds:[x,y,x,y],title:[a.roadname_tc,a.locdesc_tc,a.bound_tc,a.lane_tc,a.workstype_tc,a.remark_tc].filter(Boolean).join(' · '),status:state,geo:[f.geometry],zones:[a.district_tc]})
  }
  return [...seen.values()]
 }
 async function traffic(){
  if(!td.checked||document.hidden)return
  session?.abort()
  const controller=session=new AbortController()
  for(const [i,endpoint] of [url,backup].entries()){
   try{
    const r=await fetch(endpoint,{signal:AbortSignal.any?AbortSignal.any([controller.signal,AbortSignal.timeout(8500)]):AbortSignal.timeout(8500),cache:'no-store',referrerPolicy:'no-referrer'})
    if(!r.ok)throw Error()
    const a=parse(await r.json())
    if(controller.signal.aborted)return
    live=a;source=i?'CSDI 備援':'運輸署';seenAt=Date.now();tdError='';update();return
   }catch{if(controller.signal.aborted)return}
  }
  live=[];tdError='封線資料暫時無法取得';update()
 }
 async function permits(){
  if(!loading)loading=asset('permits').then(v=>index=v).catch(e=>{loading=null;throw e})
  return loading
 }
 async function part(k){
  if(!parts.has(k)){
   if(parts.size>=24)parts.delete(parts.keys().next().value)
   parts.set(k,asset(k).then(v=>new Map(creditedItems(v))).catch(e=>{parts.delete(k);throw e}))
  }
  return parts.get(k)
 }
 const labels=document.createElement('div'),sheet=document.createElement('article')
 labels.id='workNames';sheet.id='workSheet';sheet.hidden=true;sheet.setAttribute('aria-label','道路工程詳情')
 $('map').after(labels,sheet)
 const highlight=L.layerGroup().addTo(map),bins=new Map()
 let selected=null,pins=[],moving=false
 const starKey='atlas.road.saved'
 let fav={}
 try{fav=JSON.parse(localStorage.getItem(starKey))||{}}catch{}
 const dictionary=[
  [/COLD MILL.*RESURF/i,'路面刨鋪及重鋪','刨去舊路面面層，再鋪上新面層。'],
  [/RESURF/i,'路面重鋪','重新鋪設路面。'],
  [/LAY (CABLE )?DUCT/i,'敷設管道','鋪設供線纜等使用的管道。'],
  [/LAY FW (MAIN|PIPE)/i,'敷設食水管','鋪設食水管道。'],
  [/LAY SW (MAIN|PIPE)/i,'敷設海水管','鋪設海水管道。'],
  [/LAY SWD/i,'敷設雨水渠','鋪設收集及排放雨水的管道。'],
  [/REPLACE SEWER/i,'更換污水渠','更換現有污水管道。'],
  [/TRIAL (HOLE|PIT)/i,'試掘工程','局部開挖以查明地底情況。'],
  [/GROUND INVESTIGATION/i,'土地勘查','勘查地下土層及地質狀況。'],
  [/SLOPE UPGRADING/i,'斜坡改善','改善現有斜坡。'],
  [/LAY CABLE/i,'敷設電纜','鋪設電纜。']
 ]
 const explain=r=>dictionary.find(([re])=>re.test(r.title))
 const short=r=>r.live?'主要道路封線':Work59.tags(r).length>1?Work59.label(r):explain(r)?.[1]||Work59.label(r)
 const period=r=>r.live?r.stamp>Date.now()?'預定封線':'已到預定時段':r.start>currentHK()?'未到准許期':r.end<currentHK()?'已過准許期':'准許期內'
 const keyAt=(x,y)=>Math.floor(x/64)+':'+Math.floor(y/64)
 function candidates(ll){
  const p=map.latLngToContainerPoint(ll),meters=ll.distanceTo(map.containerPointToLatLng(p.add([22,0])))
  const rows=bins.get(keyAt(p.x,p.y))||[]
  const exact=rows.filter(r=>near(r,ll,.4))
  return exact.concat(rows.filter(r=>!exact.includes(r)&&near(r,ll,meters)))
 }
 function selectAt(ll,r){
  const hits=candidates(ll)
  if(r&&!hits.includes(r))hits.unshift(r)
  if(hits.length>1)list(hits)
  else if(hits.length)open(hits[0])
 }
 map.on('click',e=>{if(enabled()&&!moving)selectAt(e.latlng)})
 map.on('movestart',()=>{moving=true;bins.clear();labels.replaceChildren()})
 map.on('moveend',()=>{moving=false})
 const listen=new MutationObserver(()=>{if(enabled()&&!moving)placeNames()})
 for(const k of ['side','detail','group','chips30'])listen.observe($(k),{attributes:true,attributeFilter:['class','hidden'],childList:true})
 function markers(rows){
  bins.clear();pins=[]
  const size=map.getSize(),z=map.getZoom()
  for(const r of rows){
   const box=bbox(r),lo=map.latLngToContainerPoint(box.getNorthWest()),hi=map.latLngToContainerPoint(box.getSouthEast())
   for(let x=Math.max(0,Math.floor((lo.x-22)/64));x<=Math.floor(Math.min(size.x,hi.x+22)/64);x++)
    for(let y=Math.max(0,Math.floor((lo.y-22)/64));y<=Math.floor(Math.min(size.y,hi.y+22)/64);y++){
     const k=x+':'+y
     if(!bins.has(k))bins.set(k,[])
     bins.get(k).push(r)
    }
   const p=map.latLngToContainerPoint(box.getCenter())
   p.x=Math.max(3,Math.min(size.x-3,p.x));p.y=Math.max(110,Math.min(size.y-124,p.y))
   if(!near(r,map.containerPointToLatLng(p),map.containerPointToLatLng(p).distanceTo(map.containerPointToLatLng(p.add([35,0])))))continue
   const priority=(r===selected?1e6:fav[r.id]?1e5:r.live?20000:r.start>currentHK()?10000:0)-p.distanceTo(size.divideBy(2))
   pins.push({p,r,priority})
  }
  placeNames()
 }
 function placeNames(){
  labels.replaceChildren()
  if(moving||!enabled())return
  const size=map.getSize(),z=map.getZoom(),level=$('label30').value
  const compact=level==='simple'||z<16,dates=!compact&&(level==='full'||z>=18)
  const obstacles=['findAtlas','tools','chips30','areaSearch','mobile','side','workSheet','detail','group','mapHint','key']
  const root=labels.getBoundingClientRect()
  const rects=obstacles.map(k=>$(k).getBoundingClientRect()).filter(b=>b.width&&b.height).map(b=>[b.left-root.left,b.top-root.top,b.right-root.left,b.bottom-root.top])
  let left=size.x<600?8:size.x<1024?16:30
  const fragment=document.createDocumentFragment()
  for(const {p,r} of pins.sort((a,b)=>b.priority-a.priority)){
   if(!left)break
   const name=short(r),w=compact?30:Math.max(110,name.length*14+26),h=compact?30:dates?48:31
   const x=p.x,y=p.y
   if(x<0||x>size.x||y<0||y>size.y)continue
   const pos=[[x+8,y-h/2],[x-w-8,y-h/2],[x-w/2,y-h-9],[x-w/2,y+9]].find(([a,b])=>a>5&&b>6&&a+w<size.x-5&&b+h<size.y-42&&!rects.some(([l,t,u,v])=>a<u+5&&a+w>l-5&&b<v+5&&b+h>t-5))
   if(!pos)continue
   const [a,b]=pos,el=document.createElement('button')
   rects.push([a,b,a+w,b+h]);left--
   el.dataset.permit=r.id;el.setAttribute('aria-label',name+' '+period(r)+' '+r.id)
   el.style.cssText='left:'+a+'px;top:'+b+'px;--tone:'+(r.live?'#bf2032':r.end<currentHK()?'#68757b':(colors[r.cat]||colors.other))
   if(compact){el.className='pin30';el.textContent=name[0]}
   else{
    el.textContent=name
    if(dates){const s=document.createElement('small');s.textContent=r.live?Number(r.start.slice(5,7))+' 月 '+Number(r.start.slice(8))+' 日起':r.start>currentHK()?Number(r.start.slice(5,7))+' 月 '+Number(r.start.slice(8))+' 日起':r.end<currentHK()?'已過期':'至 '+r.end.slice(5);el.append(s)}
   }
   el.onclick=()=>open(r);fragment.append(el)
  }
  labels.append(fragment)
 }
 function dismiss(){
  if(!selected)return
  selected=null;sheet.hidden=true;highlight.clearLayers();placeNames()
 }
 function step(n){sheet.dataset.step=Math.max(0,Math.min(2,n));sheet.scrollTop=0;placeNames()}
 async function present(r,content){
  pop.close();hide();closeD();selected=r;sheet.hidden=false
  const note=explain(r)
  if(mob()&&!history.state?.atlasLayer)history.pushState({atlasLayer:1},'',location.href)
  sheet.innerHTML='<header><button aria-label="關閉工程" id="close30">×</button><button aria-label="切換高度" id="size30">↕</button><strong>'+esc(short(r))+'</strong><small>'+esc(period(r)+' · '+relation(r))+'</small></header>'+
   '<p><b>'+esc(r.start+' 至 '+r.end)+'</b></p>'+
   (r.live?'<p>'+esc(r.title)+'</p>':'<p>'+esc(note?.[2]||(!r.title?'官方未提供工程用途。':'工程分類按原文推算，詳見下方原文。'))+'</p>')+
   '<div id="actions30"><button id="workZoom">查看位置</button>'+(r.live?'':'<button id="fav30">'+(fav[r.id]?'★ 已關注':'☆ 關注')+'</button><button id="share30">分享</button>')+'</div>'+
   (!r.live?'<small>准許期不代表每日施工。'+(r.cat==='other'?'':'可能影響包括施工噪音或通行受阻，未確認實際安排。')+'</small><p><button id="lanes30">附近封線</button><button id="workCnp">附近噪音許可證</button></p><div id="lanesList"></div>':'<button id="workCnp">附近噪音許可證</button>')+
   '<div id="workCnpList"></div>'+content
  $('close30').onclick=dismiss;$('size30').onclick=()=>step((Number(sheet.dataset.step)+1)%3)
  const grip=sheet.querySelector('header')
  grip.onpointerdown=e=>{if(e.target.closest('button'))return
   const y=e.clientY;grip.setPointerCapture(e.pointerId)
   grip.onpointerup=a=>{const d=a.clientY-y,n=+sheet.dataset.step;if(d>60&&!n)dismiss();else if(Math.abs(d)>24)step(n+(d<0?1:-1))}
  }
  step(1)
  if(!r.live){
   $('fav30').onclick=()=>{
    if(fav[r.id])delete fav[r.id];else fav[r.id]=short(r)
    try{localStorage.setItem(starKey,JSON.stringify(fav));$('fav30').textContent=fav[r.id]?'★ 已關注':'☆ 關注'}catch{alertText('無法儲存關注')}
   }
   $('share30').onclick=()=>{
    const link=location.href.split('#')[0]+'#work='+r.id
    panel('分享道路工程','<p>只分享准許證編號，開啟時顯示最新可用分段。</p><input id="roadURL" readonly aria-label="工程連結"><button id="roadCopy">複製連結</button>')
    $('roadURL').value=link;$('roadCopy').onclick=async()=>{try{await navigator.clipboard.writeText(link);$('roadCopy').textContent='已複製'}catch{$('roadURL').select()}}
   }
   $('lanes30').onclick=async()=>{
    const el=$('lanesList');el.textContent='正在查詢…';step(2)
    try{
     if(!td.checked){td.checked=true;$('worksOptions').hidden=false;window.Deck.sync()}
     await traffic()
     const geo=await geometry(r)
     const matches=live.filter(x=>x.start.slice(0,10)<=r.end&&x.end.slice(0,10)>=r.start&&near({...r,geo},bbox(x).getCenter(),100))
     el.textContent=tdError||'目前封線資料中，100 米內且日期重疊有 '+matches.length+' 項，未核實屬同一工程。'
     for(const x of matches){const btn=document.createElement('button');btn.textContent=x.title;btn.onclick=()=>open(x);el.append(btn)}
    }catch{el.textContent='暫未取得附近封線資料'}
   }
  }
  const p=map.latLngToContainerPoint(bbox(r).getCenter()),size=map.getSize()
  if(p.y>size.y*.46||p.y<90||p.x<20||p.x>size.x-(mob()?28:426))map.panBy(p.subtract([size.x*(mob()?.5:.31),size.y*.35]),{animate:false})
  try{
   const geo=await geometry(r)
   if(selected===r)L.geoJSON(geo,{interactive:false,style:{color:'#006659',weight:6,fillOpacity:.25},pointToLayer:(f,ll)=>L.circleMarker(ll,{interactive:false,radius:15,color:'#006659'})}).addTo(highlight)
  }catch{if(selected===r)alertText('未能取得工程範圍')}
 }
 async function locate(id){
  try{
   const rows=(await permits()).groups.filter(r=>r.id===id)
   if(!rows.length)return alertText('最新快照未見此准許證')
   xp.checked=true;time.value='all';Work59.clear();zone.value='';clearArea();render();sync()
   hide();pop.close();map.setView(bbox(rows[0]).getCenter(),18,{animate:false})
   if(rows.length>1)list(rows);else open(rows[0])
  }catch{alertText('暫時無法載入准許證')}
 }
 function saved(){
  panel('道路收藏',Object.entries(fav).map(([k,v])=>'<button class="epRow" data-saved="'+esc(k)+'">'+esc(v+' · '+k)+'</button>').join('')||'<p>點按道路工程，再選擇「關注」。</p>')
  pop.querySelectorAll('[data-saved]').forEach(el=>el.onclick=()=>locate(el.dataset.saved))
 }

 function match(r){
  const now=Date.now(),today=currentHK(),d=(Date.parse(r.start.slice(0,10))-Date.parse(today))/86400000
  const inPeriod=r.live?r.stamp<=now&&now<=r.until:r.start<=today&&today<=r.end
  if(zone.value&&!r.zones.includes(zone.value))return false
  switch(time.value){
   case 'now':return inPeriod
   case 'today':return d===0
   case 'night':{const t=instant(today+' 18:00');return r.live&&r.stamp<t+43200000&&r.until>=t}
   case 'custom':return (!$('xpFrom').value||r.end.slice(0,10)>=$('xpFrom').value)&&(!$('xpTo').value||r.start.slice(0,10)<=$('xpTo').value)
   case '7':case '90':case '30':return d>0&&d<=Number(time.value)
   case 'due':return inPeriod&&Date.parse(r.end.slice(0,10))-Date.parse(today)<=7*86400000
   case 'past':return !r.live&&r.end<today
   case 'all':return true
   default:return inPeriod||d>=0&&d<=30
  }
 }
 function bbox(r){const [w,s,e,n]=r.bounds;return L.latLngBounds([s,w],[n,e])}
 function geometry(r){return r.live?r.geo:part(r.part).then(a=>a.get(r.key))}
 function relation(r){return r.live?r.status+' · 封線 '+r.id:'挖掘證 · '+r.id+(r.section?' / '+r.section:'')}
 function title(r){return r.live?r.title:(r.kind==='Emergency'?'緊急 · ':'')+Work59.label(r)}
 function unique(rows){return [...new Set(rows.map(r=>(r.live?'td':'xp')+r.id))].length}
 function summary(rows){
  const xpN=unique(rows.filter(r=>!r.live)),tdN=unique(rows.filter(r=>r.live))
  return [xpN||xp.checked?(loadError&&!xpN?'准許證資料暫缺':'准許證 '+xpN+' 張'):'',
   tdN||td.checked?(tdError&&!tdN?'封線資料暫缺':!seenAt&&!tdN?'正在查詢封線':'封線 '+tdN+' 項'):''].filter(Boolean).join(' · ')
 }
 function status(){
  const items=[]
  if(xp.checked)items.push(loadError||(!index?'讀取准許證…':permitStatus(index.checked)))
  if(td.checked)items.push(tdError||(!seenAt?'取得封線資料…':source+' '+clock(seenAt).slice(11)+' 取得 · 限速 70 公里或以上涉及封線的路政署工程，預告最長 12 小時'))
  $('worksStatus').textContent=items.join(' ｜ ')
  $('worksRetry').hidden=!(tdError||loadError)
 }
 function update(){
  clearTimeout(task);seq++
  if(selected&&!(selected.live?td:xp).checked)dismiss()
  if(!enabled()){
   dismiss();markers([]);group.clearLayers()
   for(const r of visible)if(!r.live)delete r.geo
   visible=[]
   if(!Work59.visible())return
  }
  // Capture the actual generation. A stale request may not publish partial counts.
  const current=seq
  if(enabled()){
   $('worksList').dataset.permits=$('worksList').dataset.traffic='載入中'
   $('worksList').textContent='正在核對工程範圍…'
  }
  if(xp.checked||Work59.visible())Work59.progress()
  task=setTimeout(()=>refresh(current),70)
 }
 async function refresh(id){
  let rows=[],error=''
  const circle=radiusM&&anchor?anchor.slice():null,m=radiusM
  // Nearby uses the entire circle, even when a panel or zoom changes the screen.
  const bounds=circle?L.latLng(circle[1],circle[2]).toBounds(m*2.05):viewBox||map.getBounds()
  const mask=Work59.selected()
  const needIndex=xp.checked||Work59.visible()
  if(needIndex)try{
   const d=await permits()
   if(id!==seq)return
   rows=d.groups.filter(r=>match(r)&&bounds.intersects(bbox(r))&&(!(mask&(1<<18))||r.kind==='Emergency'))
  }catch{error='准許證暫時無法取得'}
  if(td.checked&&Date.now()-seenAt<=12*60000)rows.push(...live.filter(r=>r.until>=Date.now()&&match(r)&&bounds.contains(bbox(r).getCenter())))
  if(id!==seq)return
  for(const r of visible)if(!r.live)delete r.geo
  // Keep the entire pre-selection cohort so related types can overlap at the permit level.
  const exact=!!circle||rows.length<650&&(map.getZoom()>=15||!!viewBox)
  if(exact){
   const keys=[...new Set(rows.filter(r=>!r.live).map(r=>r.part))]
   const data=new Map()
   await Promise.all(Array.from({length:Math.min(4,keys.length)},async()=>{
    while(keys.length&&id===seq){
     const k=keys.pop()
     try{data.set(k,await part(k))}catch{error='部分工程範圍未能載入'}
    }
   }))
   if(id!==seq)return
   rows=rows.filter(r=>{
    r.geo=r.live?r.geo:data.get(r.part)?.get(r.key)
    if(!r.geo){error='部分工程範圍未能載入';return false}
    if(circle)return distance({g:r.geo},circle[1],circle[2])<=m
    return r.geo.some(g=>inArea(g)&&bounds.intersects(L.geoJSON(g).getBounds()))
   })
  }
  const candidates=rows.filter(r=>!r.live)
  rows=rows.filter(r=>r.live||xp.checked&&Work59.match(r,mask))
  const detailed=exact&&rows.length<650
  const where=circle?(privateView||circle[3]==='關注地區'?'所選位置':circle[0])+' '+fmt(m):viewBox?'指定畫面':'目前畫面'
  const scope=(zone.value?zone.value+' · ':'')+where+' · '+(time.value==='custom'?[$('xpFrom').value||'不限',$('xpTo').value||'不限'].join(' 至 '):time.selectedOptions[0].textContent)+(exact?'':' · 按外框概覽')
  if(needIndex)Work59.progress(error,scope,candidates,xp.checked?unique(rows.filter(r=>!r.live)):null)
  if(!enabled())return
  loadError=error;visible=rows;status()
  const starts=rows.filter(r=>r.start.slice(0,10)===currentHK())
  const text=where+(exact?'':'概覽')+' · '+summary(rows)+(starts.length?' · 今日開始 '+unique(starts):'')
  const stale=index&&/逾期|待核/.test(permitStatus(index.checked))
  $('worksList').dataset.permits=error?'資料暫缺':(exact?'':'約 ')+unique(rows.filter(r=>!r.live))+' 張'+(stale?' · 舊資料':'')
  $('worksList').dataset.traffic=tdError?'資料暫缺':!seenAt?'載入中':unique(rows.filter(r=>r.live))+' 項'
  $('worksList').textContent=text
  if($('localWorks'))$('localWorks').textContent=text
  draw(rows,detailed)
 }
 function draw(rows,detailed){
  group.clearLayers()
  markers(detailed?rows:[])
  const cells=new Map()
  for(const r of rows){
   if(!detailed){
    const p=map.project(bbox(r).getCenter()),k=Math.floor(p.x/55)+'/'+Math.floor(p.y/55)
    if(!cells.has(k))cells.set(k,[])
    cells.get(k).push(r);continue
   }
   const future=r.start.slice(0,10)>currentHK(),past=r.end.slice(0,10)<currentHK()
   const color=r.live?'#bf2032':past?'#6b7380':(colors[r.cat]||colors.other)
   const style={renderer,interactive:true,bubblingMouseEvents:false,color,weight:r.live?4:3,fillOpacity:+$('opacity30').value*(future?.005:.01),dashArray:future?'7 5':null}
   L.geoJSON(r.geo,{renderer,bubblingMouseEvents:false,style,pointToLayer:(f,ll)=>L.circleMarker(ll,{...style,radius:r.live?10:6,fillOpacity:.88})}).on('click',e=>selectAt(e.latlng,r)).addTo(group)
  }
  for(const a of cells.values()){
   const p=bbox(a[0]).getCenter()
   L.marker(p,{title:summary(a),icon:L.divIcon({className:'roadCount',iconSize:[34,34],html:String(unique(a))})}).on('click',()=>list(a)).addTo(group)
  }
 }
 function list(rows=visible){
  const today=currentHK(),up=n=>unique(rows.filter(r=>{const d=(Date.parse(r.start.slice(0,10))-Date.parse(today))/86400000;return d>0&&d<=n}))
  panel('道路及地下工程 · '+summary(rows),'<p>符合目前篩選 · 今日開始 '+unique(rows.filter(r=>r.start.slice(0,10)===today))+'　未來 7 日開始 '+up(7)+'　30 日開始 '+up(30)+'</p>'+'<input id="workFind" aria-label="搜尋工程" placeholder="准許證編號、工程用途或道路"><div id="workMatches"></div><button id="workMore">顯示更多</button>')
  let n=40
  function fill(){
   const term=norm($('workFind').value)
   const found=rows.filter(r=>!term||norm([r.id,r.section,title(r),short(r),r.title,...(r.live?[]:Work59.tags(r).map(k=>Work59.names[k]))].join(' ')).includes(term))
   const by=new Map()
   for(const r of found){const k=(r.live?'td':'xp')+r.id;if(!by.has(k))by.set(k,[]);by.get(k).push(r)}
   const groups=[...by.values()]
   $('workMatches').innerHTML=groups.slice(0,n).map(([r,...rest],i)=>'<button class="epRow" data-xp="'+i+'"><small>'+esc(relation(r))+'</small><b>'+esc([...new Set([r,...rest].map(title))].join('、'))+'</b><small>'+esc(r.start+' – '+r.end)+(rest.length?' · 另有 '+rest.length+' 段':'')+'</small></button>').join('')||'<p>這個範圍及時段沒有符合條件的紀錄。</p>'
   pop.querySelectorAll('[data-xp]').forEach(b=>b.onclick=()=>open(groups[b.dataset.xp][0]))
   $('workMore').hidden=n>=groups.length
  }
  $('workMore').onclick=()=>{n+=40;fill()};$('workFind').oninput=()=>{n=40;fill()};fill()
 }
 function near(r,p,limit){
  const b=bbox(r)
  if(p.toBounds(limit*2).intersects(b)===false)return false
  if(!r.geo)return false
  const metric=([x,y])=>L.point((x-p.lng)*111195*Math.cos(p.lat*Math.PI/180),(y-p.lat)*111195)
  const origin=L.point(0,0)
  function path(a,ring=false){
   let last=metric(a[0]),inside=false
   if(last.distanceTo(origin)<=limit)return true
   for(const v of a.slice(1)){
    const q=metric(v)
    if(L.LineUtil.pointToSegmentDistance(origin,last,q)<=limit)return true
    if((q.y>0)!==(last.y>0)&&q.x+(last.x-q.x)*q.y/(q.y-last.y)>0)inside=!inside
    last=q
   }
   return ring&&inside
  }
  function poly(a){return a.some(ring=>path(ring))||path(a[0],true)&&!a.slice(1).some(ring=>path(ring,true))}
  return r.geo.some(({type:t,coordinates:c})=>t==='Point'?metric(c).distanceTo(origin)<=limit:t==='LineString'?path(c):t==='MultiLineString'?c.some(a=>path(a)):t==='Polygon'?poly(c):c.some(poly))
 }
 function open(r){
  const others=r.live?[]:index.groups.filter(a=>a.id===r.id&&r.key!==a.key)
  const h=r.live?[]:index.history[r.id]||[]
  present(r,
   (r.live?'<p>'+esc(source+' · '+clock(seenAt)+' 取得')+'。代表點僅供參考，請以運輸署最新公布為準。</p>':
   '<p>'+esc(r.title||'未提供工程用途')+'</p><small>路政署准許證 · 第 '+esc(r.version)+' 版。用途由本站按原文整理。准許期不代表每日施工。</small>')+
   
   others.map((a,i)=>'<button data-section="'+i+'" class="epRow">'+esc((a.section||'同證分段')+' · '+title(a)+' · '+a.start+' 至 '+a.end)+'</button>').join('')+
   (h.length?'<details><summary>工期紀錄 · '+h.length+' 次觀察</summary>'+h.map(([d,parts])=>'<p>'+esc(d)+'</p>'+parts.map(([sec,start,end])=>'<small>'+esc(sec+' '+start+' 至 '+end)+'</small><br>').join('')).join('')+'</details>':'')+
   '<p><a target="_blank" rel="noopener" href="https://data.gov.hk/tc-data/dataset/'+(r.live?'hk-td-tis_18-roadworks-location':'hk-hyd-xpmsteam-xpms-data')+'">官方資料來源 ↗</a></p>')
  sheet.querySelectorAll('[data-section]').forEach(b=>b.onclick=()=>open(others[b.dataset.section]))
  $('workZoom').onclick=()=>{
   pop.close();hide();closeD()
   if(r.live)td.checked=true
   else{xp.checked=true;Work59.clear()}
   time.value='all';clearArea();zone.value='';render();sync()
   map.fitBounds(bbox(r),{padding:[42,110],maxZoom:18,animate:false})
  }
  $('workCnp').onclick=async()=>{
   step(2);const el=$('workCnpList');el.textContent='正在核對工期及位置…'
   try{
    const [g,d]=await Promise.all([geometry(r),asset('cnp')])
    const rows=d.rows.filter(q=>!q.wide&&!q.missing&&q.start<=r.end.slice(0,10)&&q.end>=r.start.slice(0,10)&&near({...r,geo:g},L.latLng(q.y,q.x),100))
    el.innerHTML='工期重疊且代表點在 100 米內 · '+rows.length+' 張。未確認屬同一工程。'+rows.map((a,i)=>'<button class="epRow" data-noise="'+i+'">'+esc(a.id+' · '+a.title)+'</button>').join('')
    el.querySelectorAll('[data-noise]').forEach(b=>b.onclick=()=>Env.open(rows[b.dataset.noise].id))
   }catch{el.textContent='暫時未能核對。'}
  }
 }
 async function watch(){
  if(!model.areas.length)return alertText('先儲存關注範圍，再查看新證')
  try{
   const d=await permits()
   const areas=model.areas.map(a=>[L.latLng(a.y,a.x),a.r])
   const found=[]
   for(const r of d.groups){
    if(d.history[r.id][0][0]===d.baseline||Date.parse(currentHK())-Date.parse(d.history[r.id][0][0])>=604800000||r.end<currentHK())continue
    if(!areas.some(([p,m])=>p.toBounds(m*2).intersects(bbox(r))))continue
    r.geo=await geometry(r)
    if(areas.some(([p,m])=>near(r,p,m)))found.push(r)
   }
   if(found.length)list(found)
   else panel('關注範圍新證','<p>最近 7 日未發現新准許證。首次匯入不計。追蹤自 '+esc(d.baseline)+' 起。</p>')
  }catch{alertText('暫時未能核對新證')}
 }
 async function notices(){
  try{
   const d=await asset('closures')
   panel('臨時封路通告','<small><strong id="noticeStatus52" role="status"></strong>日期為通告生效日，實施時段見內文。位置未核實，沒有推算封路範圍。</small><p><input id="noticeSearch" placeholder="搜尋地區、道路或通告編號" aria-label="搜尋交通通告"></p><div id="trafficNotices"></div><button id="moreNotices">顯示更多</button><p><a href="https://data.gov.hk/tc-data/dataset/hk-td-tis_22-traffic-notices" target="_blank" rel="noopener">運輸署交通通告 ↗</a></p>')
   $('noticeStatus52').dataset.checked=d.checked;refreshNotice()
   let count=30
   const fill=()=>{
    const term=$('noticeSearch').value.trim().toLowerCase()
    const a=d.rows.filter(r=>r.join(' ').toLowerCase().includes(term))
    $('trafficNotices').innerHTML=a.slice(0,count).map(([id,title,start,body])=>'<details class="worksText"><summary>'+esc(start+' · '+title)+'</summary><p>'+esc(id+' · '+body)+'</p></details>').join('')||'沒有相符通告'
    $('moreNotices').hidden=count>=a.length
   }
   $('noticeSearch').oninput=()=>{count=30;fill()};$('moreNotices').onclick=()=>{count+=30;fill()};fill()
  }catch{alertText('交通通告暫時未能載入')}
 }
 function sync(){
  window.Deck?.sync()
  $('xpOptions').hidden=!xp.checked;$('worksOptions').hidden=!enabled()
  if(!td.checked){session?.abort();live=[];seenAt=0;tdError=''}
  else if(!seenAt)traffic()
  if(!xp.checked)loadError=''
  status();update()
 }
 function reset(){Work59.clear();$('xpFrom').value=$('xpTo').value='';xp.checked=td.checked=false;time.selectedIndex=0;sync()}
 for(const el of [xp,td,time])el.onchange=sync
 $('worksRetry').onclick=()=>{if(td.checked)traffic();update()}
 map.on('moveend',update)
 function tick(){
  if(document.hidden)return
  refreshNotice()
  if(td.checked&&Date.now()-seenAt>=600000)traffic()
  if(td.checked||day!==currentHK()){day=currentHK();update()}
 }
 setInterval(tick,60000);document.addEventListener('visibilitychange',tick)
 sync()
 return {enabled,list,watch,notices,update,reset,saved,locate,dismiss,sync}
})()
