let batch32=location.hash.startsWith("#atlas=");
const [{records:data,meta},base,locs,estates]=atlasPayload;
const $=id=>document.getElementById(id),q=$('q'),detail=$('detail'),phase=$('phase'),info=$('info'),mob=()=>innerWidth<=760;
const cats={rd:['道路及橋隧','#dc6221'],ce:['土地發展及基建','#007e73'],ac:['公共建築及設施','#8c529f'],ho:['房委會房屋','#285ed1'],ha:['房協房屋','#be4072'],de:['長遠公營房屋用地','#a1750a'],mall:['發展中商場','#a04c0b'],bd:['新建樓宇 · 屋宇署','#156f94'],tp:['規劃申請 · 城規會','#754ab0'],walk:['行人設施','#00689b'],noise:['隔音屏障','#b15d34'],water:['水務基建','#227f93'],rail:['鐵路工程','#476075']},keys=Object.keys(cats).filter(k=>data.some(x=>x.category===k));
const stages={pending:'申請審議中',rezoning:'申請改劃',deferred:'延期審議',appeal:'覆核中',awaiting:'待核實決定',withdrawn:'已撤回',rejected:'已拒絕',revoked:'已撤銷',agreed:'同意改劃申請',granted:'規劃獲批',approved:'圖則獲批',consent:'獲准施工',started:'已申報動工',stale:'進度待核實',review:'狀態待核實',listed:'列於興建中商場名單',plan:'規劃／研究中',build:'建造中',forecast:'房屋建設預測',done:'已完成／已通車',unknown:'階段待核實'};
const zone=$('zone'),group=$('group'),pal={pending:'#7636ae',rezoning:'#715088',deferred:'#97612b',appeal:'#8c4877',awaiting:'#6f7174',withdrawn:'#6f7174',rejected:'#6f7174',revoked:'#6f7174',agreed:'#46777f',granted:'#6455ad',approved:'#8560b0',consent:'#aa6716',started:'#1273b8',stale:'#687381',listed:'#a04c0b',review:'#665f5a',plan:'#7551af',build:'#c34414',forecast:'#007f78',done:'#5f6b78',unknown:'#605129'};
let byStage=false,edge=false;
for(let n of Object.keys(base.zones).sort((a,b)=>a.localeCompare(b,'zh-HK')))zone.add(new Option(n,n));
function stageName(r){return !r.missing&&PlanEntry.months(r)>=24?stages[r.phase]+' · '+PlanEntry.label(r):r.missing?'來源缺項 · 待核實':r.application?.temp&&r.phase==='granted'?'臨時許可獲批':r.category==='bd'&&r.phase==='done'?'已獲佔用許可證':stages[r.phase]}
function tint(r){return byStage?pal[phaseKey(r)]:cats[r.category][1]}
function colour(b){byStage=b;$('kind').setAttribute('aria-pressed',!b);$('stage').setAttribute('aria-pressed',b);closeD();render()}
let enabled=new Set(keys),mode=0,rail=false,shown=[],matches=[],near=null,focusId=null;
const map=L.map('map',{zoomControl:false,zoomSnap:.25,zoomDelta:1,minZoom:8,maxZoom:20,attributionControl:false,maxBounds:[[21.89,113.43],[22.85,114.84]],preferCanvas:true});
function home(){if(privateView){clearArea();privateView=false;render()}closeD();map.fitBounds([[22.17,113.84],[22.56,114.405]],{paddingTopLeft:[12,58],paddingBottomRight:[12,mob()?92:32],animate:false})}
L.control.attribution({prefix:false}).addTo(map).addAttribution('香港特區政府 · DATA.GOV.HK · <a href="https://portal.csdi.gov.hk/csdi-webpage/doc/TNC" target="_blank" rel="noopener noreferrer">Common Spatial Data Infrastructure (CSDI) Portal</a> · <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>');
L.control.scale({imperial:false}).addTo(map);
const labels=L.layerGroup().addTo(map),markers=L.layerGroup().addTo(map),lines=L.layerGroup().addTo(map),hilite=L.layerGroup().addTo(map);
home();if(mob())map.setView([22.36,114.123],10.25,{animate:false});
// The public XYZ services are used only for the visible viewport.
const sketchPane=map.createPane('sketch'),detailPane=map.createPane('survey')
sketchPane.style.zIndex=250;detailPane.style.zIndex=300
for(const pane of [sketchPane,detailPane])pane.style.pointerEvents='none'
const sketchRenderer=L.canvas({pane:'sketch',padding:.2})
const provider='https://mapapi.hkmapservice.gov.hk/gs/api/v1.0.0/xyz/'
const sourceLogo=new Image(28,28)
sourceLogo.alt='地政總署';sourceLogo.referrerPolicy='no-referrer'
const badge=L.control({position:'bottomright'})
badge.onAdd=()=>{const a=L.DomUtil.create('a','surveyCredit');a.href='https://mapapiportal.hkmapservice.gov.hk/disclaimer';a.target='_blank';a.rel='noopener';a.append(sourceLogo,'© Map from Lands Department');return a}
let modeMap='auto',survey=null,visibleSurvey=false,requestTimer,statusFrame
const tileJobs=new Set(),pendingTiles=[]
let activeTiles=0,logoJob=null
const logoURL='https://api.hkmapservice.gov.hk/mapapi/landsdlogo.jpg'
const tileKey=({x,y,z})=>z+'/'+x+'/'+y
// Keep the local sketch under the transparent grid. Each cell owns its
// imagery and label requests; a missing label never invalidates terrain.
function scheduleStatus(){
 if(!statusFrame)statusFrame=requestAnimationFrame(()=>{statusFrame=0;syncCredit()})
}
function syncCredit(){
 const level=Math.round(map.getZoom()),covered=new Set()
 let drawn=0,loading=0,badBase=0,badLabel=0,canRetry=false
 for(const j of tileJobs){
  if(j.coords&&j.coords.z!==level)continue
  if(j.ready){
   if(j.kind==='base')drawn++
   if(j.kind==='label')covered.add(tileKey(j.coords))
  }else if(j.errors){
   if(j.kind==='label')badLabel++
   else badBase++
   if(!j.running&&!j.queued)canRetry=true
  }else loading++
 }
 if(logoJob&&!logoJob.ready){drawn=0;covered.clear()}
 visibleSurvey=drawn>0
 map.getContainer().classList.toggle('detailed',visibleSurvey)
 map.getContainer().classList.toggle('custom27',wantsVector(level))
 labels.eachLayer(marker=>{
  const el=marker.getElement()
  if(!el)return
  const pos=map.project(marker.getLatLng(),level).divideBy(256).floor()
  el.style.visibility=covered.has(level+'/'+pos.x+'/'+pos.y)?'hidden':''
 })
 let text='',hint=''
 if(modeMap==='simple'){
  text='簡化底圖'
  if(level>=14)hint='簡圖 · 切換詳細地圖'
 }else if(!survey)text='放大至街區會自動顯示詳細底圖'
 else if(badBase||badLabel){
  text=badBase?(drawn?'部分區域沿用簡圖':'詳細底圖暫未能載入'):'部分地名沿用本機資料'
  hint=(badBase?(drawn?'部分簡圖':'簡圖'):'地名未齊')+(canRetry?' · 重試':' · 載入中')
 }else if(loading){
  text=drawn?'正在補充地圖及地名':'正在載入詳細底圖'
  if(!drawn)hint='載入詳細底圖…'
 }else if(wantsVector(level)){
  text=modeMap==='hybrid'?'混合 · 政府向量及 OSM 街道':'政府向量 · 本機地名'
  if([...tileJobs].some(j=>j.backup))text+=' · 部分沿用地形圖'
 }else text=['vector','hybrid'].includes(modeMap)?'再放大至第 17 級即切換向量圖':'地政總署地形圖 · 繁體標籤'
 $('baseMode').value=modeMap
 $('baseToggle').setAttribute('aria-pressed',String(visibleSurvey))
 $('baseState').textContent=text
 $('mapHint').hidden=!hint
 $('mapHint').textContent=hint
 $('mapHint').disabled=!canRetry&&modeMap!=='simple'
 $('baseRetry').hidden=!canRetry
}
function queueTile(j){
 if(j.dead||j.queued||j.running||j.ready)return
 clearTimeout(j.retry)
 j.queued=true
 pendingTiles.push(j)
 queueMicrotask(pump)
}
function pump(){
 while(activeTiles<(economical?3:5)&&pendingTiles.length){
  const logo=pendingTiles.findIndex(j=>j.kind==='logo')
  if(logo<0&&logoJob?.errors&&!logoJob.ready)return
  let priority=logo
  if(logo<0){
   let best=Infinity
   for(let i=0;i<pendingTiles.length;i++){
    const j=pendingTiles[i],p=map.project(map.getCenter(),j.coords.z).divideBy(256)
    const d=Math.hypot(j.coords.x+.5-p.x,j.coords.y+.5-p.y)+(j.kind==='label'?100:0)
    if(d<best){best=d;priority=i}
   }
  }
  const [j]=pendingTiles.splice(priority<0?0:priority,1)
  j.queued=false
  if(j.dead)continue
  const img=j.img
  activeTiles++;j.running=true
  const finish=ok=>{
   if(!j.running)return
   clearTimeout(j.timeout)
   img.onload=img.onerror=null
   j.running=false;activeTiles--
   if(!ok)img.removeAttribute('src')
   if(!j.dead){
    if(ok){
     j.ready=true
     j.apply(img)
    }else{
     j.errors++
     // One initial attempt, then short, medium and long backoff.
     const delay=[1500,6000,24000][j.errors-1]
     if(delay&&navigator.onLine)j.retry=setTimeout(()=>queueTile(j),delay+Math.random()*500)
    }
    scheduleStatus()
   }
   queueMicrotask(pump)
  }
  j.cancel=()=>finish(false)
  img.onload=()=>finish(true)
  img.onerror=()=>finish(false)
  j.timeout=setTimeout(j.cancel,10000)
  img.src=j.url
 }
}
function requestImage(kind,coords,url,apply,img=new Image()){
 img.alt=kind==='logo'?'地政總署':''
 img.referrerPolicy='no-referrer'
 const j={kind,coords,url,img,apply,errors:0}
 tileJobs.add(j);queueTile(j)
 return j
}
function cancelImage(j){
 j.dead=true;clearTimeout(j.retry)
 if(j.parent){j.parent.refs--;queueMicrotask(trimVectors)}
 if(j.queued){const n=pendingTiles.indexOf(j);if(n>=0)pendingTiles.splice(n,1)}
 if(j.running)j.cancel()
 tileJobs.delete(j)
}
function retryMissing(){
 for(const j of tileJobs)if(j.errors&&!j.ready&&!j.running&&!j.queued){
  j.errors=0;queueTile(j)
 }
 scheduleStatus()
}
window.addEventListener('online',retryMissing)
// B/C use the documented WGS84 z15 parent at street scale. Decode once,
// draw only features intersecting the visible 256 px child cells.
const vectorParents=new Map()
const vectorStyles=[
 ['43_HydrographyPoly_5K','water'],['2_HydroPolyMask','water'],
 ['37_HydroPolygon_1K','water'],['41_RoadPoly(US)_5K','path'],
 ['34_PedNBikePoly_5K','path'],['27_Building(POD)_1K','podium'],
 ['31_RoadPoly(OG)_5K','road'],['30_RoadPoly_5K','road'],
 ['26_Building_1K','building'],['33_Building(OS,TS)_1K','podium'],
 ['22_BuiltStructurePolygon_1K','podium'],['19_RoadPoly(FLY)_5K','flyover']
]
const inks={
 light:{land:'#eef0eb',water:'#acdced',podium:'#e4e7ed',building:'#d9dfe8',edge:'#b8c2d0',road:'#ffffff',path:'#e3dfd6',major:'#b3cbe4',flyover:'#95b5d8',rim:'#aab9c8'},
 dark:{land:'#1b2834',water:'#113d51',podium:'#334252',building:'#415468',edge:'#54697e',road:'#536576',path:'#5e615d',major:'#6383a5',flyover:'#7397be',rim:'#75889b'}
}
function unpackVector(tile){
 const items=[]
 for(const [key,kind] of vectorStyles){
  const layer=tile.layers[key]
  if(!layer)continue
  for(let i=0;i<layer.length;i++){
   const f=layer.feature(i)
   if(f.type!==3)continue
   // LAF is land. BRE and DAM are solid structures, not water.
   if(key==='43_HydrographyPoly_5K'&&f.properties._symbol!==0)continue
   if(key==='37_HydroPolygon_1K'&&f.properties._symbol===0)continue
   const path=new Path2D()
   let left=Infinity,top=Infinity,right=-Infinity,bottom=-Infinity
   for(const ring of f.loadGeometry()){
    for(let n=0;n<ring.length;n++){
     const x=ring[n].x/f.extent,y=ring[n].y/f.extent
     if(n)path.lineTo(x,y);else path.moveTo(x,y)
     left=Math.min(x,left);right=Math.max(x,right);top=Math.min(y,top);bottom=Math.max(y,bottom)
    }
    path.closePath()
   }
   items.push({path,left,top,right,bottom,kind:kind==='road'&&f.properties._symbol<=1?'major':kind})
  }
 }
 if(!items.length)throw Error('No supported features')
 return items
}
let geomWorker=null,workerSequence=0
const vectorWaiting=new Map()
function stopDecoder(){
 geomWorker?.terminate();geomWorker=null
 for(const job of vectorWaiting.values())job.reject(Error('decoder unavailable'))
 vectorWaiting.clear()
}
function prepareDecoder(){
  if(!geomWorker){
   geomWorker=new Worker(rootURL+'decoder.js?v='+assets.decoder,{type:'module'})
   geomWorker.onerror=stopDecoder
   geomWorker.postMessage({decoder:assets.vector})
   geomWorker.onmessage=({data})=>{
    const j=vectorWaiting.get(data.id)
    if(!j)return
    vectorWaiting.delete(data.id)
    if(data.error)j.reject(Error('vector data'))
    else{
     let offset=0
     for(const f of data.items){f.xy=data.coords.subarray(offset,f.stop);offset=f.stop}
     j.resolve(data.items)
    }
   }
  }
}
function decodeTile(buf,signal){
 if(signal.aborted)return Promise.reject(Error('cancelled'))
 const fallback=async()=>unpackVector((await import(rootURL+'vector.js?v='+assets.vector)).read(new Uint8Array(buf)))
 if(!window.Worker)return fallback()
 return new Promise((resolve,reject)=>{
  prepareDecoder()
  const id=++workerSequence
  vectorWaiting.set(id,{resolve,reject})
  signal.addEventListener('abort',()=>{if(vectorWaiting.delete(id))reject(Error('cancelled'))},{once:true})
  const copy=buf.slice(0)
  geomWorker.postMessage({id,buf:copy,decoder:assets.vector},[copy])
 }).catch(err=>{if(signal.aborted)throw err;return fallback()})
}
function featurePath(f){
 if(!f.path){
  const p=new Path2D(),a=f.xy
  for(let i=0;i<a.length;i+=3){
   if(a[i]){if(i)p.closePath();p.moveTo(a[i+1],a[i+2])}
   else p.lineTo(a[i+1],a[i+2])
  }
  p.closePath();f.path=p;f.xy=null
 }
 return f.path
}
function vectorParent(key){
 let entry=vectorParents.get(key)
 if(entry)return entry
 if(window.Worker)try{prepareDecoder()}catch{}
 const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),6000)
 entry={ctl,refs:0,pending:true}
 entry.promise=fetch('https://mapapi.hkmapservice.gov.hk/gs/api/v1.0.0/vt/basemap/WGS84/tile/15/'+key+'.pbf',{signal:ctl.signal,referrerPolicy:'no-referrer'})
  .then(r=>{if(!r.ok)throw Error('Vector HTTP');return r.arrayBuffer()})
 .then(buf=>{
  if(buf.byteLength>8000000)throw Error('Large vector tile')
  return decodeTile(buf,ctl.signal)
 }).catch(err=>{
  if(vectorParents.get(key)===entry)vectorParents.delete(key)
  throw err
 }).finally(()=>{clearTimeout(timer);entry.pending=false})
 vectorParents.set(key,entry)
 return entry
}
function trimVectors(){
 for(const [key,v] of vectorParents){
  if(v.refs)continue
  if(v.pending||vectorParents.size>(economical?3:7)){vectorParents.delete(key);if(v.pending)v.ctl.abort()}
 }
}
function drawVector(coords,items){
 const n=2**(coords.z-15),a=coords.x%n,b=coords.y%n
 const scale=Math.min(economical?1:2,Math.ceil(devicePixelRatio||1)),size=256*scale
 const el=document.createElement('canvas')
 el.width=el.height=size
 const c=el.getContext('2d'),ink=inks[document.documentElement.classList.contains('dark')?'dark':'light']
 c.fillStyle=ink.land;c.fillRect(0,0,size,size)
 c.setTransform(size*n,0,0,size*n,-a*size,-b*size)
 c.lineJoin='round'
 for(const f of items){
  if(f.left*n>a+1.01||f.top*n>b+1.01||f.right*n<a-.01||f.bottom*n<b-.01)continue
  c.fillStyle=ink[f.kind];c.fill(featurePath(f),'evenodd')
  if(f.kind==='water')continue
  c.strokeStyle=['podium','building'].includes(f.kind)?ink.edge:ink.rim
  c.lineWidth=.8/(256*n);c.stroke(f.path)
 }
 return el
}
function addVector(cell,coords,fallback){
 const n=2**(coords.z-15),key=Math.floor(coords.y/n)+'/'+Math.floor(coords.x/n)
 const parent=vectorParent(key)
 parent.refs++
 const j={kind:'base',coords,vector:true,parent}
 cell.jobs.push(j);tileJobs.add(j)
 parent.promise.then(items=>{
  if(j.dead)return
  cell.append(drawVector(coords,items))
  j.ready=true;scheduleStatus()
 }).catch(()=>{
  if(j.dead)return
  tileJobs.delete(j)
  fallback(true);scheduleStatus()
 })
}
const wantsVector=z=>z>=17&&['vector','hybrid'].includes(modeMap)

