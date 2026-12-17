// Shared permit work types. IDs are stable positions in QR links; never reorder.
// The provider's title and the original primary class stay intact.
window.Work59=(()=>{
 'use strict'
 const names=Object.freeze({
  water:'水管',drain:'排水及污水',cable:'電纜及管道',road:'道路維修',surface:'路面重鋪',lift:'升降機',
  utility:'公用設施',trial:'試坑',walk:'行人路',pipe:'用途未明管道',restore:'修復缺陷',light:'街燈及設施',
  survey:'土地勘查',gas:'燃氣',power:'供電',slope:'斜坡',cover:'井蓋及框架',other:'其他挖掘'
 })
 const keys=Object.freeze(Object.keys(names)),urgent=1<<18,types=urgent-1
 const bits=Object.fromEntries(keys.map((id,i)=>[id,1<<i]))
 const cache=new WeakMap()
 function tags(r){
  if(cache.has(r))return cache.get(r)
  const raw=String(r.title||'').toUpperCase().replace(/\s+/g,' ')
  const ids=new Set([Object.hasOwn(names,r.cat)?r.cat:'other'])
  // Rainwater and wastewater pipes do not describe water supply lines.
  const supply=raw.replace(/\b(?:STORM|RAIN|WASTE|FOUL|SURFACE)\s*WATER\b/g,'')
  if(/\b(?:WATER\s*(?:MAINS?|PIPES?|SUPPLY)|(?:FW|SW) (?:MAINS?|PIPES?))\b/.test(supply))ids.add('water')
  if(/\b(?:DRAINS?|DRAINAGE|SEWERS?|SEWERAGE|SEWERANCE|SWD|STORM\s*WATER)\b/.test(raw))ids.add('drain')
  if(/\b(?:ROAD\s*WORKS?|ROAD (?:IMPROVEMENTS?|WIDENING))\b/.test(raw))ids.add('road')
  if(/\bUTILITIES\b/.test(raw))ids.add('utility')
  if(/\bCABLES?\b/.test(raw))ids.add('cable')
  const list=Object.freeze([...ids])
  cache.set(r,list)
  return list
 }
 function match(r,mask=0){
  if(mask&urgent&&r.kind!=='Emergency')return false
  return !(mask&types)||tags(r).some(id=>mask&bits[id])
 }
 function label(r){
  const a=tags(r)
  if(a.includes('water')&&a.includes('drain'))return /SEWER/.test(String(r.title).toUpperCase())?'水管及污水接駁':'水管及排水工程'
  return a.map(id=>names[id]).join('、')
 }
 function text(mask){
  const a=keys.filter(id=>mask&bits[id])
  return (mask&urgent?'緊急 · ':'')+(a.length?a.map(id=>names[id]).join('、'):'全部工種')
 }
 function count(rows){
  const sets=Object.fromEntries(keys.map(id=>[id,new Set()]))
  for(const r of rows)for(const k of tags(r))sets[k].add(r.id)
  return Object.fromEntries(keys.map(id=>[id,sets[id].size]))
 }
 let mask=0,observed=false
 const selected=()=>document.getElementById('xpOn')?.checked?mask:0
 const paths=[
  'M12 2C10 6 5 10 5 15a7 7 0 0 0 14 0C19 10 14 6 12 2ZM8 15q0 2 2 3',
  'M3 6q2-2 5 0t5 0t5 0t3 0M3 12q2-2 5 0t5 0t5 0t3 0M3 18q2-2 5 0t5 0t5 0t3 0',
  'M4 3v4m4-4v4M3 7h6v4H3ZM6 11v5a3 3 0 0 0 6 0V8a3 3 0 0 1 6 0v5M15 13h6v4h-6ZM16 17v4m4-4v4',
  'M3 20 9 4h6l6 16M12 6v3m0 3v3m0 3v2',
  'M3 5h18v14H3ZM3 12h18M8 5v7m8-7v7m-4 0v7',
  'M3 3h18v18H3ZM8 16V8m-2 2 2-2 2 2m6-2v8m-2-2 2 2 2-2'
 ]
 function card(id,i){
  const icon=i<6?'<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[i]+'"/></svg>':''
  return '<button type="button" role="checkbox" aria-checked="false" data-kind59="'+id+'">'+icon+'<span>'+names[id]+'</span><i>—</i></button>'
 }
 function paint(){
  const on=$('xpOn').checked,v=selected()
  $('allKinds59').setAttribute('aria-pressed',on&&!(v&types))
  $('clearKinds59').disabled=!on
  for(const b of $('types59').querySelectorAll('[data-kind59]'))b.setAttribute('aria-checked',Boolean(v&bits[b.dataset.kind59]))
  for(const box of $('multi30').querySelectorAll('input'))box.checked=!!(v&bits[box.value])
  $('urgent59').checked=!!(v&urgent)
  const single=keys.find(id=>bits[id]===v)
  $('mixed59').hidden=!v||!!single||v===urgent
  $('xpKind').value=single||(v===urgent?'urgent':v?'mixed':'')
  const more=keys.slice(6).filter(k=>v&bits[k]).length
  $('moreKinds59').querySelector('summary').textContent='其餘 12 類'+(more?' · 已選 '+more+' 類':'')
  $('active59').textContent=on?text(v):'未開啟 · 點選工種即顯示'
  $('multi30').querySelector('summary').textContent='多選工種 · '+(v&types?keys.filter(k=>v&bits[k]).length+' 類':'全部')
 }
 function set(v,on=true){
  mask=on?v:0
  const xp=$('xpOn')
  if(xp.checked!==on)xp.click()
  else window.Works?.update()
  paint()
  window.Deck?.sync()
 }
 function clear(){mask=0;paint();progress()}
 function snapshot(){
  const xpOn=!!document.getElementById('xpOn')?.checked,tdOn=!!document.getElementById('tdOn')?.checked
  const time=xpOn||tdOn?$('xpTime').value:'active'
  const custom=time==='custom'
  return {xpOn,tdOn,mask:selected(),time,from:custom?$('xpFrom').value:'',to:custom?$('xpTo').value:''}
 }
 // Set all controls synchronously so a delayed script can only read the latest hash.
 async function apply(state){
  window.Deck??=initDeck()
  const {xpOn,tdOn,time,from,to}=state
  $('xpOn').checked=xpOn;$('tdOn').checked=tdOn
  mask=xpOn?state.mask:0
  $('xpTime').value=time
  $('xpFrom').value=time==='custom'?from:''
  $('xpTo').value=time==='custom'?to:''
  paint();progress();window.Deck.sync()
  if(window.Works)window.Works.sync()
  else if(xpOn||tdOn){
   const hash=location.hash
   const w=await ensureWorks()
   if(location.hash!==hash)return
   if(!w){progress('工程資料暫缺');return}
   w.sync()
  }
 }
 function mount(){
  $('extraGrid').insertAdjacentHTML('afterend',
   '<div id="types59"><div class="hd30"><strong>道路及地下工程</strong><button type="button" id="allKinds59">全部工種</button><button type="button" id="clearKinds59">關閉</button></div>'+
   '<small id="scope59"></small><div class="grid30">'+keys.slice(0,6).map(card).join('')+'</div>'+
   '<details id="moreKinds59"><summary>其餘 12 類</summary><div class="grid30">'+keys.slice(6).map((id,i)=>card(id,i+6)).join('')+'</div></details>'+
   '<div class="pick59"><b id="active59"></b><b id="matches59" role="status"></b></div>'+
   '<small>按准許證號碼計算。工種按原文整理，可重疊。同證只計一次。</small></div>')
  const kind=$('xpKind'),multi=$('multi30').querySelector('div')
  for(const id of keys)kind.add(new Option(names[id],id))
  kind.add(new Option('只限緊急工程','urgent'))
  kind.insertAdjacentHTML('beforeend','<option id="mixed59" value="mixed" hidden disabled>多項篩選</option>')
  $('xpKind').after(Object.assign(document.createElement('label'),{innerHTML:'<input type="checkbox" id="urgent59">只限緊急工程'}))
  multi.innerHTML='<button type="button" id="allTypes">全部工種</button>'+keys.map(k=>'<label><input type="checkbox" value="'+k+'">'+names[k]+'</label>').join('')
  kind.addEventListener('change',()=>set(kind.value==='urgent'?urgent:bits[kind.value]||0))
  $('urgent59').onchange=()=>set((mask&types)|($('urgent59').checked?urgent:0))
  $('allTypes').onclick=$('allKinds59').onclick=()=>set(0)
  $('clearKinds59').onclick=()=>set(0,false)
  $('xpOn').addEventListener('change',()=>{if(!$('xpOn').checked)mask=0;paint();progress()})
  function choose(id){
   const next=mask^bits[id]
   set(next,!!next)
  }
  multi.onchange=e=>choose(e.target.value)
  $('types59').onclick=e=>{const b=e.target.closest('[data-kind59]');if(b)choose(b.dataset.kind59)}
  // Request the local permit index only when these controls are visible or a layer is active.
  if('IntersectionObserver' in window){
   const io=new IntersectionObserver(([e])=>{
    observed=e.isIntersecting
    if(observed&&$('xpOn').checked)ensureWorks().then(w=>w?w.update():progress('工程資料暫缺'))
   })
   io.observe($('types59'))
  }
  paint();progress()
 }
 function progress(error='',scope='',rows=null,shown=null){
  const place=radiusM&&anchor?(privateView||anchor[3]==='關注地區'?'所選位置':anchor[0])+' '+fmt(radiusM):viewBox?'指定畫面':'目前畫面'
  $('scope59').textContent=scope||place+' · '+$('xpTime').selectedOptions[0].textContent
  const nums=rows&&!error?count(rows):null
  for(const b of $('types59').querySelectorAll('[data-kind59]'))b.lastElementChild.textContent=nums?nums[b.dataset.kind59]:'—'
  $('matches59').textContent=error||(!nums&&!$('xpOn').checked?'':nums?(shown===null?'可選 '+new Set(rows.map(r=>r.id)).size:shown)+' 張':'載入中…')
 }
 return Object.freeze({keys,names,tags,match,label,text,count,selected,snapshot,apply,mount,clear,progress,visible:()=>observed&&$('xpOn').checked})
})()
