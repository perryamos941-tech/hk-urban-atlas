// Separate reference geometry. No project IDs, joins, sharing or radius calculations.
window.Footprints=(()=>{
 let enabled=false,version=0,cache,pending,layer,renderer,opened,filter=0,failed=false
 const label=t=>['全部','樓宇施工標記','施工用地','施工用地及樓宇'][t]
 function read(d){
  if(d?.schema!==1||!Array.isArray(d.features)||!/^\d{4}-\d{2}-\d{2}$/.test(d.date))throw Error()
  return {date:d.date,rows:d.features.map(([id,t,coords])=>{
   if(!/^[wr]\d+$/.test(id)||![1,2,3].includes(t))throw Error()
   const bounds=L.latLngBounds([])
   for(const poly of coords)for(const ring of poly)for(const [x,y]of ring)bounds.extend([y,x])
   return {id,t,bounds,coords}
  })}
 }
 function source(r){
  const path=(r.id[0]==='w'?'way/':'relation/')+r.id.slice(1)
  return '<a href="https://www.openstreetmap.org/'+path+'" target="_blank" rel="noopener noreferrer">查看 OSM 原始紀錄 ↗</a>'
 }
 function detail(r,ll){
  const body='<article class="fpInfo"><strong>'+label(r.t)+'</strong><br>OSM 資料日期 · '+cache.date+' 快照<p>資料日期並非工地核實日期，標記可能已過時。同一工地可有多個圖形，並不代表已批規劃或仍在施工。</p>'+source(r)+'</article>'
  opened=L.popup({maxWidth:247,autoPanPaddingTopLeft:[22,100],autoPanPaddingBottomRight:[22,125]}).setLatLng(ll).setContent(body).openOn(map)
 }
 function draw(){
  if(!enabled||!cache)return
  layer.clearLayers()
  const z=map.getZoom(),view=map.getBounds().pad(.08),cells=new Map()
  for(const r of cache.rows){
   if((filter&&!(r.t&filter))||!view.intersects(r.bounds))continue
   const ll=r.bounds.getCenter()
   if(z<15){
    const p=map.latLngToContainerPoint(ll),key=Math.floor(p.x/58)+','+Math.floor(p.y/58)
    if(!cells.has(key))cells.set(key,{ll,count:0})
    cells.get(key).count++
   }else{
    const c=r.t&1?'#673ab7':'#b7470b'
    const g=L.GeoJSON.coordsToLatLngs(r.coords,2)
    L.polygon(g,{renderer,color:c,fillColor:c,fillOpacity:.2,weight:2.5,dashArray:r.t===2?'6 4':null,bubblingMouseEvents:false}).on('click',e=>detail(r,e.latlng)).addTo(layer)
   }
  }
  for(const {ll,count} of cells.values()){
   const icon=L.divIcon({className:'fpPin',iconSize:[32,32],html:'<span>'+count+'</span>'})
   L.marker(ll,{icon,title:'施工參考 · '+count+' 個圖形，按一下放大',zIndexOffset:-500}).on('click',()=>map.setView(ll,Math.min(16,Math.max(15,z+2)))).addTo(layer)
  }
 }
 function sync(){
  const b=$('fpSwitch')
  if(!b)return
  b.setAttribute('aria-checked',enabled)
  b.setAttribute('aria-busy',!!(enabled&&!cache))
  $('fpMeta').textContent=failed?'載入失敗，按此重試':enabled&&!cache?'核對資料中…':cache?cache.date+(Date.now()-Date.parse(cache.date)>14*86400000?' · 快照較舊':' · 快照'):'社群資料'
  $('fpOptions').hidden=!enabled
  $('fpChip')?.remove()
  if(enabled&&$('chips30')){
   const x=document.createElement('button')
   x.id='fpChip';x.textContent=(filter?label(filter):'施工參考')+' ×';x.onclick=()=>toggle(false);$('chips30').prepend(x)
  }
 }
 async function toggle(v){
  const seq=++version
  enabled=v;failed=false
  if(!v){
   layer?.clearLayers();if(opened)map.closePopup(opened)
   filter=0;$('fpSelect').value='0'
  }
  sync();window.Deck?.sync()
  if(!v)return
  try{
   if(!pending&&!cache)pending=asset('construction').then(read).finally(()=>{pending=null})
   if(!cache)cache=await pending
   if(seq!==version||!enabled)return
   if(!layer){
    layer=L.layerGroup().addTo(map)
    map.createPane('footprints42').style.zIndex=425
    renderer=L.svg({pane:'footprints42',padding:.15})
    map.on('moveend',draw)
   }
   draw();sync()
  }catch{
   if(seq!==version)return
   cache=null;layer?.clearLayers();enabled=false;failed=true;window.Deck?.sync();sync()
   alertText('施工參考未能載入，其他圖層可照常使用')
  }
 }
 function mount(){
  $('extraGrid').insertAdjacentHTML('afterend',`<div id="fpBox">
   <button type="button" role="switch" aria-checked="false" id="fpSwitch"><span class="fpMark"></span>施工參考<small id="fpMeta"></small><i></i></button>
   <div id="fpOptions" hidden><select id="fpSelect" aria-label="施工參考類型"><option value="0">全部施工標記</option><option value="2">橙色虛線 · 施工用地</option><option value="1">紫色實線 · 樓宇施工標記</option></select>
    <p>已比對屋宇署截至 OP_PERIOD 的部分住宅入伙紙紀錄。仍可能有已落成項目。數字代表圖形數。按數字放大，再按範圍查看來源。標記未經核實，不計入發展摘要或分享圖，亦不受日期篩選影響。</p>
    <a href="https://data.gov.hk/tc-data/dataset/hk-bd-opendata-monthly-digests" target="_blank" rel="noopener">屋宇署月報</a> · <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a> · <a id="fpData" download="construction.json">下載資料庫（ODbL 1.0）</a></div></div>`)
  $('fpData').href=rootURL+'construction.json?v='+assets.construction
  $('fpSwitch').onclick=()=>toggle(!enabled)
  $('fpSelect').onchange=e=>{filter=+e.target.value;if(opened)map.closePopup(opened);draw();sync()}
  sync()
 }
 return {mount,sync,enabled:()=>enabled,reset:()=>toggle(false)}
})()