const SurveyGrid=L.GridLayer.extend({
 createTile(coords){
  const cell=document.createElement('div')
  const suffix='/WGS84/'+tileKey(coords)+'.png'
  cell.jobs=[]
  const raster=backup=>{
   const ground=requestImage('base',coords,provider+'basemap'+suffix,img=>{
   cell.append(img)
   cell.jobs.push(requestImage('label',coords,provider+'label/hk/tc'+suffix,label=>cell.append(label)))
   })
   ground.backup=backup
   cell.jobs.push(ground)
  }
  if(wantsVector(coords.z))addVector(cell,coords,raster)
  else raster(false)
  scheduleStatus()
  return cell
 }
})
function detachSurvey(){
 clearTimeout(requestTimer)
 pendingTiles.length=0
 if(survey)survey.remove()
 for(const j of tileJobs)cancelImage(j)
 survey=logoJob=null
 detailPane.style.opacity='0'
 badge.remove()
 syncCredit()
}
function updateBase(){
 clearTimeout(requestTimer)
 if(modeMap==='simple'||map.getZoom()<(modeMap==='auto'?14:10)){detachSurvey();return}
 if(survey){scheduleStatus();return}
 requestTimer=setTimeout(()=>{
  survey=new SurveyGrid({pane:'survey',minZoom:10,maxZoom:20,noWrap:true,keepBuffer:0,
   updateWhenIdle:true,updateWhenZooming:false,bounds:[[22.12,113.8],[22.58,114.47]]})
  survey.on('tileunload',e=>{e.tile.jobs.forEach(cancelImage);scheduleStatus()})
  detailPane.style.opacity='0'
  const start=()=>{
   badge.addTo(map)
   detailPane.style.opacity='1'
  }
  if(sourceLogo.naturalWidth)start()
  else logoJob=requestImage('logo',null,logoURL,start,sourceLogo)
  survey.addTo(map)
  syncCredit()
 },wantsVector(map.getZoom())?16:55)
}
function chooseBase(value){
 modeMap=value
 refineContext()
 roads()
 try{localStorage.setItem('atlas.basemap',value)}catch{}
 detachSurvey();updateBase()
}
try{const m=localStorage.getItem('atlas.basemap');if(['simple','survey','vector','hybrid'].includes(m))modeMap=m}catch{}
$('mapHint').onclick=()=>modeMap==='simple'?chooseBase('auto'):retryMissing()
$('baseRetry').onclick=retryMissing
$('baseToggle').onclick=()=>{
 hide();$('basePanel').hidden=!$('basePanel').hidden
}
$('baseClose').onclick=()=>{$('basePanel').hidden=true}
$('baseMode').onchange=e=>{chooseBase(e.target.value);$('basePanel').hidden=true}
map.on('click dragstart',()=>{$('basePanel').hidden=true})

