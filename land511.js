// Land transactions, government notices and slope contracts remain independent
// of development project counts, excavation permits and planning applications.
window.Land511=(()=>{
 'use strict'
 const names={land_sale:'賣地',land_notice:'收地及填海等',res_pending:'預售待批',res_grant:'預售已批',res_exit:'拒絕／撤回',consent_cancel:'取消同意書',lease:'契約修訂',exchange:'換地',slope:'政府斜坡加固'}
 const kinds={Resumption:'收地',Reclamation:'填海','Temporary Occupation':'臨時佔用',Easement:'地役權','Land Acquisition':'徵用土地','Easement and Temporary Occupation':'地役權及臨時佔用'}
 const keys=Object.keys(names),bits=Object.fromEntries(keys.map((k,i)=>[k,1<<i]))
 const colors=['#8e541a','#a02955','#006e85','#4c529e','#664b68','#8b3f2e','#8041a3','#31712d','#92530d']
 const land=255,slope=256,history=512,old=63
 const valid=m=>Number.isInteger(m)&&m>=0&&m<=1023&&(!(m&history)||!!(m&land))
 const mask=()=>state
 const label=m=>keys.filter(k=>m&bits[k]).map(k=>names[k]).join('、')
 const date=s=>String(s||'').slice(0,10)
 const pending=new Map()
 function read(name){
  if(!pending.has(name)){
   const p=asset(name).catch(e=>{pending.delete(name);throw e})
   pending.set(name,p)
  }
  return pending.get(name)
 }
 function received(r){
  return r.day||r.sold||r.latestPublished||r.cancel||r.exit||r.grant||r.published||''
 }
 const timing=r=>[
  ['成交',r.sold],['簽辦',r.day],['註冊',r.registered],['註冊日期待核',r.registrationNote&&'（原文 '+r.registrationNote+'）'],
  ['同意書',r.grant],['生效',r.effective],
  ['拒絕／撤回',r.exit],['取消',r.cancel||r.revoked],['預計落成',r.eta],
  [r.source==='land_notice'?'刊憲':'公布',r.published],['開始時間表',r.start],['完成時間表',r.period]
 ].filter(([,s])=>s).map(([k,s])=>k+' '+s).join(' · ')||'日期待核'
 function record(r,g,info,geo){
  const k=r.source,notice=k==='land_notice'
  const title=r.title||(notice?[kinds[r.kind]||r.kind,r.notice,r.name].filter(Boolean).join(' · '):r.name&&!['N.A.','待定'].includes(r.name)?r.name:r.lot)||r.address||names[k]
  const location=[r.address,r.lot].filter(s=>s&&!['N.A.','待定',title].includes(s)).join(' · ').replace(/[\ue000-\uf8ff]/gu,'[原文缺字]')
  const url=info.url
  return {...r,day:received(r),title,label:r.revoked?'預售批出後取消':names[k],location,
   dates:timing(r),asOf:info.ok,stale:info.stale,url:/^https:\/\/[a-z0-9.-]+\.gov\.hk\//i.test(url)?url:'',
   g:[g],...geo,where:geo?.where?.replace('申報範圍',notice?'公告範圍':'記錄範圍')||''}
 }
 let aggregate
 async function fill(rows){
  const files=[...new Set(rows.map(r=>r.file).filter(Boolean))]
  if(!files.length)return null
  if(aggregate)return aggregate
  if(files.length>10&&assets.notices511){
   const data=await read('notices511')
   aggregate=new Map(data.items)
   return aggregate
  }
  const geometries=new Map()
  for(let start=0;start<files.length;start+=6){
   const chunks=await Promise.all(files.slice(start,start+6).map(read))
   for(const f of chunks)for(const [id,g] of f.items)geometries.set(id,g)
  }
  return geometries
 }
 function shortlist(b,view,center,metres){
  if(!b)return true
  const [w,s,e,n]=b
  if(!metres)return e>=view.getWest()&&w<=view.getEast()&&n>=view.getSouth()&&s<=view.getNorth()
  // Intentionally generous envelope. Exact distance follows on the full published geometry.
  const [,y,x]=center,dx=metres/99000,dy=metres/109000
  return e>=x-dx&&w<=x+dx&&n>=y-dy&&s<=y+dy
 }
 async function query(m,center,metres,t,view){
  if(!valid(m))throw Error('圖層設定無效')
  const result=[],info={},today=currentHK()
  result.checked='';result.stale=false
  if(!m)return result
  const [a,b]=await Promise.all([m&old?read('lands'):null,m&448?read('extra511'):null])
  const from=new Date(Date.parse(t)-364*864e5).toISOString().slice(0,10)
  for(const k of keys){
   if(!(bits[k]&m))continue
   const s=bits[k]&old?a.info[k==='land_sale'?'lots':k==='land_notice'?'notices':'housing']:b.sources[k]
   if(!s||s.status==='unavailable'||s.status==='error'||s.status==='missing')throw Error('未能核實'+names[k])
   const ok=date(bits[k]&old?s.checked:s.ok)
   if(!/^\d{4}-\d{2}-\d{2}$/.test(ok))throw Error('未有核對日期')
   const stale=!!s.fallback||s.status==='fallback'||Date.parse(today)-Date.parse(ok)>2*864e5
   info[k]={ok,stale,url:s.url||a?.links[k]}
   if(!result.checked||ok<result.checked)result.checked=ok
   if(stale)result.stale=true
  }
  const rows=[]
  for(const db of [a,b]){
   if(!db)continue
   for(const r of db.rows){
    if(!info[r.source])continue
    if(!(m&history)&&r.source!=='slope'&&r.source!=='res_pending'){
     const day=received(r)
     if(!day||day<from||day>t)continue
    }
    if(shortlist(r.bbox,view,center,metres))rows.push(r)
   }
  }
  const polys=await fill(rows)
  for(const r of rows){
   const g=r.g||polys?.get(r.id)
   if(!g)throw Error('範圍資料未齊')
   if(!metres&&!areaAt59(g,view,0,null))continue
   const geo=metres?Geo510.measure({g:[g]},{center}):null
   if(geo&&geo.distance>metres)continue
   result.push(record(r,g,info[r.source],geo))
  }
  result.sort((x,y)=>(metres?x.distance-y.distance:0)||y.day.localeCompare(x.day)||x.id.localeCompare(y.id))
  let s=0,l=0
  for(const r of result)r.code=r.source==='slope'?'S'+String(++s).padStart(2,'0'):'L'+String(++l).padStart(2,'0')
  return result
 }
 async function nearby(m,center,metres,t=currentHK()){
  if(!center||!validPoint(center[1],center[2])||!(metres>0)||!Number.isFinite(metres))throw Error('範圍無效')
  return query(m,center,metres,t)
 }
 const near=({center,m},v=state,t=currentHK())=>nearby(v,center,m,t)
 const color=k=>colors[keys.indexOf(k)]
 function hint(r){
  if(r.source==='slope')return '進行中或待加固。時間表可能更改，不表示即時危險。'
  if(r.source==='land_notice')return '簡化公告範圍。施工界線及規劃申請範圍須另查。'
  return '位置僅供參考。土地交易及預售紀錄不能證明已開工或入伙。'
 }
 function detail(r){
  const fields=[r.location,r.use&&'用途　'+r.use,r.units!=null?'單位　'+r.units+' 伙':'',
   r.premium&&'地價（港幣）　'+r.premium,r.source==='exchange'&&r.area?'新批地段約 '+r.area+' 公頃':'',
   r.contract&&'合約　'+r.contract,r.dates,r.where]
  panel(r.label,'<div class="record511"><strong>'+esc(r.title)+'</strong>'+
   fields.filter(Boolean).map(s=>'<p>'+esc(s)+'</p>').join('')+
   '<small>'+hint(r)+'<br>'+(r.stale?'沿用資料 ':'資料核對 ')+esc(r.asOf)+'</small>'+
   (r.url?'<p><a href="'+esc(r.url)+'" target="_blank" rel="noopener">查閱官方資料 ↗</a></p>':'')+
   '<button id="go511">在地圖查看</button></div>')
  $('go511').onclick=()=>{
   pop.close();hide();closeD()
   const box=L.geoJSON(r.g).getBounds()
   map.fitBounds(box,{padding:[40,90],maxZoom:17,animate:false})
   L.popup({maxWidth:220,autoPanPaddingTopLeft:[18,100]}).setLatLng(r.closest?[r.closest[1],r.closest[0]]:box.getCenter()).setContent('<b>'+esc(r.label)+'</b><br>'+esc(r.title)+'<br>'+esc(r.dates)).openOn(map)
  }
 }
 function list(rows){
  if(rows.length===1)return detail(rows[0])
  panel('圖層紀錄 · '+rows.length+' 筆','<div id="records511"></div><button id="more511">查看更多</button>')
  const host=$('records511')
  let n=0
  function page(){
   for(const r of rows.slice(n,n+40)){
    const item=document.createElement('button')
    item.className='drow'
    item.innerHTML='<b>'+esc(r.label+' · '+r.title)+'</b><small>'+esc([r.where,r.dates].filter(Boolean).join(' · '))+'</small>'
    item.onclick=()=>detail(r);host.append(item)
   }
   n+=40;$('more511').hidden=n>=rows.length
  }
  $('more511').onclick=page;page()
 }
 let state=0,all=false,key='',revision=0,frame=0,bound=false,layer=null
 function draw(rows){
  if(!rows.length)return
  // Group nearby points in screen space, never attribute a site to the cluster centre.
  const buckets=new Map(),z=map.getZoom(),size=z<13?55:z<16?32:16
  const symbols=layer||=L.layerGroup().addTo(map)
  for(const r of rows){
   const g=r.g[0],point=g.type==='Point'
   if(!point&&z>=13){
    const shape=L.geoJSON(g,{style:{color:color(r.source),weight:3,dashArray:'6 4',fillOpacity:.09},pointToLayer:(_,p)=>L.circleMarker(p,{color:color(r.source),radius:6,fillOpacity:.8}),bubblingMouseEvents:false}).addTo(symbols)
    shape.on('click',()=>list([r]))
    continue
   }
   // A polygon lacking a unique centre is drawn as its outline when zoomed in.
   const pt=point?L.latLng(g.coordinates[1],g.coordinates[0]):L.geoJSON(g).getBounds().getCenter()
   const p=map.latLngToContainerPoint(pt),id=[Math.floor(p.x/size),Math.floor(p.y/size)].join()
   if(!buckets.has(id))buckets.set(id,{pt,items:[]})
   buckets.get(id).items.push(r)
  }
  for(const {pt,items}of buckets.values()){
   const r=items[0],many=items.length>1,bg=many?'#244659':color(r.source)
   const text=many?items.length:r.source==='slope'?'坡':r.source==='land_notice'?'界':r.label[0]
   const icon=L.divIcon({className:'marker511',iconSize:[26,26],iconAnchor:[13,13],html:'<span style="background:'+bg+'">'+text+'</span>'})
   const title=many?'圖層紀錄 '+items.length+' 筆':r.label+' · '+r.title
   L.marker(pt,{icon,title,alt:title,zIndexOffset:450}).addTo(symbols).on('click',()=>list(items))
  }
 }
 function status(rows,msg=''){
  if(!$('landStatus511'))return
  const usingCircle=!!(radiusM&&anchor),scope=usingCircle?'中心 '+fmt(radiusM):viewBox?'指定畫面':'目前畫面'
  for(const [id,m]of [['landStatus511',land],['slopeStatus511',slope]]){
   const el=$(id)
   el.hidden=!(state&m)
   if(el.hidden)continue
   const items=rows?.filter(r=>m&bits[r.source])
   const contracts=m===slope&&items?new Set(items.map(r=>r.contract).filter(Boolean)).size:0
   el.textContent=msg||(scope+' · '+items.length+(m===slope?' 個斜坡':' 筆')+(contracts?' · '+contracts+' 份合約':'')+(rows.stale?' · 沿用舊資料':'')+(items.length?' ›':''))
   el.disabled=msg?!msg.includes('重試'):!items.length
   el.onclick=msg?()=>{key='';sync()}:()=>list(items)
  }
 }
 function sync(){
  if($('landButtons511')){
   for(const el of document.querySelectorAll('button[data-land511]')){
    const on=!!(bits[el.dataset.land511]&state)
    el.setAttribute('aria-checked',on)
    el.lastElementChild.textContent=on?'✓':''
   }
   $('years511').value=all?'all':'year'
   $('clearLand511').disabled=!(state&land)
   $('landChip511')?.remove()
   if(state){
    const b=document.createElement('button')
    b.id='landChip511';b.textContent=(state&land?state&slope?'土地及斜坡':'土地及預售':'斜坡加固')+' ×'
    b.onclick=()=>set(0);$('chips30').prepend(b)
   }
  }
  const center=anchor&&radiusM?[...anchor]:null,metres=center?radiusM:0,view=viewBox||map.getBounds(),t=currentHK()
  const next=state?[state,t,center?.[1],center?.[2],metres,view.toBBoxString(),map.getZoom(),map.getBounds().toBBoxString()].join('|'):''
  if(key===next)return
  key=next
  const job=++revision,v=state
  if(layer){layer.remove();layer=null}
  cancelAnimationFrame(frame)
  status(null,'載入中…')
  if(!v)return
  if(!bound){map.on('moveend',sync);bound=true}
  frame=requestAnimationFrame(async()=>{
   try{
    const rows=await query(v,center,metres,t,view)
    if(job!==revision)return
    draw(rows);status(rows)
   }catch{
    if(job!==revision)return
    status(null,'圖層未能載入 · 重試')
    alertText('土地或斜坡資料暫缺，請在圖層重試。')
   }
  })
 }
 function set(v){
  if(!valid(v))return false
  all=!!(v&history);state=v
  sync();window.Deck?.sync()
  return true
 }
 function button(k){
  return '<button type="button" role="checkbox" aria-checked="false" data-land511="'+k+'"><span class="swatch511" style="background:'+color(k)+'"></span>'+names[k]+'<i></i></button>'
 }
 function mount(){
  if($('landButtons511'))return
  const link=document.querySelector('button.land04')
  link.insertAdjacentHTML('beforebegin',
   '<div id="landButtons511"><div class="hd30"><strong>土地及預售</strong><button id="clearLand511" type="button">全部關閉</button></div>'+
   '<div class="grid30">'+['land_sale','land_notice','lease','exchange','res_pending','res_grant'].map(button).join('')+'</div>'+
   '<details id="withdraw511"><summary>預售拒絕、撤回及取消</summary><div class="grid30">'+button('res_exit')+button('consent_cancel')+'</div></details>'+
   '<select id="years511" aria-label="土地及預售日期"><option value="year">近 365 日（包括今日）</option><option value="all">全部年份（包括歷史）</option></select>'+
   '<small>按成交、刊憲、簽辦或預售決定日。待批不設年限。位置及公告範圍不代表工地。</small>'+
   '<button type="button" class="status511" id="landStatus511" hidden></button></div>')
  $('extraGrid').insertAdjacentHTML('afterend','<div class="grid30" id="slopeButtons511">'+button('slope')+'</div><small>斜坡加固包括進行中或待加固，按斜坡編號另列。</small><button type="button" class="status511" id="slopeStatus511" hidden></button>')
  const change=v=>{
   const h=all
   set((v&511)|(h&&v&land?history:0))
   if(h&&!(v&land)){all=true;sync()}
  }
  for(const el of document.querySelectorAll('[data-land511]'))el.onclick=()=>change(state^bits[el.dataset.land511])
  $('years511').onchange=()=>{all=$('years511').value==='all';change(state)}
  $('clearLand511').onclick=()=>change(state&slope)
  key='';sync()
 }
 return {mask,valid,label,set,apply:set,sync,mount,nearby,near,reset:()=>set(0),land,slope,bits}
})()
