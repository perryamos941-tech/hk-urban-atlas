// Load only the small, hash-verified release catalogue. Retry failed loads on demand.
window.Recovery513=(()=>{
 const reasons={timeout:'連線逾時',network:'連線中斷',gateway:'上游服務異常',rate_limit:'來源限制查詢次數',http:'來源未能處理查詢',response:'回應格式異常',schema:'資料欄位不符',validation:'資料未通過核對',service:'資料服務暫時出錯',partial:'資料不完整',budget:'已達本輪更新時限',unknown:'原因待核實'}
 const land={land_sale:'賣地',res_pending:'住宅預售待批',res_grant:'住宅預售已批',res_exit:'住宅預售拒絕或撤回',consent_cancel:'取消同意書',land_notice:'收地及填海等公告',lease:'契約修訂',exchange:'換地',slope:'政府斜坡加固'}
 let task
 function load(){
  return task??=asset('health5').then(d=>{
   if(!Array.isArray(d.sources))throw Error('health5')
   header(d)
   return d
  }).catch(e=>{task=null;header(null);throw e})
 }
 // Missing transport details must never imply that a layer synced successfully.
 function detail(d,r){
  const status=d?.recovery?.sources?.[r.id]||{}
  return {id:r.id,stale:r.stale||r.status==='fallback'||status.status==='fallback',
   checked:status.checked||r.checked||r.fetch,ok:status.ok||r.ok,next:status.next,
   reason:Object.hasOwn(reasons,status.reason)?reasons[status.reason]:reasons.unknown,
   failures:Number.isSafeInteger(status.failures)&&status.failures>1?status.failures:0}
 }
 function stale(d){
  const rows=new Map([...d.sources,...(d.inventory?.lines||[])].map(r=>[r.id,r]))
  for(const id of Object.keys(d.recovery?.sources||{}))if(!rows.has(id))rows.set(id,{id})
  return [...rows.values()].map(r=>detail(d,r)).filter(r=>r.stale)
 }
 function header(d){
  const badge=$('atlasState'),n=d?stale(d).length:0
  const label=late?'更新逾時':n||failed.length?'部分沿用舊資料':!d?'更新狀態待核':''
  badge.textContent=label||'HK Urban Atlas'
  badge.classList.toggle('delayed',!!label)
  badge.title=label?'在「更多」查看資料日期及覆蓋':''
 }
 // Match the map layer controls, independently of the number visible in the viewport.
 const opened=new Date(Date.now()+28800000).toISOString().slice(0,16).replace('T',' ')
 function selected(d,names){
  const ids=new Set()
  if(!$('deck0')?.classList.contains('solo56')&&scopeMode!=='planning'){
   for(const k of enabled){
    if(k==='ac'){ids.add('work');ids.add('plan')}
    else ids.add(k)
    if(k==='ho')ids.add('los')
   }
  }
  for(const [toggle,id] of [['north','north'],['eC','cnp'],['eE','eia'],['xpOn','permits']]){
   if($(toggle)?.checked)ids.add(id)
  }
  if(window.railEntry?.enabled?.())ids.add('rail-news')
  const mask=window.Land511?.mask()||0
  for(const [k,bit] of Object.entries(window.Land511?.bits||{}))if(bit&mask)ids.add(k)
  const time=value=>value?esc(String(value).slice(0,16).replace('T',' ')):'未列明'
  const rows=[...d.sources,...(d.inventory?.lines||[])].filter(r=>ids.has(r.id))
  if(!rows.length)return ''
  const lines=rows.map(r=>{
   const a=detail(d,r),name=esc(names[r.id]||land[r.id]||cats[r.id]?.[0]||r.id)
   return {stale:a.stale,html:'<p><b>'+name+'</b>'+(a.stale?' · 沿用上次資料':'')+'<br><small>最後成功 '+time(a.ok)+' · '+(land[r.id]?'紀錄至 ':'資料期 ')+time(r.period)+'</small></p>'}
  })
  const prior=lines.filter(x=>x.stale),other=lines.filter(x=>!x.stale)
  return '<article id="selected513"><b>已選圖層 · 香港時間</b><small>地圖開啟 '+opened+'</small>'+
   prior.map(x=>x.html).join('')+(other.length?'<details><summary>其他已選圖層（'+other.length+'）</summary>'+other.map(x=>x.html).join('')+'</details>':'')+'</article>'
 }
 function note(d,names){
  const items=stale(d)
  if(!items.length)return ''
  const time=value=>value?esc(String(value).slice(0,16).replace('T',' ')):'未有紀錄'
  const rows=items.map(r=>{
   const name=names[r.id]||land[r.id]||cats[r.id]?.[0]||r.id
   const count=r.failures?' · 連續 '+r.failures+' 次':''
   return '<li><b>'+esc(name)+'</b> · '+r.reason+count+
    '<small>上次成功　'+time(r.ok)+'<br>最近檢查　'+time(r.checked)+'<br>'+
    (r.next?'最早重試　'+time(r.next):'下次核對時間待定')+'</small></li>'
  })
  return '<details id="recovery513"><summary>'+items.length+' 類沿用上次資料<small>查看原因及重試時間</small></summary>'+
   '<small>香港時間 · 上次成功後可能有新紀錄。重試須等候排程，成功後才會更新。</small><ul>'+rows.join('')+'</ul></details>'
 }
 return {load,land,detail,note,selected,data:()=>load().then(d=>d.recovery||{},()=>({}))}
})()