function draw(k,fillColor,color,weight,opacity=1){return L.geoJSON(base[k],{renderer:sketchRenderer,interactive:false,style:{color,weight,opacity,fillColor,fillOpacity:1,fill:!!fillColor,smoothFactor:.65}})}
draw('outside','#e0e9e8','#b9c9cc',1).addTo(map);const landLayer=draw('land','#f8f7ef','#98c0c7',1).addTo(map);
const parks=draw('park','#dcebd9','#cfe1ce',.4).addTo(map);
draw('lake','#c4e2ee','#bedae2',.5).addTo(map);
const streets=draw('minor',null,'#cbd0c7',1,.95).addTo(map);
const mainRoad=draw('major',null,'#e3c790',1.8).addTo(map);
map.createPane('projects');map.getPane('projects').style.zIndex=420;
const projects=L.canvas({pane:'projects',padding:.2,tolerance:4});
const overviewRoutes=[],routes=base.extra.map(([rail,...coords])=>({rail,coords,box:L.latLngBounds(coords.map(([x,y])=>[y,x]))}));
const fine=L.layerGroup().addTo(map),boundsLayer=L.layerGroup().addTo(map);
map.createPane('extraRoads');map.getPane('extraRoads').style.zIndex=260;map.getPane('extraRoads').style.pointerEvents='none';
const canvas=L.canvas({pane:'extraRoads',padding:.2});
const roadCells=new Map(),roadLoads=new Map()
let roadSeq=0,roadKey='',roadLabels=[],lastFailure=0
const lightDevice=(navigator.deviceMemory||8)<=3||(navigator.hardwareConcurrency||8)<=3
let economical=lightDevice
const roadIndexes=new Map(),roadControllers=new Map()
async function readCell(k){
 const [,s,x,y]=k.match(/^g(\d+)_(\d+)_(\d+)$/)
 const index='net'+Math.floor(x*10/s)+'_'+Math.floor(y*10/s)
 const ctl=new AbortController()
 roadControllers.set(k,ctl)
 if(!roadIndexes.has(index))roadIndexes.set(index,asset(index).catch(e=>{roadIndexes.delete(index);throw e}))
 const hashes=await roadIndexes.get(index)
 if(ctl.signal.aborted)throw Error('obsolete')
 return hashes[k]?getAsset(k,hashes,rootURL,ctl.signal):{lines:[]}
}
function requestRoads(){
 const z=map.getZoom()
 if(!base.roadDate||z<15){
  for(const c of roadControllers.values())c.abort()
  roadControllers.clear();roadLoads.clear()
  if(roadKey){roadKey='';roadSeq++;routes.length=0;roadLabels=[]}
  if(z>=12)loadStreets()
  return false
 }
 const b=map.getBounds().pad(.15),keys=[],scale=z>=17.5?200:z>=15.75?100:40
 for(let a=Math.floor(b.getWest()*scale);a<=Math.floor(b.getEast()*scale);a++)
 for(let j=Math.floor(b.getSouth()*scale);j<=Math.floor(b.getNorth()*scale);j++){
  const index='net'+Math.floor(a*10/scale)+'_'+Math.floor(j*10/scale)
  if(assets[index])keys.push('g'+scale+'_'+a+'_'+j)
 }
 for(const [k,c] of roadControllers)if(!keys.includes(k)){c.abort();roadLoads.delete(k);roadControllers.delete(k)}
 if(!keys.length){roadKey='';roadSeq++;routes.length=0;roadLabels=[];loadStreets();return false}
 const key=keys.join(',')
 if(key===roadKey)return true
 roadKey=key
 const seq=++roadSeq
 Promise.allSettled(keys.map(k=>{
  if(roadCells.has(k))return roadCells.get(k)
  if(!roadLoads.has(k)){const job=readCell(k).then(d=>{
    roadCells.set(k,d.lines)
    while(roadCells.size>(economical?6:16))roadCells.delete(roadCells.keys().next().value)
    return d.lines
  }).finally(()=>{if(roadLoads.get(k)===job){roadLoads.delete(k);roadControllers.delete(k)}});roadLoads.set(k,job)}
  return roadLoads.get(k)
 })).then(result=>{
  if(seq!==roadSeq)return
  const seen=new Set()
  routes.length=0
  for(const v of result)for(const [id,kind,level,grade,name,coords] of v.value||[]){
   if(seen.has(id))continue
   seen.add(id)
   let west=180,east=-180,south=90,north=-90
   for(const [x,y] of coords){west=Math.min(west,x);east=Math.max(east,x);south=Math.min(south,y);north=Math.max(north,y)}
   routes.push({kind,level,grade,name,coords,box:L.latLngBounds([south,west],[north,east])})
  }
  routes.sort((a,b)=>a.level-b.level)
  drawNetwork();paint()
  if(result.some(v=>v.status==='rejected')){
   roadKey='failed'
   if(Date.now()-lastFailure>30000){lastFailure=Date.now();alertText('部分街道未載入，移動地圖可重試')}
   loadStreets()
  }
 })
 return true
}
function drawNetwork(){
 paintedRoads={zoom:map.getZoom(),bounds:map.getBounds().pad(.075)}
 const start=performance.now(),z=map.getZoom(),box=map.getBounds().pad(.12)
 const hybrid=modeMap==='hybrid'&&z>=16.5
 const dark=document.documentElement.classList.contains('dark'),groups=new Map(),names=new Map()
 fine.clearLayers()
 for(const r of routes){
  if(!r.kind||!box.intersects(r.box))continue
  const {kind,grade,name,level}=r
  const coords=r.coords.map(([x,y])=>[y,x])
  if(name&&kind>1&&z>=16&&name.length<22){
   for(let i=1;i<coords.length;i++){
    const a=map.latLngToContainerPoint(coords[i-1]),b=map.latLngToContainerPoint(coords[i])
    const len=a.distanceTo(b),p=map.containerPointToLatLng(a.add(b).divideBy(2))
    if(len<name.length*12+16||len<=(names.get(name)?.len||0)||!box.contains(p))continue
    const angle=(Math.atan2(b.y-a.y,b.x-a.x)*180/Math.PI+270)%180-90
    names.set(name,{len,row:[name,p.lat,p.lng,16,'street',angle]})
   }
  }
  if(hybrid&&kind>=3&&!grade)continue
  const k=level+'/'+kind+'/'+grade
  if(!groups.has(k))groups.set(k,{kind,grade,paths:[]})
  groups.get(k).paths.push(coords)
 }
 roadLabels=[...names.values()].sort((a,b)=>b.len-a.len).slice(0,60).map(v=>v.row)
 for(const {kind,grade,paths} of groups.values()){
  const weight=kind===1?2:kind===2?(grade?2.6:1.5):kind===3?2.5:4
  const line=(color,w,dashArray=null)=>L.polyline(paths,{renderer:canvas,interactive:false,color,weight:w,dashArray,opacity:grade<0?.65:.93}).addTo(fine)
  if(grade>0&&!economical)line(dark?'#172534':'#8396ab',weight+2.2)
  line(grade>0?(dark?'#ebf5ff':'#fff'):kind===1?(dark?'#dcc9f5':'#705678'):grade<0?(dark?'#c0ccde':'#5c6879'):hybrid?(dark?'#ffca81':'#9a6532'):kind===4?'#b4c7da':'#b6bec3',weight,grade<0?'4 4':kind===1?'6 3':kind===2&&!grade?'3 3':null)
 }
 if(performance.now()-start>65&&window.Deck?.quality()!=='fine')economical=true
}
window.addEventListener('online',()=>{if(roadKey==='failed')roads()})

let paintedRoads=null
function roads(){
 paintedRoads={zoom:map.getZoom(),bounds:map.getBounds().pad(.075)}
 const hybrid=modeMap==='hybrid'&&map.getZoom()>=16.5
 map.getPane('extraRoads').style.zIndex=hybrid?315:260
 if(requestRoads()){drawNetwork();return}
 roadLabels=[]
 fine.clearLayers();let z=map.getZoom();streets.setStyle({weight:z<12?1:z<14?2:4});mainRoad.setStyle({weight:z<12?1.8:z<14?3:5});
 if(z<12)return;
 let box=map.getBounds().pad(.2);
 for(let k of [0,1]){if(!k&&z<13)continue;
 let paths=overviewRoutes.filter(a=>a.rail===k&&a.box.intersects(box)).map(a=>a.coords.map(([x,y])=>[y,x]));
 if(paths.length)L.polyline(paths,{renderer:canvas,interactive:false,color:k?'#7c8596':hybrid?'#a66b35':'#d7d9d4',weight:k?1.9:hybrid?1.8:z<15?1.4:2.6,dashArray:k?'5 4':hybrid?'3 4':null}).addTo(fine)}
}
function boundary(){
 boundsLayer.clearLayers();
 for(let [n,g] of Object.entries(base.zones))if(edge||n===zone.value)L.geoJSON(g,{interactive:false,style:{color:n===zone.value?'#155767':'#668497',weight:n===zone.value?2.5:1,dashArray:'5 4',fill:false}}).addTo(boundsLayer)
}
function borderSwitch(){edge=!edge;$('borders').setAttribute('aria-pressed',edge);boundary()}
zone.onchange=()=>{clearArea();closeD();boundary();render();if(zone.value){map.fitBounds(L.geoJSON(base.zones[zone.value]).getBounds(),{paddingTopLeft:[10,66],paddingBottomRight:[30,mob()?120:25],animate:false})}else home();if(mob())hide()};

const places=[['元朗',22.447,114.026],['屯門',22.39,113.97],['上水',22.506,114.126],['大埔',22.452,114.167],['西貢',22.384,114.273],['荃灣',22.371,114.116],['沙田',22.384,114.191],['九龍',22.327,114.18],['香港島',22.258,114.184],['大嶼山',22.249,113.951],['東涌',22.292,113.943],['南丫島',22.205,114.127],['大鵬灣',22.49,114.345,1],['大嶼海峽',22.313,114.014,1],['天水圍',22.458,113.998,2],['洪水橋',22.43,113.994,2],['將軍澳',22.312,114.26,2],['中環',22.281,114.156,2],['尖沙咀',22.298,114.173,2],['粉嶺',22.493,114.142,2],['馬鞍山',22.425,114.231,2],['錦田',22.44,114.067,2],['深水埗',22.33,114.162,2],['赤鱲角',22.31,113.916,2]];
// Keep the fallback shorelines, but avoid swapping the full layer during panning.
let contextTask,contextData,contextTimer
function refineContext(){
 clearTimeout(contextTimer)
 if(contextData===true)return
 contextTimer=setTimeout(async()=>{
  try{
   if(!contextData)contextData=await (contextTask??=asset('context'))
   if(contextData===true)return
   base.text=contextData.text
   if(!visibleSurvey||map.getZoom()<14){
    landLayer.clearLayers().addData(contextData.land).bringToBack()
    contextData=true
   }
   if(!visibleSurvey||map.getZoom()<14)paint()
  }catch{contextTask=null}
 },2200)
}
map.on('movestart',()=>clearTimeout(contextTimer))
map.on('moveend',refineContext)
refineContext()
const day=meta.checked.slice(0,10).replaceAll('-','.')
const norm=s=>toCN(String(s||'').normalize('NFKC').replaceAll('峯','峰')).toLowerCase().replace(/[\s,，.、·/()（）-]/g,'')
Object.assign(cats,{sale:['預售樓花','#007877']})
Object.assign(stages,{waiting:'預售待批',issued:'曾批出預售同意書',ended:'拒絕或撤回',cancelled:'同意書已取消'})
Object.assign(pal,{waiting:'#80599c',issued:'#007877',ended:'#727987',cancelled:'#994936'})
data.push(...meta.sales)
const palette={rd:'#AD4700',ce:'#804824',ac:'#176437',ho:'#204BB3',ha:'#AF145D',de:'#805C00',mall:'#B52524',bd:'#00667C',tp:'#7030AC',walk:'#486800',noise:'#434D5B',water:'#164475',rail:'#75214D',sale:'#A23912'}
for(const [k,v] of Object.entries(palette))cats[k][1]=v
Object.assign(pal,{plan:'#475970',pending:'#7032A6',deferred:'#885700',appeal:'#9E1A60',awaiting:'#505E67',rezoning:'#5933A0',agreed:'#154E91',granted:'#204DB6',approved:'#006674',consent:'#126335',started:'#AB4100',build:'#AB4100',listed:'#9D4420',forecast:'#455B6C',done:'#535E67',withdrawn:'#8D2036',rejected:'#8D2036',revoked:'#8D2036',stale:'#505E67',issued:'#126335',waiting:'#7032A6',ended:'#535E67',cancelled:'#8D2036'})
const symbols={
 rd:'M2 13L17 3L20 7L5 17Z', ce:'M10 1L19 10L10 19L1 10Z',
 ac:'M7 2H13V7H18V13H13V18H7V13H2V7H7Z',
 ho:'M2 2H18V18H2Z',ha:'M1 9L10 1L19 9V18H12V12H8V18H1Z',
 de:'M2 2H18V18H2Z M6 6V14H14V6Z',
 mall:'M4 5H7Q10 -2 13 5H16L19 18H1Z M8 8H12V6H8Z',
 bd:'M10 1L19 18H1Z',tp:'M10 1A9 9 0 1 1 9.99 1Z',
 walk:'M1 2H7L11 10L7 18H1L5 10Z M9 2H15L19 10L15 18H9L13 10Z',
 noise:'M1 6H19V14H1Z',water:'M2 3H8V6H5V10H2Z M12 3H18V10H15V6H12Z M2 12H5V15H8V18H2Z M12 15H15V12H18V18H12Z',
 rail:'M1 5H19V8H1Z M1 12H19V15H1Z',sale:'M5 2H15L19 10L15 18H5L1 10Z'}
function glyph(k,c,size=18){
 const p=symbols[k],d='d="'+p+'" fill-rule="evenodd" stroke-linejoin="round"'
 return '<svg class="glyph" data-cat="'+k+'" width="'+size+'" height="'+size+'" viewBox="-2 -2 24 24" aria-hidden="true"><path '+d+' stroke="#fff" stroke-width="4" fill="#fff"/><path '+d+' stroke="'+c+'" stroke-width=".7" fill="'+c+'"/></svg>'
}
function phaseKey(r){return r.application?.open?'consult':r.phase}
pal.consult='#AB1856';stages.consult='公眾諮詢中'

