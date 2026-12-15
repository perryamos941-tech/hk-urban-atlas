// Additional evidence is intentionally separate from primary development totals.
window.LandView=(()=>{
 let db,task,layer,serial=0,selected='future',history,view=false
 const types={res_pending:'預售待批',res_grant:'預售已批',res_exit:'拒絕／撤回',consent_cancel:'已取消同意書',land_sale:'賣地紀錄',land_notice:'收地及填海等公告'}
 const part=r=>r.source==='land_notice'?'notices':r.source==='land_sale'?'lots':'housing'
 const title=r=>[r.lot,r.name==='待定'||r.name==='N.A.'?'':r.name].filter(Boolean).join(' · ')
 const status=r=>r.revoked?'同意書已於 '+r.revoked+' 取消':types[r.source]
 const datum=r=>r.cancel||r.exit||r.grant||r.sold||r.published
 const orderDate=r=>r.source==='land_notice'?(r.latestPublished||''):(datum(r)||'')
 const newest=(a,b)=>orderDate(b).localeCompare(orderDate(a))||(a.notice||'').localeCompare(b.notice||'')||a.id.localeCompare(b.id)
 function clear(){serial++;if(layer)layer.remove();layer=null}
 const link=r=>'<a target="_blank" rel="noopener" href="'+esc(db.links[r.source])+'">地政總署原始資料 ↗</a>'
 function details(r){
  const fields=[['地址',r.address],['預計落成',r.eta],['住宅單位',r.units],['同意書日期',r.grant],['生效',r.effective],['拒絕或撤回',r.exit],['取消',r.cancel||r.revoked],['成交',r.sold],['用途',r.use],['公告',r.notice],['類別',r.kind],['資料日期',r.published]]
  return '<b>'+esc(status(r))+'</b><p>'+esc(title(r))+'</p>'+fields.filter(x=>x[1]).map(([n,t])=>n+'　'+esc(String(t))).join('<br>')+'<p>'+(r.file?'簡化公告範圍，並非施工界線。':'代表位置。預售紀錄不代表動工、在售或已落成。')+'</p>'+link(r)+(r.related?'<details><summary>同地段紀錄 · 未必同一期</summary>'+r.related.map(id=>{const x=db.rows.find(v=>v.id===id);return '<button class="drow" onclick="LandView.focus(&quot;'+id+'&quot;)">'+esc(status(x)+' · '+title(x)+' · '+(datum(x)||'日期未明'))+'</button>'}).join('')+'</details>':'')+'<br><small>'+esc(db.credit)+'</small>'
 }
 async function display(rows,focus=false){
  clear();const id=serial
  if(!rows.length)return
  const group=layer=L.layerGroup().addTo(map)
  const files=[...new Set(rows.filter(r=>r.file).map(r=>r.file))]
  const geometries=new Map()
  for(let f of files){
   if(id!==serial)return
   try{for(let [key,g]of(await asset(f)).items)geometries.set(key,g)}
   catch{alertText('部分公告界線未能載入，請重試')}
  }
  if(id!==serial)return
  for(let r of rows){
   const g=r.g||geometries.get(r.id);if(!g)continue
   const item=L.geoJSON(g,{style:{color:'#9b5114',weight:3,fillOpacity:.12,dashArray:'7 5'},pointToLayer:(_,p)=>L.circleMarker(p,{radius:9,color:'#fff',weight:2,fillOpacity:.95,fillColor:r.source==='res_pending'?'#075d90':'#913f70'})}).addTo(group)
   item.bindPopup(details(r)+'<br><button onclick="LandView.open()">返回紀錄</button> <button onclick="LandView.clear()">清除圖層</button>',{maxHeight:270})
   if(focus){map.fitBounds(item.getBounds(),{maxZoom:17,padding:[36,36],animate:false});item.openPopup()}
  }
 }
 async function open(scope){
  if(scope!==undefined)view=scope
  const id=++serial
  panel('土地及預售','<div id="lv04">載入已核實的地政總署資料…</div>')
  try{db=await(task??=asset('lands'))}catch{task=null;if($('lv04'))$('lv04').textContent='資料暫缺，請稍後重試';return}
  if(id!==serial||!$('lv04')||!pop.open)return
  const host=$('lv04'),today=currentHK().slice(0,10)
  host.innerHTML='<div class="dopts"><select aria-label="紀錄種類" id="kind04">'+Object.entries({future:'預計落成未到期',...types}).map(([v,t])=>opt(v,t)).join('')+'</select><select aria-label="範圍" id="where04">'+opt('all','全港')+opt('map','目前畫面')+(anchor&&radiusM?opt('near','附近 '+fmt(radiusM)):'')+'</select></div><input id="find04" placeholder="地段、地址或發展名稱" aria-label="搜尋土地紀錄"><p id="note04"></p><div class="dlinks"><button id="show04">在地圖標示</button><button id="clear04">清除圖層</button></div><details><summary>來源及變更紀錄</summary><p>'+esc(db.credit)+'</p><div id="log04"></div></details><div id="rows04"></div>'
  $('kind04').value=selected
  $('where04').value=view?(anchor&&radiusM?'near':'map'):'all'
  const bounds=map.getBounds()
  function fill(limit=35){
   const term=norm($('find04').value),where=$('where04').value
   selected=$('kind04').value
   const which=part({source:selected}),info=db.info[which]
   const rows=db.rows.filter(r=>{
    if(selected==='future'?(!['res_pending','res_grant'].includes(r.source)||r.revoked||!r.eta||r.eta<today):r.source!==selected)return false
    if(term&&!norm([title(r),r.address,r.notice].join(' ')).includes(term))return false
    if(where==='all')return true
    if(r.bbox){
     const [w,s,e,n]=r.bbox,b=L.latLngBounds([s,w],[n,e])
     return b.intersects(where==='map'?bounds:L.latLng(anchor[1],anchor[2]).toBounds(radiusM*2))
    }
    return where==='map'?bounds.contains(L.latLng(...r.g.coordinates.slice().reverse())):distance({g:[r.g]},anchor[1],anchor[2])<=radiusM
   }).sort(newest)
   $('note04').textContent=info?rows.length+' 筆獨立紀錄 · '+(info.fallback||Date.parse(today)-Date.parse(info.checked)>172800000?'沿用上次資料 ':'核對 ')+info.checked+'。'+(which==='notices'?'按最新刊憲日期排列。範圍按外框初選，須核對公告界線。':'不計入發展總數。預計日期不等於實際落成。'):'來源未通過核對，暫不開放。'
   $('show04').disabled=!rows.length||rows.length>120||which==='notices'
   $('show04').textContent=which==='notices'?'選擇公告查看界線':rows.length>120?'請縮窄至 120 筆內':'在地圖標示'
   $('show04').onclick=()=>{pop.close();hide();display(rows)}
   $('clear04').onclick=()=>{clear();pop.close()}
   $('rows04').innerHTML=rows.slice(0,limit).map((r,i)=>'<button class="drow" data-id="'+i+'"><b>'+esc(title(r))+'</b><small>'+esc(status(r))+' · '+esc(datum(r)||'日期未明')+(r.eta?' · 預計 '+esc(r.eta):'')+'</small></button>').join('')+(rows.length>limit?'<button id="next04">更多紀錄</button>':'')
   $('rows04').querySelectorAll('[data-id]').forEach(el=>el.onclick=()=>{pop.close();hide();display([rows[+el.dataset.id]],true)})
   if($('next04'))$('next04').onclick=()=>fill(limit+50)
  }
  host.querySelector('details').ontoggle=async e=>{
   if(!e.target.open)return
   const el=$('log04')
   try{history??=await asset('landlog');el.innerHTML=history.events.slice(-80).reverse().map(t=>'<p>'+esc(t.day+' · '+title(t.after.source?t.after:t.before)+' · '+({new:'新收錄',missing:'暫缺',delay:'延期',early:'提早',update:'修訂'})[t.kind]+' '+(t.before.eta||'')+' → '+(t.after.eta||''))+'</p>').join('')||'自首次收錄後暫無變化'}catch{el.textContent='變更紀錄暫缺'}
  }
  $('kind04').onchange=$('where04').onchange=$('find04').oninput=()=>fill()
  fill()
 }
 return {open,clear,focus:id=>display(db.rows.filter(v=>v.id===id),true)}
})()
