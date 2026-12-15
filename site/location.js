let privateView=false,watchId=null,fixId=0,fixLayer=null,searchReady=false,streetLoad=false,searchTask=false
function loadStreets(){
 if(streetLoad)return
 streetLoad=true
 asset('streets').then(v=>{
  parks.addData(v.park).addTo(map);streets.bringToFront();mainRoad.bringToFront()
  streets.addData(v.minor)
  overviewRoutes.push(...v.extra.map(([rail,...coords])=>({rail,coords,box:L.latLngBounds(coords.map(([x,y])=>[y,x]))})))
  if(!base.roadDate||map.getZoom()<15){routes.length=0;routes.push(...overviewRoutes);roads()}
 }).catch(()=>{streetLoad=false;alertText('部分街道未載入，移動地圖可重試')})
}
function startLookup(){
 if(searchTask)return
 searchTask=true
 let worker
 const failed=()=>{worker?.terminate();searchTask=false;alertText('地點搜尋暫時失效，重新點選搜尋欄可重試')}
 try{worker=new Worker('lookup.js?v='+assets.lookup)}catch{return failed()}
 worker.onerror=failed
 worker.onmessage=({data:d})=>{
  worker.terminate()
  if(d.error)return failed()
  const [a,b]=d.rows
  estates.length=locs.length=0
  for(const r of a)estates.push(r)
  for(const r of b)locs.push(r)
  gazette.length=extraLocations.length
  const both=a.concat(b)
  d.index.forEach(([n,e],i)=>gazette.push([both[i],n,e]))
  labelGrid.clear();roadsByEnd.clear();fillLabels();fillRoads()
  index04();exact32.clear();searchIndex=null;searchReady=true
  if(d.failed){searchTask=false;alertText('部分地名未載入，重新點選搜尋欄可重試')}
  if(q.value)render();else paint()
 }
 worker.postMessage({assets,root:rootURL})
}
function stopFix(){
 fixId++
 if(watchId!==null)navigator.geolocation?.clearWatch(watchId)
 watchId=null;fixLayer?.remove();fixLayer=null
 if($('gps')){$('gps').textContent='◎';$('gps').ariaPressed='false'}
}
function setPosition(y,x,err,manual=false,first=true){
 if(!validPoint(y,x)||y<22.12||y>22.59||x<113.79||x>114.52){stopFix();alertText('超出香港地圖範圍，請長按地圖選點');return}
 privateView=true
 if(first){zone.value='';boundary();q.value='';near=null;rail=false;reviewOnly=false;mode=0}
 anchor=[manual?'指定位置':'我的位置 · 約 ±'+Math.ceil(err)+' 米',y,x,manual?'選點':'定位','']
 if(first)around(0)
 else{map.panTo([y,x],{animate:false});updateArea();if(radiusM)around(radiusM);else{pinLayer.clearLayers();render()}}
 fixLayer?.remove();fixLayer=L.layerGroup().addTo(map)
 if(!manual){
  const opt={interactive:false,color:'#1678e8',fillOpacity:.1,weight:1}
  L.circle([y,x],{...opt,radius:err}).addTo(fixLayer)
  L.circleMarker([y,x],{...opt,radius:8,fillColor:'#1678e8',color:'white',weight:3,fillOpacity:1}).addTo(fixLayer)
  if(first)alertText(err>200?'位置偏差較大，建議長按地圖選點':err>50?'位置為概算，請參考藍色範圍':'已定位，可選擇附近工程半徑')
 }
 $('gps').ariaPressed='true';$('gps').textContent=watchId!==null?'◉':'●'
}
function locateMe(follow=false){
 stopFix()
 const api=navigator.geolocation,id=fixId
 if(!api)return alertText('未能使用定位，請長按地圖選點')
 $('gps').textContent='…'
 let first=true
 const fail=e=>{if(fixId!==id)return;stopFix();alertText((e.code===1?'定位權限未開啟':e.code===3?'定位逾時':'未能取得位置')+'，請長按地圖選點')}
 const done=p=>{
  if(id!==fixId)return
  const {latitude:y,longitude:x,accuracy}=p.coords
  if(!Number.isFinite(accuracy))return fail({})
  setPosition(y,x,accuracy,false,first);first=false
 }
 const opt={enableHighAccuracy:true,maximumAge:15000,timeout:10000}
 try{if(follow)watchId=api.watchPosition(done,fail,opt);else api.getCurrentPosition(done,fail,opt)}catch{fail({})}
}
function gpsMenu(){
 panel('我的位置','<p>選擇定位方式。位置只用於本頁，詳細底圖服務可從圖磚請求推算所查看的地區。</p><div class="actions"><button id="once" class="primary" onclick="pop.close();locateMe()">定位一次</button><button id="follow" onclick="pop.close();locateMe(true)">持續跟隨</button><button onclick="pop.close();clearArea();render();home()">清除及返回全港</button></div><p>亦可長按地圖選點。切換至背景會停止跟隨。</p>')
}
function initFast(){
 $('gps').disabled=false;$('gps').onclick=()=>watchId!==null?gpsMenu():locateMe()
 $('gps').oncontextmenu=e=>{e.preventDefault();gpsMenu()}
 map.on('contextmenu',e=>{stopFix();setPosition(e.latlng.lat,e.latlng.lng,0,true)})
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&(watchId!==null||$('gps').textContent==='…')){stopFix()}})
 addEventListener('pagehide',stopFix)
 q.addEventListener('focus',startLookup)
 setTimeout(()=>{if(map.getZoom()>=12&&base.roadDate&&!navigator.connection?.saveData)loadStreets()},5000)
 setTimeout(()=>window.requestIdleCallback?requestIdleCallback(startLookup,{timeout:1200}):startLookup(),2200)
 navigator.serviceWorker?.getRegistration(new URL('./',location.href)).then(r=>{if(!r?.active?.scriptURL.endsWith('/offline5.js'))return navigator.serviceWorker.register('./sw.js')}).catch(()=>{})
}