const names={pcrdp:'住宅預售待批',pcrd:'住宅預售批出',pcrdw:'住宅拒絕或撤回',cancel:'住宅同意書取消',pcnrdp:'非住宅預售待批',pcnrd:'非住宅預售批出',pcnrdw:'非住宅拒絕或撤回',quarter:'城規會季度決定',walk:'行人設施',noise:'隔音屏障',water:'水務基建',los:'房屋休憩用地',north:'北都研究範圍',area1:'粉嶺、上水及元朗東',area2:'香港區',area3:'九龍區',area4:'西貢及離島',area5:'沙田、大埔及北區',area6:'屯門及元朗西',area7:'荃灣及西九龍',decisions:'城規會審議決定',amend:'城規會改劃決定',sites:'城規會申請地界',bd:'屋宇署 5.3–5.6',tp:'城規會 · 指定用途',plan:'建築署規劃',work:'建築署施工',mall:'房委會商場',ce:'土木工程拓展署',ha:'房協',ho:'房委會住宅',de:'發展局',rd:'路政署道路',rail:'路政署鐵路'}
const late=Date.now()-Date.parse(meta.checked)>48*3600000;const failed=Object.keys(meta.sources).filter(i=>!['ok','skipped'].includes(meta.sources[i].status))
function sourceRow([k,v]){
 const p=meta.policies[k]||{},when=v.period||v.changed?.slice(0,10)
 const stamp=t=>t?esc(t.slice(0,19).replace('T',' ')):'未有紀錄'
 const state=statusOf(v)
 return '<div class="srcrow"><div class="row"><b>'+esc(names[k]||k)+'</b><strong class="'+(state==='正常'?'ok7':'warn7')+'">'+state+'</strong></div><small>'+esc(p.frequency)+' · '+esc(v.basis||'官方資料期')+' '+esc(v.period||'未提供')+'<br>檢查 '+stamp(v.check)+'<br>取得資料 '+stamp(v.download)+'<br>內容變動 '+stamp(v.changed)+'<br>寫入資料庫 '+stamp(v.written)+'<br>上次成功 '+stamp(v.ok)+'<br>'+({open:'開放數據',link:'僅連結',review:'授權待核'}[p.mode]||'待核')+' · <a href="'+esc(p.page)+'" target="_blank" rel="noopener">'+esc(p.publisher)+' ↗</a>'+(v.status!=='ok'?' · '+esc(v.note):'')+'</small></div>'
}
$('health').innerHTML='<b>公開測試版 · 香港時間 '+esc(meta.checked.slice(0,16).replace('T',' '))+'</b><p>按資料來源查閱官方目錄。不同資料集的更新周期各異。</p>'+Object.entries(meta.policies).map(([k,p])=>'<div class="srcrow"><a href="'+esc(p.url)+'" target="_blank" rel="noopener">'+esc(p.provider)+' · '+esc(p.name)+' ↗</a>　'+(k==='north'?meta.north.length:k==='los'?data.filter(r=>r.openSpace).length:data.filter(r=>r.origin===k).length)+' 項<small style="display:block">'+esc(meta.sources[k]?.status==='fallback'?'同步失敗 · 沿用上次資料':'最近成功')+'　'+esc((meta.sources[k]?.ok||meta.checked).slice(0,16).replace('T',' '))+'</small></div>').join('')


