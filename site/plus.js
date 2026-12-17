const toCN=OpenCC.Converter({from:'hk',to:'cn'})
const E={new:'新收錄',start:'確認動工',progress:'進度更新',update:'資料更新',date:'日期更新',delay:'延期',early:'預計提早',facility:'新增設施',done:'已完成',withdrawn:'撤回或擱置',missing:'待核實',rename:'名稱修訂'}
const icons={new:'NEW',start:'▶',delay:'!',early:'↑↑',done:'✓',facility:'＋',missing:'?',withdrawn:'−'}
const radii=[250,500,1000,2000,3000,5000,10000]
const fmt=n=>n>=1000?n/1000+' km':n+' m'
const opt=(v,t,sel='')=>'<option value="'+esc(v)+'" '+(String(v)===String(sel)?'selected':'')+'>'+esc(t)+'</option>'
const atKey='hkUrbanAtlas22'
let model={stars:{},areas:[],recent:[],seen:''},db,lastVisit='',idx,eventsBy,fan,onlyStars=false,watchFilter=null,pref='auto',pop,savedChoices=[],sharedUrl='',lookupGroups=[],geoIndex=[],toastTimer
const validPoint=(y,x)=>Number.isFinite(y)&&Number.isFinite(x)&&y>=21.8&&y<=22.9&&x>=113.4&&x<=114.9
function alertText(s){$('notice').textContent=s;$('notice').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('notice').hidden=true,3300)}
function safeModel(x){
 if(!x||!x.stars||!Array.isArray(x.areas)||!Array.isArray(x.recent)||x.areas.length>100||Object.keys(x.stars).length>5000)throw Error()
 let clean={stars:{},areas:[],recent:[],seen:''}
 const str=(v,n)=>{if(typeof v!=='string'||v.length>n)throw Error();return v}
 for(let [k,v] of Object.entries(x.stars)){
  if(!/^p-[a-f0-9]{24}$/.test(k))throw Error()
  clean.stars[k]={group:str(v.group,60),note:str(v.note,2000),title:str(v.title,600)}
 }
 for(let a of x.areas){
  if(!validPoint(a.y,a.x)||!radii.includes(a.r)||!Array.isArray(a.types)||!a.types.every(k=>keys.includes(k)))throw Error()
  clean.areas.push({name:str(a.name,100),y:a.y,x:a.x,r:a.r,types:a.types,facility:str(a.facility,60),phase:str(a.phase,30),kind:str(a.kind,30)})
 }
 clean.recent=x.recent.slice(0,8).map(v=>str(v,150))
 clean.seen=typeof x.seen==='string'?x.seen.slice(0,40):''
 clean.read=Object.fromEntries(Object.entries(x.read||{}).filter(([k,v])=>/^p-[a-f0-9]{24}$/.test(k)&&typeof v==='string'&&v<=meta.checked));return clean
}
async function loadLocal(){
 try{
  const x=await new Promise((ok,no)=>{
   const rq=indexedDB.open(atKey,1)
   rq.onupgradeneeded=()=>rq.result.createObjectStore('user')
   rq.onerror=no;rq.onblocked=no
   rq.onsuccess=()=>{db=rq.result;const q=db.transaction('user').objectStore('user').get('prefs');q.onsuccess=()=>ok(q.result);q.onerror=no}
  })
  if(x)model=safeModel(x)
 }catch{alertText('本機儲存未能啟用，請匯出備份。')}
 lastVisit=model.seen||journal.baseline;model.seen=lastVisit;model.read||={};persist()
}
function persist(){
 try{const tx=db.transaction('user','readwrite');tx.objectStore('user').put(model,'prefs');tx.onabort=()=>alertText('未能儲存，請匯出備份。')}catch{alertText('暫時只在本頁保留設定')}
}
function remember(t){
 t=t.trim().slice(0,150);if(!t)return
 model.recent=[t,...model.recent.filter(v=>v!==t)].slice(0,8);persist()
}
function panel(title,content){
 pop.innerHTML='<header><strong>'+esc(title)+'</strong><button aria-label="關閉" onclick="pop.close()">×</button></header><section>'+content+'</section>'
 if(!pop.open)pop.showModal()
 pop.scrollTop=0
}
function kindOptions(v){return opt('','全部變更')+Object.entries(E).map(([k,t])=>opt(k,t,v)).join('')}
function withinDate(ev){
 const p=$('days').value,t=ev[0].slice(0,10)
 if(p==='last')return ev[0]>(model.read?.[ev[1]]||lastVisit)
 if(p==='range')return (!$('from').value||t>=$('from').value)&&(!$('to').value||t<=$('to').value)
 return !p||Date.parse(currentHK())-Date.parse(t)<Number(p)*86400000
}
function eventsFor(r){return eventsBy.get(r.pid)||[]}
function relevant(r){
 if(onlyStars&&!model.stars[r.pid])return false
 if(watchFilter&&!watchMatch(watchFilter,r))return false
 return !($('days').value||$('eventType').value)||eventsFor(r).some(e=>withinDate(e)&&(!$('eventType').value||$('eventType').value===e[2]))
}
function badgeEvent(r){
 const k=$('eventType').value
 return eventsFor(r).find(e=>(k?k===e[2]:e[2]!=='rename')&&($('days').value?withinDate(e):Date.parse(currentHK())-Date.parse(e[0].slice(0,10))<30*86400000))
}
function changeFilter(){
 $('dates').hidden=$('days').value!=='range'
 if(['done','withdrawn','missing'].includes($('eventType').value))phase.value=$('eventType').value==='missing'?'stale':$('eventType').value
 else if(['done','withdrawn','stale'].includes(phase.value))phase.value='active'
 closeD();render()
}
function resetPlus(){
 onlyStars=false;watchFilter=null
 for(let k of ['days','eventType','from','to'])$(k).value=''
 $('dates').hidden=true
}
// Cubic local fit to EPSG:2326, for neighbourhood distance only.
function grid04(a,b){
 const x=a-114,y=b-22.4,X=x*x,Y=y*y
 return [102970.47939*x+130.24939*y-2.00236*X-736.56324*x*y+2.79068*Y+3.73184*X*x+.01774*X*y-15.63651*x*Y-.00131*Y*y,
 -121.11253*x+110736.16525*y+342.44532*X-4.30685*x*y+6.80256*Y-.0055*X*x+12.04171*X*y+.01567*x*Y+.08049*Y*y]
}
function distance(r,y,x){
 const [u,v]=grid04(x,y),zero=L.point(0,0)
 const at=([a,b])=>{const [i,j]=grid04(a,b);return L.point(i-u,j-v)}
 function line(c){
  let d=Infinity
  for(let i=1;i<c.length;i++)d=Math.min(d,L.LineUtil.pointToSegmentDistance(zero,at(c[i-1]),at(c[i])))
  return d
 }
 function inside(c){
  let yes=false
  for(let i=0,j=c.length-1;i<c.length;j=i++){
   const [a,b]=c[i],[u,v]=c[j]
   if((b>y)!==(v>y)&&x<(u-a)*(y-b)/(v-b)+a)yes=!yes
  }return yes
 }
 const poly=c=>inside(c[0])&&!c.slice(1).some(inside)?0:Math.min(...c.map(line))
 const point=([a,b])=>zero.distanceTo(at([a,b]))
 return Math.min(...r.g.map(({type:t,coordinates:c})=>t==='Point'?point(c):t==='MultiPoint'?Math.min(...c.map(point)):t==='Polygon'?poly(c):t==='MultiPolygon'?Math.min(...c.map(poly)):t==='LineString'?line(c):Math.min(...c.map(line))))
}
function watchMatch(a,r){
 return a.types.includes(r.category)&&(!a.phase||a.phase===r.phase)&&(!a.facility||Fac511.matches(r,a.facility))&&distance(r,a.y,a.x)<=a.r
}
function newFor(a,r){return eventsFor(r).filter(e=>e[0]>(model.read?.[r.pid]||lastVisit)&&(!a.kind?e[2]!=='rename':e[2]===a.kind))}
function editArea(i=-1){
 if(i<0&&privateView&&!confirm('關注會將所選座標儲存在此裝置和匯出備份，繼續？'))return
 let c=map.getCenter(),a=model.areas[i]||{name:anchor?.[0]||'目前地圖中心',y:anchor?.[1]??c.lat,x:anchor?.[2]??c.lng,r:radiusM||1000,types:[...enabled],facility:ft.value,phase:phase.value==='active'?'':phase.value,kind:''}
 panel('關注地區',`<form id="watchForm"><label>名稱<input required maxlength="100" id="wName" value="${esc(a.name)}"></label><small>${a.y.toFixed(5)} · ${a.x.toFixed(5)}　直線距離</small>
 <label>半徑<select id="wR">${radii.map(n=>opt(n,fmt(n),a.r)).join('')}</select></label>
 <label>民生設施<select id="wF">${[...ft.options].filter(o=>!o.hidden||o.value===a.facility).map(o=>opt(o.value,o.text,a.facility)).join('')}</select></label>
 <label>階段<select id="wP">${opt('','全部階段')+[...phase.options].filter(o=>!['active','all'].includes(o.value)).map(o=>opt(o.value,o.text,a.phase)).join('')}</select></label>
 <label>提示類別<select id="wK">${kindOptions(a.kind)}</select></label>
 <fieldset><legend>工程類別</legend>${keys.map(k=>'<label><input type="checkbox" value="'+k+'" '+(a.types.includes(k)?'checked':'')+'>'+cats[k][0]+'</label>').join('')}</fieldset>
 <button class="primary">儲存關注地區</button></form>`)
 $('watchForm').onsubmit=e=>{
  e.preventDefault();const types=[...pop.querySelectorAll(':checked')].filter(el=>el.tagName==='INPUT').map(el=>el.value)
  if(!types.length||!$('wName').value.trim()){alert('請輸入名稱並選擇最少一個類別');return}
  if(i<0&&model.areas.length>=100){alert('最多可關注 100 個範圍');return}
  model.areas[i<0?model.areas.length:i]={...a,name:$('wName').value.trim(),r:+$('wR').value,types,phase:$('wP').value,kind:$('wK').value,facility:$('wF').value}
  persist();library();Env.alerts()
 }
}
function goArea(i,news=false){
 const a=model.areas[i];pop.close();reset();hide()
 anchor=[a.name,a.y,a.x,'關注地區',''];enabled=new Set(a.types);phase.value=a.phase||'active'
 if(a.facility){scopeMode='amenity';ft.value=a.facility}
 if(news){$('days').value='last';$('eventType').value=a.kind;if(!a.phase)phase.value='all'}
 around(a.r)
}
function star(r){
 const s=model.stars[r.pid]||{group:'',note:''}
 panel('我的收藏',`<h3>${esc(r.title)}</h3><label>分類<input id="folder" maxlength="60" list="folders" placeholder="例如　交通配套" value="${esc(s.group)}"></label><datalist id="folders">${[...new Set(Object.values(model.stars).map(a=>a.group))].map(v=>opt(v,v)).join('')}</datalist><label>私人備註<textarea id="memo" rows="4" maxlength="2000">${esc(s.note)}</textarea></label><button id="saveStar" class="primary">儲存收藏</button>${model.stars[r.pid]?'<button id="unstar">取消收藏</button>':''}`)
 const save=v=>{if(v)model.stars[r.pid]=v;else delete model.stars[r.pid];persist();pop.close();if($('starBtn'))$('starBtn').textContent=v?'★ 已收藏':'☆ 收藏';render();alertText(v?'已儲存在本機':'已取消收藏')}
 $('saveStar').onclick=()=>save({title:r.title,group:$('folder').value.trim(),note:$('memo').value})
 if($('unstar'))$('unstar').onclick=()=>save(null)
}
function library(){
 let stars=Object.entries(model.stars).sort((a,b)=>a[1].group.localeCompare(b[1].group))
 panel('我的關注','<button class="entry41" id="saved5" onclick="PlanEntry.go(&quot;saved&quot;)">規劃關注 · '+Object.keys(PlanEntry.follows()).length+' 宗　›</button><button onclick="railEntry.go(&quot;saved&quot;)">鐵路收藏</button><button onclick="window.Deck??=initDeck();ensureWorks().then(w=>w?.saved())">道路收藏</button><button onclick="Env.saved()">環境收藏</button><button onclick="readAll()">全部標記為已讀</button>歸入已讀後仍可按日期查閱。<div class="row"><h3>關注地區</h3><button onclick="editArea()">＋ 加入位置</button></div>'+
 (model.areas.map((a,i)=>{
 const rs=data.filter(r=>watchMatch(a,r)),news=rs.filter(r=>newFor(a,r).length),fresh=news.filter(r=>newFor(a,r).some(e=>e[2]==='new')).length
 return `<article><b>${esc(a.name)} · ${fmt(a.r)}</b><p>${rs.length} 項紀錄　新收錄 ${fresh}　變更 ${news.length-fresh}</p><button onclick="goArea(${i})">查看地圖</button>${news.length?'<button onclick="goArea('+i+',true)">查看動態</button>':''}<button onclick="editArea(${i})">編輯</button><button onclick="if(confirm('移除此範圍？')){model.areas.splice(${i},1);persist();library();Env.alerts()}">移除</button></article>`
 }).join('')||'<p>搜尋屋苑後，按「關注」設定範圍。未定位時採用目前地圖中心。</p>')+
 '<div class="row"><h3>收藏工程 · '+stars.length+'</h3><button onclick="pop.close();reset();onlyStars=true;phase.value=\'all\';tab(1)">只看收藏</button></div>'+
 (stars.map(([id,v])=>{const r=idx.get(id);return '<article><small>'+esc(v.group||'未分類')+(r&&newFor({},r).length?' · 有更新':'')+'</small><br><b>'+esc(r?.title||v.title)+'</b><p>'+esc(v.note)+'</p>'+(r?'<button onclick="openProject('+r.idx+')">'+stageName(r)+' ›</button><button onclick="star(data['+r.idx+'])">編輯</button>':'暫無資料')+'</article>'}).join('')||'<p>打開工程詳情，按 ☆ 收藏。</p>')+'<small>提示按上次瀏覽至今計算。資料只存在本機，可在「更多」匯出。</small>')
 if(Object.keys(PlanEntry.follows()).length)PlanEntry.go('updates',$('saved5'))
}
function openProject(i){pop.close();reset();hide();if(['done','stale','withdrawn'].includes(data[i].phase))phase.value='all';render();pick(data[i],true)}
// The general map shares layer state, not permit objects, free text or favourites.
function workLink59(a){
 if(!Array.isArray(a)||a.length!==5)throw Error()
 const [flags,mask,time,from,to]=a
 const date=d=>d===''||(typeof d==='string'&&/^\d{4}-\d\d-\d\d$/.test(d)&&
  Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d)
 if(![0,1,2,3].includes(flags)||!Number.isSafeInteger(mask)||mask<0||mask>=2**19||(!(flags&1)&&mask)||
    !Array.from($('xpTime').options).some(o=>o.value===time)||
    (time==='custom'?(!date(from)||!date(to)||(from&&to&&from>to)):(from!==''||to!=='')))throw Error()
 return {xpOn:!!(flags&1),tdOn:!!(flags&2),mask,time,from,to}
}
function share(kind='map',id=''){
 if(privateView&&kind!=='project'&&!confirm('此連結會包含地圖位置或定位座標。確定分享？'))return
 const c=map.getCenter(),a=anchor&&[anchor[3]==='關注地區'?'自訂位置':anchor[0].slice(0,100),anchor[1],anchor[2],anchor[3],'']
 let v=kind==='project'?{id}:kind==='point'?{a}:{a,z:map.getZoom(),c:[+c.lat.toFixed(6),+c.lng.toFixed(6)],r:radiusM,l:[...enabled],d:zone.value,p:phase.value,f:scopeMode==='amenity'?ft.value:null,b:modeMap,e:edge,s:byStage,n:north.checked?region.value:null,t:$('days').value,k:$('eventType').value,u:$('from').value,w:$('to').value,v:viewBox?[viewBox.getSouthWest(),viewBox.getNorthEast()].map(p=>[p.lat,p.lng]):null}
 if(kind==='map'){
  const {xpOn,tdOn,mask,time,from,to}=Work59.snapshot()
  v.w59=[Number(xpOn)+2*Number(tdOn),mask,time,time==='custom'?from:'',time==='custom'?to:'']
  try{workLink59(v.w59)}catch{alertText('請檢查道路工程日期，結束日不可早於開始日。');return}
  if(window.Future56?.mask())v.f56=Future56.mask()
  if(window.Land511?.mask())v.l511=Land511.mask()
  v.env=Env.shareFilters()
  if(!privateView&&q.value.trim()&&q.value.length<=64&&confirm('分享連結包括搜尋字詞「'+q.value+'」？'))v.query=q.value
 }
 if(v.t==='last'){v.t='range';v.u=lastVisit.slice(0,10);v.w=currentHK()}
 sharedUrl=location.href.split('#')[0]+'#atlas='+btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(v)))).replaceAll('+','-').replaceAll('/','_')
 const desc=kind==='project'?idx.get(id).title:kind==='point'?a[0]:(a?a[0]+' · '+(v.r?fmt(v.r):'不限距離'):'地圖中心 '+v.c.join(', '))+'　包含地圖視野、圖層及篩選條件。'
 panel('分享'+({map:'地圖',point:'地點',project:'工程'})[kind],'<p>'+esc(desc)+'</p><small>連結不含收藏清單、搜尋紀錄或私人備註。位置名稱及座標會隨連結分享。未讀篩選按日期分享，不含個人已讀狀態。</small><input id="linkText" readonly aria-label="分享連結"><div class="actions"><button class="primary" id="copyBtn">複製連結</button>'+(navigator.share?'<button id="sendBtn">系統分享</button>':'')+'<a target="_blank" rel="noopener noreferrer" href="https://wa.me/?text='+encodeURIComponent(sharedUrl)+'">WhatsApp</a></div><div id="qr"></div>')
 if(kind==='map'){
  pop.querySelector('section').insertAdjacentHTML('afterbegin','<button class="entry41" id="make41">一圖分享 · 發展及工程　›</button>')
  $('make41').onclick=()=>District.poster(shown,'目前地圖篩選')
 }
 $('linkText').value=sharedUrl
 $('copyBtn').onclick=async()=>{try{await navigator.clipboard.writeText(sharedUrl);$('copyBtn').textContent='已複製'}catch{$('linkText').select();$('copyBtn').textContent='請複製已選文字'}}
 if($('sendBtn'))$('sendBtn').onclick=()=>navigator.share({title:'HK Urban Atlas',url:sharedUrl}).catch(()=>{})
 const code=qrcode(0,'M');code.addData(sharedUrl);code.make();$('qr').innerHTML=code.createSvgTag(4,16)
}
function readLink(){
 if(location.hash.startsWith('#case56=')){PlanEntry.go('case56',location.hash);return true}
 if(!location.hash.startsWith('#atlas='))return false
 try{
  let h=location.hash.slice(7);if(h.length>4000)throw Error()
  let v=JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(h.replaceAll('-','+').replaceAll('_','/')),c=>c.charCodeAt(0))))
  if(v.w59!==undefined&&(!v.c||v.id||v.s55!==undefined))throw Error()
  if(v.l511!==undefined&&(!v.c||v.id||v.s55!==undefined||!window.Land511?.valid(v.l511)))throw Error()
  if(v.c&&v.f!=null&&(typeof v.f!=='string'||![...ft.options].some(o=>o.value===v.f)))throw Error()
  const works=v.w59===undefined?null:workLink59(v.w59)
  if(v.id&&!v.s55){let r=idx.get(v.id);if(!r)throw Error();openProject(r.idx);return true}
  const point=a=>Array.isArray(a)&&a.length===2&&validPoint(...a)
  if(v.a&&(!Array.isArray(v.a)||typeof v.a[0]!=='string'||v.a[0].length>100||!validPoint(v.a[1],v.a[2])))throw Error()
  if(!v.a&&!point(v.c))throw Error()
  if(v.c&&(!point(v.c)||!Array.isArray(v.l)||!Number.isFinite(v.z)||v.z<8||v.z>20))throw Error()
  const post=v.s55!==undefined?Share55.decode(v):null
  const batch=!!v.c&&!v.a;batch32=batch
  window.restoringLink59=true
  try{reset();hide()}finally{batch32=false;window.restoringLink59=false}
  window.Land511?.set(post?.o?.layer511||v.l511||0)
  if(post){
   const hash=location.hash
   anchor=[v.a[0],v.a[1],v.a[2],post.kind,'']
   if(post.dev||Object.keys(post.mapFilters).length)Share55.apply(post.mapFilters)
   around(v.r)
   const current=anchor
   setTimeout(()=>{
    if(location.hash===hash&&anchor===current&&radiusM===v.r)District.reopen(post)
   },0)
   return true
  }
  if(v.a){anchor=[v.a[0],v.a[1],v.a[2],['行政區','地名','屋苑／地標','建築','屋苑'].includes(v.a[3])?v.a[3]:'分享位置',''];around(radii.includes(v.r)?v.r:0)}
  if(v.c){
   if(['simple','auto','survey','vector','hybrid'].includes(v.b)){modeMap=v.b;detachSurvey();roads()}
   enabled=new Set(v.l.filter(k=>keys.includes(k)));zone.value=Object.hasOwn(base.zones,v.d)?v.d:''
   phase.value=v.p;if(!phase.value)phase.value='active'
   scopeMode=v.f===null?'all':'amenity';ft.value=v.f||''
   edge=!!v.e;$('borders').setAttribute('aria-pressed',edge);boundary()
   north.checked=v.n!==null;region.value=v.n||'';if(region.selectedIndex<0)region.value='';drawNorth()
   for(const [k,val] of Object.entries({days:v.t,eventType:v.k,from:v.u,to:v.w}))$(k).value=val||''
   $('dates').hidden=v.t!=='range'
   if(Array.isArray(v.v)&&v.v.length===2&&v.v.every(point))viewBox=L.latLngBounds(v.v)
   if(v.env)Env.applyFilters(v.env);if(typeof v.query==='string'&&v.query.length<=64)q.value=v.query
   if(Number.isInteger(v.f56)&&[1,2,3,5,6,7].includes(v.f56))window.Future56?.set(v.f56)
   updateArea();map.setView(v.c,v.z,{animate:false});colour(!!v.s);updateBase()
   if(works){
    // On startup finishPlus mounts Deck immediately after readLink returns.
    const hash=location.hash
    queueMicrotask(()=>{
     if(location.hash!==hash)return
     window.Deck??=initDeck()
     Work59.apply(works).catch(()=>alertText('道路工程圖層暫未能還原，請重新開啟。'))
    })
   }
  }
  return true
 }catch{alertText('連結失效或工程暫無資料');return false}
}
const mediaDark=matchMedia('(prefers-color-scheme: dark)')
function theme(value){
 pref=['dark','light','auto'].includes(value)?value:'auto'
 document.documentElement.classList.toggle('dark',pref==='dark'||pref==='auto'&&mediaDark.matches)
 if(survey&&wantsVector(map.getZoom()))survey.redraw()
 try{localStorage.setItem('atlas.theme',pref)}catch{}
}
function moreMenu(){
 panel('更多','<p id="versionTop">HK Urban Atlas · '+esc(atlasVersion)+'</p><button class="entry41" id="coverage513" onclick="PlanEntry.health()">資料日期及覆蓋　›</button><button class="entry41" id="offline5" onclick="installAtlas5(this)">儲存離線快照　›</button><small>保留主地圖、搜尋及規劃紀錄。其他圖層或需上網，快照僅存於此瀏覽器。</small><div class="actions"><button onclick="pop.close();home()">返回全港</button><button onclick="pop.close();tab(1)">項目清單</button></div><div class="actions"><button onclick="gpsMenu()">◎ 定位及持續跟隨</button><button id="reload513" aria-describedby="reloadScope513" onclick="location.reload()">重新載入網站</button></div><small id="reloadScope513">只載入網站已發佈的資料。政府資料由系統按排程更新。</small><h3>分享</h3><div class="actions"><button onclick="share()">分享目前地圖</button>'+(anchor?'<button onclick="share(\'point\')">分享地點</button>':'')+'</div><h3>外觀</h3><select aria-label="外觀" id="appearance" onchange="theme(this.value)">'+opt('auto','跟隨裝置',pref)+opt('dark','深色',pref)+opt('light','淺色',pref)+'</select><p>詳細地形圖保留官方原色。</p><h3>本機資料</h3><p>備份包括收藏、私人備註及關注範圍。匯入會取代現有收藏與關注地區。</p><div class="actions"><button id="exportBtn">匯出備份</button><button onclick="$(\'upload\').click()">匯入備份</button><button onclick="model.recent=[];persist();render();this.textContent=\'已清除\'">清除搜尋紀錄</button></div><input hidden id="upload" type="file" accept=".json"><h3>資料及版本</h3><p><span id="versionDetail">網站版本 · '+esc(atlasVersion)+'</span><br><span id="checkedDetail">發展資料檢查 · '+esc(meta.checked.slice(0,16).replace('T',' '))+'（香港時間）</span><br><span id="period57">正在讀取規劃資料期…</span><br><span id="osmDetail">OSM 街道及地名 · '+esc(base.roadDate||'沿用原有概覽')+'</span><br>變更追蹤自 '+esc(journal.baseline.slice(0,10))+' 起。新收錄指本站首次發現。</p><button onclick="pop.close();info.showModal()">資料說明及授權</button>')
 PlanEntry.period57($('period57'))
 $('exportBtn').onclick=()=>{
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({...model,recent:[],seen:'',planning:PlanEntry.follows(),version:1})],{type:'application/json'}));a.download='atlas-'+currentHK()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
 }
 $('upload').onchange=async e=>{
  try{const f=e.target.files[0];if(!f)return;if(f.size>16000000)throw Error();let x=JSON.parse(await f.text());if(x.version!==1)throw Error();let v=safeModel(x);if(x.planning!==undefined)PlanEntry.valid(x.planning)
   if(confirm('匯入 '+Object.keys(v.stars).length+' 項收藏及 '+v.areas.length+' 個地區，取代目前紀錄？'+(x.planning?' 包含 '+Object.keys(x.planning).length+' 宗規劃關注。':''))){PlanEntry.restore(x.planning);model={...v,recent:model.recent,seen:model.seen,read:model.read};persist();library();Env.alerts();render()}
  }catch{alert('無法匯入，請檢查備份檔。')}
 }
}
function placeRows(term,visibleRows=matches){
 lookupGroups=[];choices=[]
 if(!term)return model.recent.length?'<div class="subhead">最近搜尋</div>'+model.recent.map((x,i)=>'<button class="chip" onclick="searchFor(model.recent['+i+'])">'+esc(x)+'</button>').join(''):''
 let items=searchPlaces(term),groups=new Map()
 for(let r of items){
  const k=r[3]==='屋苑／地標'?r[0]:r[0]+r[1]+r[2]
  if(r[3]==='屋苑'&&groups.has(r[0]))continue
  if(!groups.has(k))groups.set(k,[])
  groups.get(k).push(r)
 }
 const button=(r,sub=false)=>{
  let i=choices.push(r)-1
  return '<button class="placeItem" onclick="locate('+i+')"><span class="where">⌖</span><span><b>'+esc(r[0])+'</b><small>'+esc(r[4]||r[1].toFixed(4)+' · '+r[2].toFixed(4))+'</small></span><em>'+esc(sub?'座別':r[3])+'</em></button>'
 }
 let html='<div class="subhead">地點 <small>屋苑位置為概算</small></div>'
 for(let rows of [...groups.values()].slice(0,placeLimit)){
  const r=rows[0],avg=i=>rows.reduce((n,p)=>n+p[i],0)/rows.length
  let center=rows.length>1?[r[0],avg(1),avg(2),r[3],rows.length+' 個地址']:r
  if(rows.some(p=>L.latLng(p[1],p[2]).distanceTo([center[1],center[2]])>1300))center=r
  const position=choices.length;html+=button(center)
  const housing=housingRows.get(center)
  if(housing&&!visibleRows.includes(housing))html+='<button class="entry41 housingBeyond" onclick="pick(data['+housing.idx+'],true)">目前篩選以外 · 查看'+esc(housing.title)+'詳情 ›</button>'
  const count=data.filter(p=>enabled.has(p.category)&&eligible32(p,true)&&!territoryPlan(p)&&District.inside(p,center[1],center[2],1000)).length
  html+='<button class="nearCount" onclick="District.preview('+position+')">1 km 內 '+count+' 項發展 · 查看摘要 ›</button>'
  if(rows.length>1||r[5]?.length)html+='<details class="blocks"><summary>地址及座別</summary>'+rows.map(v=>(rows.length>1?button(v):'')+(v[5]||[]).map(([n,y,x])=>button([v[0]+' '+n,y,x,'建築',v[4]],true)).join('')).join('')+'</details>'
 }
 if(groups.size>placeLimit)html+='<button class="text" onclick="placeLimit+=6;render()">更多地點 ↓</button>'
 if(!items.length){
  const a=term.length>=3&&term.length<=9?[...new Set(estates.filter(x=>{let n=norm(x[0]);return n.length===term.length&&[...term].filter((c,i)=>c!==n[i]).length===1}).map(x=>x[0]))].slice(0,3):[]
  lookupGroups=a;html+=a.length?'是否想搜尋 '+a.map((x,i)=>'<button class="chip" onclick="searchFor(lookupGroups['+i+'])">'+esc(x)+'</button>').join(''):'<p class="note">找不到相符地點</p>'
 }
 const opts=[...ft.options].filter(o=>!o.hidden&&o.value&&norm(o.value).includes(term)).slice(0,5)
 if(opts.length)html+='<div class="subhead">設施及類別</div>'+opts.map(o=>'<button class="chip" onclick="scope(\'amenity\');ft.selectedIndex='+o.index+';tab(1)">'+esc(o.value)+'</button>').join('')
 return html
}
function searchFor(t){q.value=t;q.oninput()}
function describe(ev){return E[ev[2]]+' · '+ev[3].split(' → ').map(x=>Object.hasOwn(stages,x)?stages[x]:x).join(' → ')}
function flagFor(r){
 const ev=badgeEvent(r)
 return ev?'<i class="updateFlag '+ev[2]+'" title="'+esc(describe(ev))+'">'+(icons[ev[2]]||'↑')+'</i>':''
}
function detailPlus(r){
 if(eventsFor(r).length){model.read||={};model.read[r.pid]=meta.checked;persist();updateBadge()}
 const history=eventsFor(r),end=r.period||'',starred=!!model.stars[r.pid]
 let dist=anchor?distance(r,anchor[1],anchor[2]):null
 let first=history[0]
 detail.insertAdjacentHTML('afterbegin','<div id="grip"><button id="raise">展開 ↑</button><button id="lower">收起 ↓</button></div>')
 const top=detail.querySelector('h2')
 top.insertAdjacentHTML('afterend','<div id="cardActions"><button id="starBtn">'+(starred?'★ 已收藏':'☆ 收藏')+'</button><button id="shareBtn">分享工程</button></div>'+
 (end?'<div class="eta"><small>'+(r.category==='de'?'預計供地':'預計落成')+'</small><strong>'+esc(end)+'</strong></div>':'')+
 (dist===null?'':'<p class="distance">距離 '+esc(anchor[0])+' 約 '+Math.round(dist).toLocaleString()+' 米</p>')+
 (first?'<p class="newsline">'+esc(describe(first))+'</p>':''))
 $('starBtn').onclick=()=>star(r);$('shareBtn').onclick=()=>share('project',r.pid)
 if(history.length)detail.insertAdjacentHTML('beforeend','<h3>本站變更紀錄</h3>'+history.map(e=>'<p><small>'+esc(e[0].slice(0,10))+'</small>　'+esc(describe(e))+'</p>').join(''))
 let start=0;const grip=$('grip')
 function sheet(n){detail.dataset.sheet=Math.min(2,Math.max(0,n));detail.scrollTop=0}
 sheet(1);$('raise').onclick=()=>sheet(+detail.dataset.sheet+1);$('lower').onclick=()=>sheet(+detail.dataset.sheet-1)
 grip.onpointerdown=e=>{start=e.clientY;if(e.target===grip)grip.setPointerCapture(e.pointerId)}
 grip.onpointerup=e=>{if(Math.abs(start-e.clientY)>26)sheet(+detail.dataset.sheet+Math.sign(start-e.clientY))}
}
function spread(cl,unique){
 if(unique.length>12)return showCluster(cl,unique)
 closeD();hide()
 let ctr=map.latLngToContainerPoint(cl.ll),size=map.getSize(),rad=Math.max(54,unique.length*8.9)
 ctr.x=Math.min(size.x-rad-30,Math.max(rad+30,ctr.x));ctr.y=Math.min(size.y-rad-110,Math.max(rad+95,ctr.y))
 unique.forEach((r,i)=>{
  const a=i*2*Math.PI/unique.length,pt=map.containerPointToLatLng([ctr.x+rad*Math.cos(a),ctr.y+rad*Math.sin(a)])
  L.polyline([cl.locs[cl.rows.indexOf(r)],pt],{color:'#324d58',weight:1.6,interactive:false,renderer:projects}).addTo(fan)
  L.marker(pt,{title:r.title,zIndexOffset:5000,icon:L.divIcon({className:'petal',iconSize:[44,44],html:glyph(r.category,tint(r),28)})}).on('click',()=>pick(r,false)).addTo(fan)
 })
}
function beginPlus(){
 idx=new Map(data.map(r=>[r.pid,r]));eventsBy=new Map()
 for(let e of Object.values(journal.months).flat().reverse()){
  if(!eventsBy.has(e[1]))eventsBy.set(e[1],[])
  eventsBy.get(e[1]).push(e)
 }
 pop=$('workspace');fan=L.layerGroup().addTo(map);map.on('movestart',()=>fan.clearLayers())
 $('eventType').innerHTML=kindOptions('')
 try{theme(localStorage.getItem('atlas.theme'))}catch{theme('auto')}
 mediaDark.onchange=()=>theme(pref)
 window.addEventListener('hashchange',readLink)
 if(mob()){
  const adjust=()=>{document.body.style.setProperty('--available',(visualViewport?.height||innerHeight)+'px')}
  visualViewport?.addEventListener('resize',adjust);adjust()
  const opened=()=>!detail.hidden||!group.hidden||$('side').classList.contains('open')||pop.open||info.open
  const arm=()=>{if(opened()&&!history.state?.atlasLayer)history.pushState({atlasLayer:1},'',location.href)}
  const obs=new MutationObserver(arm)
  for(let el of [detail,group,$('side'),pop,info])obs.observe(el,{attributes:true,attributeFilter:['class','hidden','open']})
  addEventListener('popstate',()=>{if(pop.open)pop.close();else if(info.open)info.close();else{hide();closeD()}arm()})
 }
}
async function finishPlus(){
 await loadLocal()
 if(batch32){
  batch32=false
  if(!readLink()){restore();roads();render();updateBase()}
  else if(!shown.length&&!focusId)render()
 }else if(!readLink())restore()
 if(onlyStars)render()
 initFast();Env.init();window.deckReady=true;railEntry.start()
 let restoreLayers=false
 try{restoreLayers=!!localStorage.getItem('atlas.layers.30')}catch{}
 if(restoreLayers||location.hash||$('side').classList.contains('open'))window.Deck??=initDeck()
 const mount=()=>{window.Deck??=initDeck()}
 addEventListener('hashchange',mount,{once:true})
 updateBadge(true);$('boot').remove();performance.mark('atlas-ready');window.Near54?.start()
}
function updateBadge(show=false){
 const updates=data.filter(r=>eventsFor(r).length&&((model.stars[r.pid]&&newFor({},r).length)||model.areas.some(a=>watchMatch(a,r)&&newFor(a,r).length))).length
 if(updates){if(show)alertText('關注項目有 '+updates+' 項新動態');document.querySelectorAll('.watchButton').forEach(e=>e.textContent='關注 · '+updates)}
 else document.querySelectorAll('.watchButton').forEach(e=>e.textContent='關注')
}
function readAll(){lastVisit=model.seen=meta.checked;model.read={};persist();updateBadge();render();library()}
