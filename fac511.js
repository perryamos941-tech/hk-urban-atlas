// Group bits are part of existing public facility links. Append new groups only.
window.Fac511=(()=>{
 'use strict'
 const groups=[
  ['安老及社福','安老院舍 長者中心 長者日間護理 長者居所 復康服務 社福 幼兒服務 青少年服務 社區設施'],
  ['教育','學校 幼稚園 幼兒教育 學生宿舍'],
  ['醫療','醫院 診所及健康中心 社區醫療大樓'],
  ['休憩及文康','公園及休憩用地 附屬休憩用地 體育設施 文化設施 圖書館'],
  ['街市及零售','街市 零售店舖 商場'],
  ['交通配套','行人交通 公共交通交匯處 公眾停車場']
 ]
 const values=new Map(),bits=new Map(),memo=new WeakMap()
 const valid=n=>Number.isInteger(n)&&n>=0&&n<(1<<groups.length)
 const active=()=>scopeMode==='amenity'
 const mask=()=>active()?values.get(ft.value)||0:0
 const label=v=>{
  const n=typeof v==='string'?values.get(v):v
  return n&&valid(n)?groups.filter((g,i)=>n&(1<<i)).map(g=>g[0]).join('、'):v&&typeof v==='string'?v:'所有民生設施'
 }
 // Reuse the validated select field for main links, watched areas and report QR.
 // Keep ordinary, exact facility names and the old "all" option unchanged.
 groups.forEach(([,tags],i)=>tags.split(' ').forEach(tag=>bits.set(tag,(bits.get(tag)||0)|(1<<i))))
 for(let n=1;n<(1<<groups.length);n++){
  const id='f511-'+n
  values.set(id,n)
  const option=new Option(label(n),id)
  option.hidden=true
  ft.add(option)
 }
 function flags(r){
  if(!memo.has(r))memo.set(r,Object.keys(r.facilities||{}).reduce((v,k)=>v|(bits.get(k)||0),0))
  return memo.get(r)
 }
 function matches(r,id){
  if(!r.facilities)return false
  const n=values.get(id)
  return n?!!(flags(r)&n):!id||Object.hasOwn(r.facilities,id)
 }
 function tags(r,id){
  const n=values.get(id)
  return Object.keys(r.facilities||{}).filter(k=>n?bits.get(k)&n:!id||k===id)
 }
 function set(n){
  if(!valid(n))throw Error('設施篩選無效')
  scopeMode=n?'amenity':'all'
  ft.value=n?'f511-'+n:''
 }
 function choose(n){
  if(n!==0){
   window.Future56?.mix()
   if(!enabled.size)enabled=new Set(keys)
   salesFilter.value=''
  }
  if(n===null){scopeMode='amenity';ft.value=''}
  else set(n)
  closeD();render()
 }
 // Only count eligible records once per group, even if several matching tags
 // or several locations belong to one development.
 let counts=[],total=0
 function pool(rows){
  const seen=new Set()
  counts=groups.map(()=>0)
  for(const r of rows){
   if(!r.facilities||!enabled.has(r.category)||!r.g.length||territoryPlan(r)||seen.has(r.pid))continue
   seen.add(r.pid)
   const f=flags(r)
   groups.forEach((g,i)=>{if(f&(1<<i))counts[i]++})
  }
  total=seen.size
 }
 function sync(){
  if(!$('facGrid511'))return
  const n=mask(),on=active(),name=label(ft.value)
  const all=$('facAll511'),hint=$('facHint511')
  all.setAttribute('aria-pressed',on&&!ft.value)
  $('facClear511').disabled=!on
  for(const b of $('facGrid511').children){
   const i=Number(b.dataset.fac511)
   b.setAttribute('aria-checked',!!(n&(1<<i)))
   b.lastElementChild.textContent=counts[i]
  }
  const solo=$('deck0').classList.contains('solo56')
  const prefix=solo?'城市發展暫藏。':!enabled.size?'點選設施會開啟城市發展。':''
  hint.textContent=prefix+(on?name+' · '+shown.length+' 筆已定位。':'目前範圍有 '+total+' 筆設施紀錄。')+'可多選，重疊項目只計一次。'
  $('facChip511')?.remove()
  if(on){
   const chip=document.createElement('button')
   chip.id='facChip511';chip.type='button'
   chip.textContent=(name.length>12?'設施 '+groups.filter((_,i)=>n&(1<<i)).length+' 類':name)+' ×'
   chip.setAttribute('aria-label','清除設施篩選 '+name)
   chip.onclick=()=>choose(0)
   $('chips30').prepend(chip)
  }
 }
 function mount(){
  $('fac511').innerHTML='<div class="hd30"><strong>未來社區設施</strong><button type="button" id="facAll511">全部設施</button><button type="button" id="facClear511">清除</button></div>'+
   '<div class="grid30" id="facGrid511" role="group" aria-label="未來社區設施，可多選">'+groups.map(([s,t],i)=>'<button type="button" role="checkbox" data-fac511="'+i+'" title="'+t.replaceAll(' ','、')+'"><span>'+s+'</span><i></i></button>').join('')+'</div>'+
   '<small id="facHint511" role="status"></small><button type="button" id="facDetail511">按個別設施篩選 ›</button><small>按發展資料分類，包含改建及擴建。附屬休憩用地未必向公眾開放。規劃申請另列。</small>'
  $('facGrid511').onclick=e=>{
   const b=e.target.closest('[data-fac511]')
   if(b)choose(mask()^(1<<Number(b.dataset.fac511)))
  }
  $('facClear511').onclick=()=>choose(0)
  $('facAll511').onclick=()=>choose(null)
  $('facDetail511').onclick=()=>{
   if(!active())choose(null)
   window.Deck.page(1);ft.focus({preventScroll:true});ft.scrollIntoView({block:'center'})
  }
  const nav=document.createElement('nav')
  nav.id='jump511';nav.setAttribute('aria-label','跳至圖層')
  for(const [id,s] of [['fac511','社區設施'],['travel511','交通'],['planning511','土地規劃'],['works511','工程環境']]){
   const b=document.createElement('button')
   b.type='button';b.textContent=s;b.setAttribute('aria-controls',id)
   b.onclick=()=>{
    const el=$(id)
    el.tabIndex=-1;el.focus({preventScroll:true})
    $('form').scrollTop+=el.getBoundingClientRect().top-$('form').getBoundingClientRect().top-4
   }
   nav.appendChild(b)
  }
  $('deck0').querySelector('.modes5').before(nav)
  sync()
 }
 pool(shown)
 return {matches,tags,mask,set,valid,label,pool,sync,mount}
})()