if(late||failed.length){
 $('atlasState').textContent=late?'更新逾時':'部分沿用舊資料'
 $('atlasState').classList.add('delayed')
}
$('atlasState').setAttribute('aria-live','polite')
void Recovery513.load().catch(()=>{})
const atlasVersion=$('edition').textContent.trim()
$('snapshot').textContent='資料快照 '+day+' · 屋宇署月報至 '+meta.latest
const pinLayer=L.layerGroup().addTo(map)
let anchor=null,radiusM=0,viewBox=null,choices=[],limit=80,placeLimit=4
const extraLocations=[...Object.entries(base.zones).map(([n,g])=>{let c=L.geoJSON(g).getBounds().getCenter();return [n,c.lat,c.lng,'行政區','']}),...places.filter(([n])=>!locs.some(a=>a[0]===n&&a[3]==='地名')).map(([n,y,x])=>[n,y,x,'地名',''])]
const gazette=extraLocations.map(a=>[a,norm(a[0]),norm(a[4])])
const exact32=new Map(),names04=new Map()
// Independently of the current district / layer filters, an exact known
// estate name can lead to the existing project point. It is not an address
// geocode. Never collapse two candidate buildings into an averaged pin.
const housingPlaces=new Map(),housingRows=new WeakMap()
for(const r of data){
 if(r.origin!=='ha'||r.missing||r.g?.length!==1||r.g[0].type!=='Point'||['done','stale','withdrawn'].includes(r.phase))continue
 const notice=r.nameNotice
 // Bilingual Hemma names supplied by the original open feed work even
 // without a separate announcement. Do not promote generic area names.
 const en=notice?.english||r.aliases?.find(t=>/^Hemma [A-Za-z ]+$/i.test(t))
 if(!en||!notice&&!/^[一-鿿]{2,8}$/.test(r.title))continue
 const name=notice?.name||r.title,[x,y]=r.g[0].coordinates
 const place=[name,y,x,'房協項目',en+' · 項目代表點'+(notice?' · '+notice.address+'（暫編）':'')]
 housingRows.set(place,r)
 for(const t of new Set([r.title,name,en,...(r.aliases||[])].map(norm))){
  if(t.length<2||t==='房協'||t==='房协')continue
  housingPlaces.set(t,housingPlaces.has(t)?null:place)
 }
}
function index04(){
 names04.clear()
 for(const [r,n,e]of gazette){
  for(const key of new Set([n,e,e.split('·')[0]])){
   if(!key)continue
   if(!names04.has(key))names04.set(key,[])
   names04.get(key).push(r)
  }
 }
}
function phase04(term){
 const pattern=/^(形点|太古城中心)(?:第)?(一|二|1|2|i|ii)期?$/
 return term.replace(pattern,(_,n,v)=>n+(n==='形点'?(['一','1','i'].includes(v)?'i':'ii'):(['一','1','i'].includes(v)?'第一期':'第二期')))
}
function searchPlaces(term){
 term=phase04(term)
 if(searchReady&&exact32.has(term))return exact32.get(term).slice()

 let seen=new Set(),l=[];const short=term.replace(/^(?:新界|九龙|香港岛)?(?:元朗|屯门|大埔|沙田|荃湾|葵青|北区|西贡|离岛|油尖旺|深水埗|九龙城|黄大仙|观塘|中西区|湾仔|东区|南区)区?(?=.{3})/,'')
 const hit=names04.get(term)
 if(hit&&term.length>=3&&hit.length>=4)return hit.slice()
 for(let [r,n,e] of gazette){
  if(!n.includes(term)&&!e.includes(term)&&!(short!==term&&(n.includes(short)||e.includes(short))))continue
  let id=r[0]+(r[3]==='地名'?'':r[1].toFixed(3)+r[2].toFixed(3))
  if(seen.has(id)&&r[3]!=='屋苑／地標')continue
  seen.add(id)
  let score=n===term||e===term||n===short||e===short||(r[4].includes(' · ')&&r[4].split(' · ').some(t=>norm(t)===term))?0:n.startsWith(term)||e.startsWith(term)?1:2
  l.push([n===term?-1:score,r])
 }
 const result=l.sort((a,b)=>a[0]-b[0]||a[1][0].length-b[1][0].length).map(x=>x[1])
 const housing=housingPlaces.get(term)
 if(housing&&!result.some(r=>norm(r[0])===norm(housing[0])&&L.latLng(r[1],r[2]).distanceTo([housing[1],housing[2]])<150))result.unshift(housing)
 if(searchReady&&term.length>1&&result.length<500){
  if(exact32.size>=80)exact32.delete(exact32.keys().next().value)
  exact32.set(term,result)
 }
 return result.slice()
}
const roadsByEnd=new Map()
function fillRoads(){for(let [n,y,x,k,en] of locs){
 if(k!=='道路'||!en||!/[一-鿿]/.test(n))continue
 let parts=en.toLowerCase().split(' '),tail=parts.at(-1)
 if(!roadsByEnd.has(tail))roadsByEnd.set(tail,new Map())
 let m=roadsByEnd.get(tail)
 if(!m.has(parts.join(' ')))m.set(parts.join(' '),new Set())
 m.get(parts.join(' ')).add(n)
}}
function cnRoads(txt){
 let words=txt.toLowerCase().split(/[^a-z0-9'-]+/),res=new Set()
 words.forEach((w,j)=>{
  let roads=roadsByEnd.get(w);if(!roads)return
  for(let i=Math.max(0,j-6);i<j;i++){
   let options=roads.get(words.slice(i,j+1).join(' '))
   if(options){if(options.size===1)res.add([...options][0]);break}
  }
 })
 return [...res].join('、')
}
data.forEach((r,i)=>r.idx=i);let searchIndex=null;function makeIndex(){return data.map((r,i)=>{
 r.idx=i
 let txt=[r.use,r.part,r.lot,r.title,r.label,r.pid,cats[r.category][0],r.publisher,r.case,r.caseUse,...(r.tags||[]),...r.districts,...(r.aliases||[])].join(' ')
 const terms={'長者日間護理':'日間中心 長者日間護理中心','商場':'購物中心 shopping mall','公眾停車場':'公共停車場','公園及休憩用地':'公園 休憩用地','學校':'教育','社福':'社會福利','診所及健康中心':'醫療 健康院','醫院':'醫療','公共交通交匯處':'公共運輸交匯處 交通交匯處','幼兒服務':'幼兒中心 托兒所','幼稚園':'教育'}
 txt+=' '+Object.keys(r.facilities||{}).map(k=>terms[k]||'').join(' ')
 txt+=' '+[r.application?.locality,...(r.application?.lots||[]),stageName(r),r.application?.open?'公眾諮詢 徵詢意見':'',r.tags?.includes('安老院舍')?'老人院 護老院 RCHE':'',r.application?.temp?'臨時':''].join(' ')
 if(r.category==='bd'){r.local=cnRoads(r.aliases.at(-1));txt+=' '+r.local
 for(const a of r.aliases){for(let m of a.matchAll(/d[.]?\s*d[.]?\s*(\d+)/ig))txt+=' DD '+m[1];for(let m of a.matchAll(/lots?\s*(\d+)/ig))txt+=' Lot '+m[1]}}
 if(r.category==='ho'&&/公共租住/.test(r.label))txt+=' 公屋'
 if(r.category==='ha')txt+=' 香港房屋協會 HKHS 房協'+(r.nameNotice?.sourceTitle||r.title)
 txt+=' '+Env.housing(r);if(Env.housing(r)==='私人住宅')txt+=' 私樓'
 return norm(txt)
})}
function placeList(term,visibleRows){return (term&&!searchReady?'<small>地點索引載入中…</small>':'')+placeRows(term,visibleRows)}
function updateArea(){
 $('areaList').querySelector('span').textContent=anchor&&radiusM?'附近':'此區';let holder=$('nearby');holder.hidden=!anchor&&!viewBox
 holder.innerHTML='<div class="row"><b>'+esc(viewBox?'指定畫面範圍':anchor?.[0])+'</b><button aria-label="清除位置" onclick="clearArea();render()">×</button></div>'+(anchor?'<div class="actions"><button onclick="editArea()">＋ 關注</button><button onclick="share(\'point\')">分享地點</button></div><div class="radii">'+[0,...radii].map(n=>'<button aria-pressed="'+(radiusM===n)+'" onclick="around('+n+')">'+(n===0?'不限':n<1000?n+' m':n/1000+' km')+'</button>').join('')+'</div>':'')
}
function clearArea(){stopFix();anchor=null;radiusM=0;viewBox=null;pinLayer.clearLayers();updateArea()}
function locate(i){
 let a=choices[i];if(!a)return;remember(q.value)
 q.value='';zone.value='';boundary();clearArea();anchor=a;mode=0;rail=reviewOnly=false;near=null
 around(0)
}
function around(m){
 closeD();hide();pinLayer.clearLayers();radiusM=m;viewBox=null
 let [n,y,x,k]=anchor,pt=[y,x]
 if(k==='行政區'&&!m){zone.value=n;boundary();map.fitBounds(L.geoJSON(base.zones[n]).getBounds(),{padding:[45,65],animate:false})}
 else{
  if(k==='行政區'){zone.value='';boundary()}
  if(m){
   let circle=L.circle(pt,{radius:m,color:'#137467',weight:2,dashArray:'6 4',fillOpacity:.055,interactive:false}).addTo(pinLayer)
   map.fitBounds(circle.getBounds(),{paddingTopLeft:[15,mob()?130:108],paddingBottomRight:[45,92],maxZoom:16,animate:false})
  }else map.setView(pt,k==='地名'?13:k==='屋苑／地標'||k==='建築'||k==='屋苑'?17:15,{animate:false})
  L.marker(pt,{interactive:false,keyboard:false,zIndexOffset:3000,icon:L.divIcon({className:'focuspin',iconAnchor:[9,9],iconSize:[18,18],html:'<span>'+esc(n)+'</span>'})}).addTo(pinLayer)
 }
 updateArea();render()
}
function inArea(g){return areaAt59(g,viewBox,radiusM,anchor)}
function areaAt59(g,viewBox,radiusM,anchor){
 if(!viewBox&&!radiusM)return true
 let c=g.coordinates,center=anchor&&L.latLng(anchor[1],anchor[2])
 const ll=p=>L.latLng(p[1],p[0]),point=p=>viewBox?viewBox.contains(ll(p)):center.distanceTo(ll(p))<=radiusM
 if(g.type==='Point')return point(c)
 if(g.type==='MultiPoint')return c.some(point)
 function path(coords){
  if(coords.some(point))return true
  let origin=viewBox?viewBox.getCenter():center
  let project=([x,y])=>L.point((x-origin.lng)*111195*Math.cos(origin.lat*Math.PI/180),(y-origin.lat)*111195)
  let bounds=viewBox&&L.bounds(project([viewBox.getWest(),viewBox.getSouth()]),project([viewBox.getEast(),viewBox.getNorth()]))
  let a=project(coords[0])
  for(let i=1;i<coords.length;i++){
   let b=project(coords[i])
   if(viewBox?L.LineUtil.clipSegment(a,b,bounds):L.LineUtil.pointToSegmentDistance(L.point(0,0),a,b)<=radiusM)return true
   a=b
  }return false
 }
 if(g.type==='Polygon'||g.type==='MultiPolygon'){
  const origin=viewBox?viewBox.getCenter():center,x=origin.lng,y=origin.lat
  function inside(ring){
   let hit=false
   for(let i=0,j=ring.length-1;i<ring.length;j=i++){
    let [a,b]=ring[i],[d,e]=ring[j]
    if((b>y)!==(e>y)&&x<(d-a)*(y-b)/(e-b)+a)hit=!hit
   }return hit
  }
  return (g.type==='Polygon'?[c]:c).some(poly=>poly.some(path)||inside(poly[0])&&!poly.slice(1).some(inside))
 }
 return g.type==='LineString'?path(c):g.type==='MultiLineString'&&c.some(path)
}
function areaList(){quickKey="全部";window.Works?.dismiss();
 if(window.Works?.enabled())window.Works.update()
 if(anchor&&radiusM){q.value='';tab(1);$('results').scrollTop=0}
 else withinView()
}
function withinView(){clearArea();closeD();viewBox=map.getBounds();q.value='';zone.value='';boundary();updateArea();rail=reviewOnly=false;near=null;tab(1)}
function proof(r){
 if(!r.facilities)return ''
 return '<section class="proof"><b>民生設施 · 辨識依據</b>'+Object.entries(r.facilities).map(([k,[field,word]])=>'<div><strong>'+esc(k)+'</strong><small>'+esc(field)+'　「'+esc(word)+'」</small></div>').join('')+'<p>包括新建、改建及擴建。用途按官方文字整理，未確認開放日期或服務名額。</p><a href="'+esc(r.url)+'" target="_blank" rel="noopener">核對官方來源 ↗</a></section>'
}
function planDetails(r){
 const a=r.application;if(!a)return ''
 let html='<section class="history"><b>第 '+esc(a.section)+' 條　'+esc(a.num)+'</b>'
 for(const [label,value] of [['申請地區',a.locality],['收到申請',a.received],['意見截止',a.deadline],[(a.phase==='deferred'&&a.meeting<=meta.checked.slice(0,10))?'原定會期':a.meeting<=meta.checked.slice(0,10)?'名單會期':'暫定會期',a.meeting],['決定日期',a.decided]]){
  if(value)html+='<div><time>'+label+'</time>'+esc(value)+'</div>'
 }
 html+='</section><p>'+esc(a.use)+'</p>'
 if(a.phase==='awaiting')html+='<p class="brief">名單會期已過，未能核實最新決定。</p>'
 if(r.category==='bd')html+='<p class="brief">按官方申請範圍、用途及日期推定關聯，並非官方確認。<a target="_blank" rel="noopener" href="'+esc(a.url)+'">申請詳情 ↗</a></p>'
 if(a.archivedDecision)html+='<p class="brief">沿用歷史結案紀錄，最新數據尚未核實，請查閱城規會個案。</p>'
 if(a.summary)html+='<a href="'+esc(a.summary)+'" target="_blank" rel="noopener">城規會開放數據 ↗</a>'
 if(a.changes?.length>1)html+='<details><summary>歷次名單更新</summary>'+a.changes.map(([d,k,m])=>'<p>'+esc(d+' · '+k+' · 會期 '+m)+'</p>').join('')+'</details>'
 return html+'<p class="note">申請界線只表示遞交範圍，未確認施工。會期及意見限期以城規會最新公告為準。</p>'
}
function timeline(r){
 if(!r.events)return ''
 const labels={16:'城規會批准申請',53:'建築圖則獲批',54:'獲發施工同意書',55:'接獲上蓋工程動工通知',56:'獲發佔用許可證'}
 let t='<section class="history"><b>發展紀錄</b>'+r.events.map(([d,n])=>'<div><time>'+esc(d)+'</time>'+labels[n]+'</div>').join('')+'</section>'
 if(r.category==='bd'){
  t+='<p>'+esc(r.aliases.at(-1))+'</p>'+(r.local?'<p>街道索引　'+esc(r.local)+'</p>':'')
  if(r.blocks&&r.blocks!=='0')t+='<p>座數　'+esc(r.blocks)+'</p>';if(r.case&&!r.application)t+='<p class="brief">規劃與樓宇紀錄為系統推定配對，未經官方確認。</p>'
  if(r.units)t+='<b>住宅單位　'+r.units.toLocaleString()+' 伙</b>'
  if(r.op)t+='<p>佔用許可證　'+esc(r.op)+'</p>'
  t+='<p class="note">屋宇署月報至 '+meta.latest+'。按地址、位置及樓宇資料配對。獲發佔用許可證不代表附設商戶已開業。</p>'
 }
 return t+(r.why?'<div class="brief">'+esc(r.why)+'</div>':'')
}

// 0.01 degree cells keep label work proportional to the viewport.
const labelGrid=new Map()
function indexPoint([name,y,x,type],min,style){
 if(!min||!name||name.length>25)return
 const cell=Math.floor(y*100)*100000+Math.floor(x*100)
 if(!labelGrid.has(cell))labelGrid.set(cell,[])
 labelGrid.get(cell).push([name,y,x,min,style])
}
function fillLabels(){for(const r of estates){
 indexPoint(r,15,'estateLabel')
 for(const [name,y,x] of r[5]||[])indexPoint([name,y,x],18,'building')
}
for(const r of locs){
 const t=r[3],min=({'屋苑':15,'車站':15,'道路':16,'商場':16,'設施':16,'公園':16,'建築':17})[t]
 indexPoint(r,min,t==='建築'?'building':t==='道路'?'street':t==='車站'?'station':'local')
}}
function nearbyLabels(box,z){
 if(z<15)return []
 const rows=[]
 for(let i=Math.floor(box.getSouth()*100);i<=Math.floor(box.getNorth()*100);i++)
 for(let j=Math.floor(box.getWest()*100);j<=Math.floor(box.getEast()*100);j++)
 for(let r of labelGrid.get(i*100000+j)||[])if(r[3]<=z&&box.contains([r[1],r[2]]))rows.push(r)
 return rows.sort((a,b)=>a[3]-b[3]||Number(b[4]==='estateLabel')-Number(a[4]==='estateLabel'))
}
function normal56(){return window.Future56?.mask()?Future56.other(shown):shown}
function paint(){if(batch32)return;showSites();
 labels.clearLayers();markers.clearLayers();
 let taken=[],seen=new Set(),z=map.getZoom();
 const labelPlaces=()=>{let box=map.getBounds().pad(.12);
 if(anchor){
   const p=map.latLngToContainerPoint([anchor[1],anchor[2]])
   seen.add(anchor[0]);taken.push([p.x,p.y-16,Math.min(228,anchor[0].length*14+24),58])
 }
 let placed=0
 for(let [n,y,x,k=0,style,angle=0] of roadLabels.concat(nearbyLabels(box,z),places,base.text)){
 if(placed>=(economical?48:mob()?80:220))break
 if(k===2&&z<12||k>=10&&z<k||seen.has(n)||!box.contains([y,x]))continue;
 let pt=map.latLngToContainerPoint([y,x]),w=n.length*(k>=13?12:15)+14,h=22;
 if(angle){const rad=angle*Math.PI/180,cs=Math.abs(Math.cos(rad)),sn=Math.abs(Math.sin(rad));[w,h]=[w*cs+h*sn,h*cs+w*sn]}
 if(k===0&&z<10&&['荃灣','東涌'].includes(n))continue;
 for(let [dx,dy] of (style==='estateLabel'?[[0,0],[0,26],[0,-26]]:k>=11?[[0,0]]:[[0,0],[0,19],[0,-19],[19,0],[-19,0],[0,31],[0,-31]])){
 let a=pt.x+dx,b=pt.y+dy;
 if(taken.some(([cx,cy,m,l])=>Math.abs(a-cx)<(m+w)/2+4&&Math.abs(b-cy)<(l+h)/2+3))continue;
 let kind=style||(k===1?'sea':k>=11?(n.endsWith('站')?'station':k>=13?'local':'place'):'');
 L.marker([y,x],{interactive:false,keyboard:false,zIndexOffset:-5000,icon:L.divIcon({className:'',iconSize:[0,0],iconAnchor:[-dx,-dy],html:'<div class="label '+kind+'" style="--bearing:'+angle+'deg">'+esc(n)+'</div>'})}).addTo(labels);
 placed++;taken.push([a,b,w,h]);seen.add(n);break
 }}};
 const groups=[],cells=new Map(),radius=z>=17?23:z>=15?27:z>=12?34:z>=10?47:55;
 const visible=map.getBounds().pad(.25);for(let r of normal56())for(let g of r.g)if(g.type.includes('Point'))for(let xy of g.type==='Point'?[g.coordinates]:g.coordinates){
 let ll=L.latLng(xy[1],xy[0]);if(!visible.contains(ll))continue;let pt=map.project(ll),cx=Math.floor(pt.x/radius),cy=Math.floor(pt.y/radius),cl; for(let u=cx-1;u<=cx+1;u++)for(let v=cy-1;v<=cy+1;v++)for(let a of cells.get(u+","+v)||[])if((!cl||a.order<cl.order)&&a.pt.distanceTo(pt)<radius)cl=a;
 if(!cl){const key=cx+','+cy;if(!cells.has(key))cells.set(key,[]);groups.push(cl={pt,ll,rows:[],locs:[],order:groups.length});cells.get(key).push(cl)}cl.rows.push(r);cl.locs.push(ll)}
 for(let cl of groups){
 let a=cl.rows,n=a.length,s=n>1?(n>9?35:29):(mob()?26:23),unique=[...new Set(a)],color=new Set(a.map(tint)).size===1?tint(a[0]):'#163f50';
 let p=map.latLngToContainerPoint(cl.ll);if(!map.getBounds().pad(.17).contains(cl.ll))continue;taken.push([p.x,p.y,s,s]);
 const desc=n===1?a[0].title:n+' 個位置 · '+unique.length+' 項';
 let m=L.marker(cl.ll,{title:desc,alt:desc,icon:L.divIcon({className:'',iconSize:[s,s],html:'<div role="img" aria-label="'+esc(desc)+'" class="marker '+(n>1?'cluster':'')+'" style="--c:'+color+'">'+(n>1?unique.length:'')+'</div>'})}).addTo(markers);
 if(n===1){
  let el=m.getElement().firstElementChild;el.classList.add('single');el.innerHTML=glyph(a[0].category,color,s)
  if(z>=16.5 && !taken.slice(0,-1).some(([x,y])=>Math.abs(x-p.x)<135&&Math.abs(y-p.y)<41)){
   const title=a[0].title;let label=document.createElement('span');label.className='zoomName';label.textContent=title.length>14?title.slice(0,14)+'…':title;el.appendChild(label);taken.push([p.x,p.y+23,Math.min(title.length,15)*13+16,26])
  }
 }
 const ev=unique.find(r=>badgeEvent(r))
 if(ev)m.getElement().insertAdjacentHTML('beforeend',flagFor(ev))
 if(n>1){
 let parts={},offset=0;for(let r of a)parts[tint(r)]=(parts[tint(r)]||0)+1;
 let stripes=Object.entries(parts).map(([c,count])=>{let start=offset;offset+=count/n*100;return c+' '+start+'% '+offset+'%'}).join(',');
 {let el=m.getElement().firstElementChild;el.style.background='radial-gradient(closest-side,#153b4b 75%,transparent 78%),conic-gradient('+stripes+')'}
 }
 m.on('click',()=>{if(unique.length===1)pick(unique[0],false);else if(map.getZoom()<17)showCluster(cl,unique);else spread(cl,unique)})
 }labelPlaces();if(survey)scheduleStatus()
}
function showCluster(cl,unique){reviewOnly=false;
 unique.sort((a,b)=>(a.lot||a.title).localeCompare(b.lot||b.title,'zh-HK',{numeric:true})||(a.part||'').localeCompare(b.part||'','zh-HK',{numeric:true})||(b.event||'').localeCompare(a.event||''))
 closeD();hide();group.hidden=false;group.scrollTop=0;
 group.innerHTML='<div class="row"><b>'+unique.length+' 項工程 · '+cl.rows.length+' 個位置</b><button class="close" aria-label="關閉附近清單" onclick="closeD()">×</button></div>'+(map.getZoom()<17?'<button class="jump">放大這一帶</button>':'')+unique.map(r=>'<button class="listitem" onclick="pick(data['+data.indexOf(r)+'],true)"><small>'+dot(r)+'　'+stageName(r)+'</small><strong>'+esc(r.title)+'</strong>'+(r.local?'<small>'+esc(r.local)+'</small>':'')+(r.category==='sale'?'<small>'+esc(r.event||r.asof)+' · '+esc(r.label)+'</small>':'')+'<div>'+tags(r)+'</div></button>').join('');
 if(group.querySelector('.jump'))group.querySelector('.jump').onclick=()=>{closeD();map.setView(L.latLngBounds(cl.locs).getCenter(),Math.min(18,map.getZoom()+2),{animate:false})}
}
function esc(v){return String(v??'').replace(/[&<>"']/g,a=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[a]))}
function dot(r){return glyph(r.category,tint(r))+cats[r.category][0]}
function closeD(){window.Rail?.close();window.Works?.dismiss();fan?.clearLayers();map.getContainer().classList.remove("selected");group.hidden=true;detail.hidden=true;hilite.clearLayers();focusId=null}
// Quick categories narrow the result list only. Map filters stay intact.
const quickGroups={
 '全部':()=>true,
 '房屋':r=>['ha','ho','de'].includes(r.category)||!!Env.housing(r),
 '交通':r=>['rd','rail','walk'].includes(r.category),
 '民生':r=>Object.keys(r.facilities||{}).length>0,
 '安老':r=>!!r.facilities?.['安老院舍'],
 '規劃':r=>!!r.case
}
let quickKey='全部'
function openSearch(){tab(1);$('results').scrollTop=0;q.focus();q.select()}
function setQuick(key){
 quickKey=key;limit=80;render();$('results').scrollTop=0
}
function hide(){$('side').classList.remove('open');q.blur()}
function tab(i,keep=false){if(!i&&!keep){if(window.deckReady&&!window.Deck)window.Deck=initDeck();window.Deck?.page(0)}if(!i||!$('side').classList.contains('open')||keep)quickKey='全部';
 if(!$('side').classList.contains('open'))$(i?'results':'form').scrollTop=0
 $('basePanel').hidden=true;if(!keep){reviewOnly=false;near=null;rail=false}mode=i;closeD();$('side').classList.add('open');render()}
function railOnly(){salesFilter.value='';q.value='';reviewOnly=false;rail=true;near=null;tab(1,true)}
let scopeMode='all',reviewOnly=false;
const ft=$('ft');
for(let name of [...new Set(data.flatMap(x=>Object.keys(x.facilities||{})))].sort((a,b)=>a.localeCompare(b,'zh-HK')))ft.add(new Option(name,name));
function choice(k){phase.value=phase.value===k?'active':k;render();if(mob())hide()}
function scope(m){$('timing').value='';$('consentType').value='';$('precision').value='';$('duration').value='regular';scopeMode=m;ft.value='';phase.value='active';q.value='';enabled=new Set(keys);tab(0)}
ft.onchange=()=>{closeD();render();if(mob())hide()};
function tags(r){return flagFor(r)+ (due(r)?'<span class="flag">'+due(r)+'</span>':'')+(r.application?.open?'<span class="flag openComment">意見期至 '+esc(r.application.deadline)+'</span>':'')+(r.application?.temp?'<span class="flag">臨時</span>':'')+(r.tags||[]).map(t=>'<span class="flag">'+esc(t)+'</span>').join('')}
function more(r){
 const linked=r.category==='mall'?data.filter(p=>r.links.includes(p.pid)):data.filter(p=>p.category==='mall'&&p.links.includes(r.pid));
 const msg=r.reason||'位置按所屬屋邨各點的平均值示意，並非商場入口。商場列於房委會興建中名單，現場進度及開業狀態仍需核實。';
 return (r.category==='mall'?'<div class="brief">'+esc(msg)+'</div>':'')+linked.map(x=>'<button class="related" onclick="pick(data['+data.indexOf(x)+'],true)"><b>›</b>'+(x.category==='mall'?'相關商場':'所屬屋邨')+' · '+esc(x.title)+(x.period?'（'+esc(x.period)+'）':'')+'</button>').join('')
}
const northGroup=L.layerGroup().addTo(map)
map.createPane('research');map.getPane('research').style.zIndex=365;map.getPane('research').style.pointerEvents='none'
const region=$('region'),north=$('north')
$('northControl').hidden=!meta.north.length
for(let [i,r] of meta.north.entries())region.add(new Option(r.title,String(i)))
// Older snapshots use a bare array. New standalone downloads carry credits.
function creditedItems(v){
 const rows=Array.isArray(v)?v:v?.items
 if(!Array.isArray(rows))throw Error('Missing data rows')
 return rows
}
function drawNorth(move=false){
 northGroup.clearLayers();region.hidden=$('northNote').hidden=!north.checked
 if(!north.checked)return
 if(!meta.north[0]?.geo){
  $('northNote').textContent='正在載入研究範圍…'
  asset('regions').then(v=>{
   const areas=creditedItems(v)
   if(!areas.length||areas.length!==meta.north.length||areas.some((a,i)=>!a?.geo||a.title!==meta.north[i].title))throw Error('Region mismatch')
   meta.north=areas;drawNorth(move)
  }).catch(()=>{north.checked=false;drawNorth();alertText('研究範圍暫時未能載入')})
  return
 }
 const list=region.value===''?meta.north:[meta.north[Number(region.value)]]
 const g=L.geoJSON(list.map(v=>v.geo),{pane:'research',interactive:false,style:{color:'#326056',fillColor:'#3fa981',fillOpacity:.16,weight:2,dashArray:'6 4'}}).addTo(northGroup)
 $('northNote').innerHTML=(list.length===1?esc(list[0].title)+' · 約 '+list[0].hectares+' 公頃':list.length+' 個研究範圍')+'<br>虛線代表研究範圍，並非施工界線或法定用途。<a target="_blank" rel="noopener" href="'+esc(list[0].url)+'">發展局 ↗</a>'
 if(move){closeD();map.fitBounds(g.getBounds(),{padding:[30,70],animate:false});if(mob())hide()}
}
north.onchange=()=>drawNorth(north.checked&&!mob())
region.onchange=()=>drawNorth(true)
function reset(){if(!window.Deck)window.Plan44?.clear();window.LandView?.clear();window.Rail?.reset();window.Deck?.reset();window.Works?.reset();Env.reset();resetPlus();$('timing').value='';if(typeof byStage!=='undefined'){byStage=false;$('kind').setAttribute('aria-pressed','true');$('stage').setAttribute('aria-pressed','false')}$('consentType').value='';north.checked=false;region.value='';drawNorth();clearArea();$('advanced').open=false;$('sites').checked=true;$('precision').value='';$('duration').value='regular';scopeMode='all';ft.value='';zone.value='';boundary();q.value='';phase.value='active';enabled=new Set(keys);tab(0);home()}
const siteLayer=L.layerGroup().addTo(map)
const ongoing=['consult','waiting','issued','ended','cancelled','unknown','pending','deferred','appeal','rezoning'],closed=['withdrawn','rejected','revoked']
function applyPhase(r){
 const a=r.application,k=phase.value,d=$('duration').value,v=$('precision').value
 if(v&&v!==r.accuracy)return false
 if(d==='regular'&&(a?.temp||a?.minor)&&!['all','closed'].includes(k))return false
 if(d==='temp'&&!a?.temp||d==='perm'&&(!a||a.temp))return false
 if(k==='all')return true
 if(k==='stale')return r.missing||r.phase==='stale'
 if(k==='closed')return closed.includes(r.phase)
 if(r.missing)return false
 if(k==='active')return !['done','stale',...closed].includes(r.phase)
 if(k==='ongoing')return ongoing.includes(r.phase)
 if(k==='consult')return !!a?.open
 return r.phase===k
}
const siteShapes=new WeakMap()
function showSites(){
 siteLayer.clearLayers()
 if(!$('sites').checked||map.getZoom()<13)return
 for(const r of normal56())if(r.site){
  if(!siteShapes.has(r.site))siteShapes.set(r.site,L.geoJSON(r.site).getBounds())
  if(!siteShapes.get(r.site).intersects(map.getBounds().pad(.12)))continue
  const layer=L.geoJSON(r.site,{renderer:projects,style:{color:tint(r),weight:2,fillOpacity:.18},bubblingMouseEvents:false})
  if(layer.getBounds().intersects(map.getBounds().pad(.12)))layer.on('click',()=>pick(r,false)).addTo(siteLayer)
 }
}
for(let id of ['duration','precision','sites','timing'])$(id).onchange=()=>{closeD();render();if(id==='precision'&&$('precision').value==='E')tab(1)}
function territoryPlan(r){
 return r.wide || r.category==='water' && (r.pid==='water-4b227777d4dd1fc61c6f884f'||/智管網|\bWIN\b/i.test(r.title))
}
function toggleExtent(btn){
 const r=data.find(v=>v.pid===focusId)
 if(!r||!territoryPlan(r))return
 const on=btn.getAttribute('aria-pressed')!=='true'
 hilite.clearLayers()
 if(on)L.geoJSON(r.site||r.g,{renderer:projects,interactive:false,style:{interactive:false,color:'#25718d',weight:1.5,dashArray:'5 6',opacity:.75,fill:false}}).addTo(hilite)
 btn.setAttribute('aria-pressed',String(on))
 btn.textContent=on?'隱藏計劃邊界':'顯示計劃邊界'
}
const salesFilter=$('consentType')
salesFilter.onchange=()=>{scopeMode='all';q.value='';phase.value='active';rail=reviewOnly=false;near=null;limit=80;closeD();render()}
function saleOK(r,k){
 if(k==='res'||k==='other')return r.phase==='waiting'&&r.use===(k==='res'?'住宅':'非住宅')
 return k==='history'||r.phase===k
}
function decisionsHTML(items){
 if(!items?.length)return ''
 return '<section class="history salePanel"><b>城規會季度核對</b>'+items.map(([sec,day,result,url,check])=>'<p><small>'+esc(day)+' · '+esc(sec)+' · '+esc(check)+'</small>'+esc(result)+'　<a target="_blank" rel="noopener" href="'+esc(url)+'">原表 ↗</a></p>').join('')+'<small>按申請編號列出各次決定，未直接改寫工程狀態。</small></section>'
}
function saleInfo(r){
 if(r.category!=='sale')return (r.crosscheck?'<div class="note">'+esc(r.crosscheck)+'</div>':'')+decisionsHTML(r.quarterly)
 const group=meta.sales.filter(x=>x.gid===r.gid&&x.pid!==r.pid).sort((a,b)=>(b.event||b.asof).localeCompare(a.event||a.asof))
 const link=(x,label)=>'<button onclick="pick(data['+x.idx+'],true)">'+esc(label)+' ›</button>'
 const amounts=Object.entries(r.amount).filter(([k,v])=>v!=null&&v>0).map(([k,v])=>k+' '+v.toLocaleString('zh-HK')+(k==='住宅'?' 伙':' 個單位')).join(' · ')
 let h='<section class="salePanel history"><b>'+esc(r.lot)+'</b><p>'+esc(amounts||'未有明確單位數字')+'</p>'
 if(r.part)h+='<p>發展期數　'+esc(r.part)+'</p>'
 if(r.event)h+='<p>決定日期　'+esc(r.event)+'</p>'
 if(r.eta)h+='<p>當時預計完成　'+esc(r.eta)+(r.eta<meta.checked.slice(0,10)?' · 日期已過，落成待核':'')+'</p>'
 h+='<small>來源更新日　'+esc(r.asof)+'</small><p>預售紀錄不代表工程進度或現時可售狀態。'+(r.use==='非住宅'?'商業單位未必是商場。':'')+'</p>'
 if(meta.sources[r.feed].status!=='ok')h+='<p>來源暫停更新，沿用上次紀錄。</p>'
 if(group.length)h+='<details><summary>同地段其他紀錄 · '+group.length+'</summary><small>各期及申請分開保留，單位數不累加。</small>'+group.map(x=>link(x,(x.event||x.asof)+' · '+x.title+' · '+x.use+' · '+stageName(x))).join('')+'</details>'
 if(r.candidates?.length)h+='<details><summary>屋宇署候選工程 · 未確認</summary>'+r.candidates.map(x=>{let b=data.find(v=>v.pid===x.pid);return b?link(b,b.title+' · 約 '+x.metres+' 米'+(x.units?' · 伙數相符':'')+(x.lot?' · 地段相符':'')):''}).join('')+'</details>'
 return h+'</section>'
}
const byId=new Map(data.map(v=>[v.pid,v]))
function currentHK(){return new Date(Date.now()+28800000).toISOString().slice(0,10)}
function due(r,today){
 const v=r.scheduleLog?.at(-1)
 if(!v?.end||r.missing||['done','closed','rejected','withdrawn','revoked','cancelled','ended','issued'].includes(r.phase))return ''
 const days=(Date.parse(v.end)-Date.parse(today||currentHK()))/86400000
 return days < -180?'優先覆核':days < -90?'進度待核實':days < 0?'等候更新':days<=90?'90 日內到期':''
}
function statusOf(v,today=currentHK()){
 if(v.status!=='ok')return v.ok?'沿用舊資料':'暫停接入'
 let date=v.period||v.changed?.slice(0,10)
 if(!date)return '資料期未明'
 if(date.length===7)date=new Date(Date.UTC(+date.slice(0,4),+date.slice(5),0)).toISOString().slice(0,10)
 const age=(Date.parse(today)-Date.parse(date))/86400000
 if(age>Math.max(v.days,v.schedule||0))return '時效待核'
 if(v.schedule&&age>v.schedule)return '等候更新'
 return '正常'
}
function passesTime(r){if(!Env.pass(r))return false;
 const v=$('timing').value
 if(!v)return true
 const line=r.scheduleLog||[],d=due(r)
 return v==='dated'?!!line.at(-1)?.end:v==='soon'?d==='90 日內到期':v==='past'?!!d&&d!=='90 日內到期':line.some(x=>x.change?.startsWith('預計日期'))
}
function evidence(r){
 const src=meta.sources[r.origin],line=r.scheduleLog||[],last=line.at(-1),state=due(r)
 const geometry=r.g.map(g=>g.type),loc=geometry.some(t=>t.includes('Polygon'))?'記錄範圍':geometry.some(t=>t.includes('Line'))?'記錄走線':geometry.includes('MultiPoint')||geometry.length>1?'多個代表位置':'代表點，非地界'
 const desc={A:'官方地界',B:loc,C:'多來源推定',D:'概約位置',E:'待定位'}
 const progress=PlanEntry.months(r)>=24?'最後階段尚待核實':r.missing?'來源缺項':src?.status==='fallback'?'沿用上次資料':state||(['stale','review','awaiting'].includes(r.phase)?'待核實':r.category==='sale'?'只反映預售事件':r.phase==='forecast'?'官方預測':r.application?.phase==='pending'?'申請階段':'按來源紀錄')
 let out='<section class="audit"><div><b>位置 · '+esc(desc[r.accuracy]||'待核實')+'</b><span>進度 · '+esc(progress)+'</span></div>'
 if(src)out+='<small>'+esc(names[r.origin]||r.publisher)+' · '+statusOf(src)+(src.period?' · '+esc(src.basis)+' '+esc(src.period):' · 未列統一資料期')+'</small>'
 if(last?.change||state)out+='<p>'+esc(last?.change||'')+(state?'　'+state:'')+' · 預計日期有別於實際完工日</p>'
 if(line.length>1)out+='<details><summary>預計完成日期紀錄（'+line.length+'）</summary>'+line.map(x=>'<p>'+esc(x.observed)+' 記錄　'+esc(x.value)+' '+esc(x.change)+'</p>').join('')+'</details>'
 out+=PlanEntry.ageNote(r)+District.proof(r)
 const refs=Object.entries(r.relations||{}).filter(([pid])=>byId.has(pid)&&r.category!=='sale'&&byId.get(pid).category!=='mall'&&r.category!=='mall')
 if(refs.length)out+='<details><summary>相關來源 · 未合併（'+refs.length+'）</summary>'+refs.map(([pid,[level,why]])=>'<button onclick="pick(data['+byId.get(pid).idx+'],true)">'+esc(byId.get(pid).title)+' ›<small>'+esc(level)+' · '+esc(why)+'</small></button>').join('')+'</details>'
 return out+'</section>'
}
const storeKey='hk-atlas.c5.preferences'
let ready=false,saveTimer
function keep(){
 if(!ready)return
 clearTimeout(saveTimer);saveTimer=setTimeout(saveNow,220)
}
function saveNow(){if(privateView)return;
 if(!ready)return
 const c=map.getCenter()
 try{localStorage.setItem(storeKey,JSON.stringify({enabled:[...enabled],byStage,center:[c.lat,c.lng],zoom:map.getZoom(),sites:$('sites').checked,north:north.checked,region:region.value,anchor,radiusM,edge}))}catch{}
}
function restore(){
 try{
 const v=JSON.parse(localStorage.getItem(storeKey))
 if(!v||!Array.isArray(v.enabled)||!Array.isArray(v.center)||!Number.isFinite(v.zoom)||v.zoom<8||v.zoom>20||!v.center.every(Number.isFinite))return
 enabled=new Set(v.enabled.filter(k=>keys.includes(k)))
 $('sites').checked=v.sites!==false;north.checked=!!v.north
 if([...region.options].some(x=>x.value===v.region))region.value=v.region
 drawNorth();if(!!v.edge!==edge)borderSwitch()
 if(Array.isArray(v.anchor)&&typeof v.anchor[0]==='string'&&v.anchor.slice(1,3).every(Number.isFinite)&&[0,...radii].includes(v.radiusM)){anchor=v.anchor;around(v.radiusM)}
 map.setView(v.center,v.zoom,{animate:false})
 colour(!!v.byStage)
 }catch{}
}
function defaults(){window.Deck?.clear();
 ready=false;clearTimeout(saveTimer);try{localStorage.removeItem(storeKey)}catch{}
 chooseBase("auto");reset();if(edge)borderSwitch();colour(false);if(mob())map.setView([22.36,114.123],10.25,{animate:false})
 ready=true
}

function eligible32(r,global=false,allFacilities=false){const sk=salesFilter.value;return relevant(r)&&passesTime(r)&&(sk?r.category==='sale'&&saleOK(r,sk):r.category!=='sale')&&(!territoryPlan(r)||(!zone.value&&!viewBox&&!radiusM))&&(scopeMode==='all'||(scopeMode==='planning'?r.case:r.facilities&&(allFacilities||Fac511.matches(r,ft.value))))&&(global||!zone.value||r.districts.includes(zone.value))&&(sk||applyPhase(r))}
let typing5=false
function render(){if(batch32)return;if($('side').classList.contains('open')&&!mode)window.Deck?.sync();
 keep()
 let term=norm(q.value),tokens=q.value.trim().split(/\s+/).map(norm).filter(Boolean);if(term==='tko'){term=norm('將軍澳');tokens=[term]}
 $('planTools').hidden=scopeMode!=='planning'
 ;[...document.querySelectorAll('.chips button')].forEach((btn,i)=>btn.setAttribute('aria-pressed',phase.value===['ongoing','consult','deferred'][i]))
 ft.hidden=scopeMode!=='amenity';$('facNote').hidden=ft.hidden;
 [...$('focus').children].forEach((b,i)=>{let on=scopeMode===['all','amenity','planning'][i];b.classList.toggle('pressed',on);b.setAttribute('aria-pressed',on)});
 const sk=salesFilter.value
 $('consentTools').hidden=true
 $('consentNote').hidden=!sk
 $('consentNote').textContent='按預售紀錄計算，包含不同期數及資助出售房屋。選回工程地圖即可退出。'
 phase.disabled=!!sk;for(const el of document.querySelectorAll('.chips button'))el.disabled=!!sk
 let rows=data.filter(r=>eligible32(r,false,true)&&(!radiusM&&!viewBox||(radiusM&&anchor&&!r.site?District.inside(r,anchor[1],anchor[2],radiusM):r.site?inArea(r.site):r.g.some(inArea))))
 window.Fac511?.pool(rows)
 if(scopeMode==='amenity'&&ft.value)rows=rows.filter(r=>Fac511.matches(r,ft.value))
 matches=rows.filter(r=>sk||enabled.has(r.category));shown=matches.filter(r=>r.g.length&&!territoryPlan(r));
 window.Fac511?.sync()
 if(!$('side').classList.contains('open')||mode)window.Land511?.sync()
 $('facNote').textContent=matches.length+' 項相關工程 · '+shown.length+' 項已定位。包括改建及擴建，點選項目可查看辨識依據。'
 $('planCount').textContent=matches.length+' 項 · '+matches.filter(r=>r.application?.open).length+' 項於快照日徵詢意見'
 let holds=matches.filter(r=>r.reason);
 $('alert').hidden=!holds.length;
 $('alert').innerHTML='<span>'+holds.length+' 項商場待核實，未上圖</span><button class="text" onclick="reviewOnly=true;rail=false;near=null;tab(1,true)">查閱 ›</button>';
 $('filter').classList.toggle('on',!mode);$('list').classList.toggle('on',!!mode);$('form').hidden=!!mode;$('results').hidden=!mode;
 $('layers').hidden=$('toggle').hidden=!!sk
 $('layers').innerHTML=keys.map(k=>'<button class="line" role="switch" aria-checked="'+enabled.has(k)+'" onclick="flip(\''+k+'\')">'+glyph(k,cats[k][1],22)+cats[k][0]+'<em>'+rows.filter(r=>r.category===k&&r.g.length&&!territoryPlan(r)).length+'</em><b></b></button>').join('');
 $('toggle').textContent=enabled.size===keys.length?'全部關閉':'全部開啟';

 $('key').hidden=!byStage;$('key').innerHTML=['consult','waiting','issued','ended','cancelled','unknown','pending','deferred','appeal','rezoning','awaiting','rejected','withdrawn','revoked','agreed','plan','granted','approved','consent','started','build','forecast','listed','done','stale'].filter(k=>shown.some(r=>phaseKey(r)===k)).map(k=>'<span><i class="dot" style="background:'+pal[k]+'"></i>'+stages[k]+'</span>').join('');if(!shown.length)$('key').hidden=true;
 $('foot').firstElementChild.innerHTML=byStage?'顏色代表發展階段，彩色環為點位比例。<br>虛線為規劃走線，數字為組內項目數。':'形狀及顏色代表工程類別。<br>道路虛線代表規劃，數字圓圈顯示組內項目數，多位置工程可跨組。';
 $('count').innerHTML=(sk?'預售紀錄':viewBox?'範圍內':radiusM?'附近項目':zone.value||'地圖項目')+'　<b>'+shown.length+'</b> 項 <button onclick="tab(1)">查看清單 ›</button><small class="stamp">'+day+(late?'　更新逾時':failed.length?'　部分沿用舊資料':'　資料快照')+'</small>';
 if(term&&!searchIndex)searchIndex=makeIndex()
 const variants32=tokens.map(District.terms)
 let a=reviewOnly?holds:near||matches.filter(r=>(!rail||r.category==='rail')&&(!term||variants32.every(v=>v.some(x=>searchIndex[r.idx].includes(x)))));if(!sk&&term&&scopeMode==='all'&&['active','all'].includes(phase.value)&&!near&&!rail&&!reviewOnly){
 a.push(...meta.sales.filter(r=>passesTime(r)&&(phase.value==='all'||r.phase==='waiting'||norm(r.title)===term||norm(r.lot)===term)&&(!zone.value||r.districts.includes(zone.value))&&(!(viewBox||radiusM)||r.g.some(inArea))&&variants32.every(v=>v.some(x=>searchIndex[r.idx].includes(x)))))
 }
 if(scopeMode==='planning')a.sort((x,y)=>Number(!!y.application?.open)-Number(!!x.application?.open)||(x.application?.deadline||'z').localeCompare(y.application?.deadline||'z'));if(term){const named=housingRows.get(housingPlaces.get(term)),rank=r=>r===named?3:norm(r.title)===term?2:+norm(r.title).startsWith(term);a.sort((r,s)=>rank(s)-rank(r))}
 if(radiusM&&anchor&&!term&&!near){let ds=new Map(a.map(r=>[r,distance(r,anchor[1],anchor[2])]));a.sort((x,y)=>ds.get(x)-ds.get(y))}
 const quick=$('quick')
 quick.hidden=!mode||!!sk||!!near||rail||reviewOnly
 if(!quick.hidden){
  quick.innerHTML=Object.keys(quickGroups).map(k=>'<button aria-pressed="'+(k===quickKey)+'">'+k+'</button>').join('')
  quick.onclick=e=>{if(e.target.tagName==='BUTTON'){q.blur();setQuick(e.target.textContent)}}
  a=a.filter(quickGroups[quickKey])
 }
 $('showAtlas').textContent='完成 · 查看地圖'
 $('showAtlas').hidden=!!mode
 $('findAtlas').querySelector('span').textContent=q.value.trim()||'搜尋地點或發展項目'
 if(mode)$('results').innerHTML=placeList(term,a)+'<div class="row"><h3>'+(reviewOnly?'商場待核實':near?'重疊位置':rail?'鐵路待定位':term?'主要發展清單':'符合篩選')+' · '+a.length+'</h3><button class="text" onclick="reset()">重設篩選</button></div>'+(a.length?a.slice(0,limit).map(r=>'<button class="listitem" onclick="pick(data['+data.indexOf(r)+'],true)"><small>'+dot(r)+'　'+(territoryPlan(r)?'大型計劃 · ':'' )+(r.g.length||r.reason?stageName(r):'待定位')+'</small><strong>'+esc(r.title)+'</strong>'+(r.local?'<small>'+esc(r.local)+'</small>':'')+(r.category==='sale'?'<small>'+esc(r.event||r.asof)+' · '+esc(r.label)+'</small>':'')+'<div>'+tags(r)+'</div></button>').join(''):'<p>主要清單未有相符發展，規劃申請及歷史紀錄另列。</p>');
 if(term&&!sk&&!zone.value&&!radiusM&&!viewBox&&scopeMode!=='amenity'){const num=Object.keys(meta.decisions).find(x=>norm(x)===term);if(num)$('results').insertAdjacentHTML('afterbegin','<div id="quarterBox">'+esc(num)+decisionsHTML(meta.decisions[num])+'</div>')}
 if(mode&&a.length>limit)$('results').insertAdjacentHTML('beforeend','<button class="related" onclick="limit+=100;render()">顯示更多項目 ↓</button>');
 if(term&&!a.length&&!sk&&phase.value!=='all')$('results').insertAdjacentHTML('beforeend','<button class="related" onclick="phase.value=\'all\';render()">搜尋所有階段及歷史紀錄</button>');
 if(!typing5){
 lines.clearLayers();for(let r of normal56())if(r.category==='water')L.geoJSON(r.g,{renderer:projects,style:{color:tint(r),weight:2,fillOpacity:.12,dashArray:'4 3'},bubblingMouseEvents:false}).on('click',()=>pick(r,false)).addTo(lines)
 for(let r of normal56())if(r.category==='rd')L.geoJSON(r.g,{renderer:projects,style:{renderer:projects,color:tint(r),weight:5,dashArray:r.phase==='plan'?'9 6':null},bubblingMouseEvents:false}).on('click',()=>pick(r,false)).addTo(lines);paint();Env.update();window.Works?.update()
 }
 if(window.railEntry)railEntry.render(term)
 District.results(term,a);PlanEntry.search(term)
 if(window.Works?.enabled()&&(radiusM||viewBox)){
  const btn=document.createElement('button');btn.className='related';btn.id='localWorks'
  btn.textContent=$('worksList').textContent;btn.onclick=()=>Works.list();$('results').prepend(btn)
 }
}
function flip(k){window.Future56?.mix();enabled.has(k)?enabled.delete(k):enabled.add(k);closeD();render();$('layers').children[keys.indexOf(k)].focus()}
$('toggle').onclick=()=>{enabled=enabled.size===keys.length?new Set():new Set(keys);closeD();render()};
q.oninput=()=>{placeLimit=4;limit=80;typing5=mode===1&&!rail&&!reviewOnly&&!near;try{tab(1)}finally{typing5=false}$('results').scrollTop=0};q.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing){const top=$('results').querySelector('.railSearch button,.placeItem,.listitem,.drow');if(top){e.preventDefault();top.click()}}};phase.onchange=()=>{closeD();render()};
function extraInfo(r){
 if(territoryPlan(r))return ''
 const note=r.nameNotice
 if(note&&r.origin==='ha'&&/^https:\/\/www\.hkhs\.com\/tc\/media\/press_release_detail\/id\/\d+$/.test(note.url))
  return '<div class="note"><b>'+esc(note.english)+'</b><br>'+esc(note.address)+'（臨時門牌，待確認）<br>建屋預測原名　'+esc(note.sourceTitle)+'<br><a href="'+esc(note.url)+'" target="_blank" rel="noopener">房協公布 · '+esc(note.date)+' ↗</a></div>'
 const space=r.openSpace
 if(space)return '<div class="note spaceNote"><b>'+ (space.usage==='ANCILLARY'?'規劃附屬休憩用地':'規劃公眾休憩用地')+'</b><br>按地盤名稱、預計年度及位置配對。標記為地盤中心，未確認開放安排。<br>資料日期 '+esc(space.asof)+' · <a href="'+esc(space.url)+'" target="_blank" rel="noopener">房委會 ↗</a></div>'
 if(r.category==='walk')return '<div class="note">同一工程涉及 '+r.g[0].coordinates.length+' 個位置。位置數目不等於工程數目。</div>'
 if(r.category==='water')return '<div class="note">顯示計劃涉及的範圍，實際工地可能只佔部分地區。</div>'
 return ''
}
function pick(r,zoom){window.Works?.dismiss();remember(q.value);detail.classList.remove('expanded');
 hide();closeD();focusId=r.pid;map.getContainer().classList.add('selected');
 let n=r.g.reduce((s,g)=>s+(g.type==='MultiPoint'?g.coordinates.length:1),0),type=territoryPlan(r)?'大型計劃範圍':r.category==='sale'?'官方預售位置':r.category==='water'?'官方工程範圍':r.category==='mall'?(n?'屋邨概約位置':'未上圖'):!n?'待核實走線':r.category==='rd'?'官方工程走線':'代表位置 · '+n+' 處';
 function stat(k,v){return '<div class="row"><small>'+k+'</small><b>'+esc(v)+'</b></div>'}
 detail.innerHTML='<div class="row"><b>'+dot(r)+'</b><button class="close" aria-label="關閉詳情" onclick="closeD()">×</button></div><h2>'+esc(r.title)+'</h2><span class="pill">'+stageName(r)+'</span>'+(territoryPlan(r)?'<div class="note">大型計劃範圍，不代表個別工地。<br><button id="winExtent" class="text" aria-pressed="false" onclick="toggleExtent(this)">顯示計劃邊界</button></div>':'')+'<p>'+esc(r.label)+'</p>'+tags(r)+evidence(r)+(r.missing?'<div class="brief">最新來源未見此項，沿用歷史資料。</div>':'')+saleInfo(r)+extraInfo(r)+proof(r)+planDetails(r)+timeline(r)+stat('位置資料',r.site?'A · 官方申請範圍':r.g.length?r.accuracy+' · '+type:'E · 待定位')+(r.start?stat('預計動工年度',r.start):'')+(r.shops?stat('商舖數目',r.shops+' 間'):'')+(r.area?stat('約可出租面積',Number(r.area).toLocaleString('en-US')+' 平方米'):'')+(r.schedule?.length?stat('預計啟用',r.schedule.join('、')):'')+(r.districts.length?stat('位置所涉行政區',r.districts.join('、')):'')+(r.period?stat(r.category==='de'?'預計可供地年度':'預計落成年度',r.period):'')+(r.flats!=null?stat('預計單位（約）',Number(r.flats).toLocaleString('en-US')+' 伙'):'')+more(r)+stat('來源',r.publisher)+'<p><a href="'+esc(r.url)+'" target="_blank" rel="noopener">查閱官方資料 ↗</a></p><small>'+day+' 快照　·　'+(n?(r.category==='water'?'範圍供參考':r.category==='rd'?'走線不代表工程地界':'代表點不等同地盤範圍'):r.reason?'待核實':'未繪製推算走線')+'</small>';detail.hidden=false;detail.scrollTop=0;detailPlus(r);Env.related(r)
 if(n&&!territoryPlan(r)){let g=L.geoJSON(r.site&&$('sites').checked?r.site:r.g,{renderer:projects,interactive:false,style:{renderer:projects,color:tint(r),weight:5,fillOpacity:.09},pointToLayer:(f,ll)=>L.circleMarker(ll,{renderer:projects,radius:18,color:'#102f40',weight:3,fillColor:tint(r),fillOpacity:.10,interactive:false})}).addTo(hilite);
 for(const pt of g.getLayers())if(pt.getLatLng)L.circleMarker(pt.getLatLng(),{renderer:projects,radius:15,color:'#fff',weight:3,fill:false,interactive:false}).addTo(hilite)
 let box=g.getBounds(),pad=mob()?[10,Math.min(detail.offsetHeight,map.getSize().y*.6)]:[detail.offsetWidth+95,28];
 if(zoom||!map.getBounds().contains(box))map.fitBounds(box,{paddingTopLeft:[30,60],paddingBottomRight:pad,maxZoom:17,animate:false});
 else map.panInside(box.getCenter(),{paddingTopLeft:[25,65],paddingBottomRight:pad,animate:false})
 }}
beginPlus()

map.on('moveend',()=>{
 // Leaflet moves the panes with the map. Retain padded geometry for small
 // pans, but never reuse it across a zoom, missed download or coverage gap.
 if(paintedRoads?.zoom===map.getZoom() && paintedRoads.bounds.contains(map.getBounds()) &&
    roadKey!=='failed' && !roadLoads.size && (streetLoad||roadKey))return
 roads();paint()
});map.on('dragstart',()=>{group.hidden=true});if(!batch32)roads();map.on('click',()=>{hide();closeD()});document.onkeydown=e=>{if(e.key==='Escape'&&!document.querySelector('dialog[open]')){hide();closeD();$('findAtlas').focus()}};render();
map.on('moveend',updateBase);if(!batch32)updateBase();ready=true;map.on('moveend',keep);document.addEventListener('change',keep);$('borders').addEventListener('click',keep);window.addEventListener('pagehide',saveNow)
finishPlus().catch(e=>{console.error(e);fail()})
let worksInit
function ensureWorks(){
 if(!worksInit)worksInit=new Promise((resolve,reject)=>{
  const tag=document.createElement('script')
  tag.src=rootURL+'works.js?v='+assets.works
  tag.onload=()=>window.Works?resolve(window.Works):reject(Error())
  tag.onerror=reject
  document.body.appendChild(tag)
 }).catch(()=>{worksInit=null;alertText('道路功能暫未載入，請重試')})
 return worksInit
}
$('roadPanel').addEventListener('toggle',()=>{if($('roadPanel').open)ensureWorks()})
$('closureList').onclick=async()=> (await ensureWorks())?.notices()
$('worksWatch').onclick=async()=> (await ensureWorks())?.watch()
$('worksView').onclick=()=>{hide();closeD()}
$('worksList').onclick=async()=> (await ensureWorks())?.list()

if(!navigator.onLine){chooseBase('simple');alertText('離線快照 · 部分圖層需要網絡')}
