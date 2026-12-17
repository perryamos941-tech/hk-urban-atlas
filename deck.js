function initDeck(){
 const form=$('form'),side=$('side'),tabs=side.querySelector('.tabs'),box=$('epBox'),levels=['圖層','篩選','底圖']
 const extras={xpOn:'道路及地下工程',tdOn:'主要道路封線',eC:'噪音許可證',eE:'環境評估'}
 const paths=[
 'M3 20 9 4h6l6 16M12 6v3m0 3v3m0 3v3',
 'M3 19h18M6 19V4h3v15m0-14h10l2 3H9m9 0v6h-3',
 'M2 21h20M4 21V4h9v17m0-12h7v12M7 8h3m-3 4h3m-3 4h3m6-3h1m-1 4h1',
 'M2 9l10-6 10 6H2m3 3v6m5-6v6m4-6v6m5-6v6M2 21h20',
 'M3 10h18l-2-6H5Zm2 0v10h14V10m-9 10v-6h4v6',
 'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3ZM9 3v15m6-12v15',
 'M2 8h20v7H2Zm3 0V5m14 3V5M5 15v5m14-5v5M4 15l5-7m2 7 5-7m2 7 4-6',
 'M12 3 2 21h20ZM12 9v5m0 3v.2',
 'M3 10h4l5-5v14l-5-5H3Zm13-2q4 4 0 8m3-11q6 7 0 14',
 'M4 18Q1 5 20 4q1 18-14 14m-3 3 12-11'
 ]
 const city=[['道路及步行','rd rail walk noise'],['土地及基建','ce water'],['房屋及樓宇','ho ha de bd'],['公共建築','ac'],['發展中商場','mall'],['規劃申請','tp']].map(([s,ks])=>[s,ks.split(' ').filter(k=>keys.includes(k))])
 const svg=i=>'<svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[i]+'"/></svg>'
 const card=(id,s,i)=>'<button type="button" role="checkbox" data-deck="'+id+'" aria-checked="false">'+svg(i)+'<span>'+s+'<small class="count59" hidden></small></span><i></i></button>'
 const titles=['官方詳細','清晰街道','詳細混合','輕量地圖'],maps=['survey','vector','hybrid','simple']
 const preview=i=>'<svg viewBox="0 0 128 50" aria-hidden="true"><rect width="128" height="50" fill="'+['#f8f5ed','#eff2ec','#eff2ec','#fcf9ec'][i]+'"/><path fill="#b6dfed" d="M0 26Q37 22 52 50H0Z"/><path fill="#c4debb" d="M70 0h58v21L95 17Z"/>'+(i<3?'<path fill="'+(i?'#cdd6e1':'#c2c8db')+'" d="M12 1h19v13H12zm30 1h21v10H42zm32 32h21v13H74zm30-8h12v17h-12z"/>':'')+'<path d="M-4 16 130 27M20 56 95-5" stroke="'+(i?'#acbbc4':'#d7c49a')+'" stroke-width="8"/><path d="M-4 16 130 27M20 56 95-5" stroke="white" stroke-width="5"/>'+(i===2?'<path d="M8 32 59 39 112 7" stroke="#b77939" stroke-dasharray="4 2" fill="none"/>':'')+'</svg>'
 tabs.insertAdjacentHTML('afterbegin','<button id="filters30">篩選</button><button id="maps30">底圖</button>')
 tabs.prepend($('filter'));tabs.lastElementChild.textContent='重設'
 form.insertAdjacentHTML('afterbegin',`
 <section id="deck0"><div class="modes5"><button id="future5">未來發展</button><button id="impact5">近期影響</button><button id="study5">深入研究</button></div><div class="hd30"><strong>城市發展</strong><button id="all30"></button></div>
 <div class="grid30" id="cityGrid">${city.map(([s,a],i)=>a.length?card(i,s,i):'').join('')}</div>
 <small id="cityScope59"></small>
 <details id="sub30"><summary>個別發展類別及北部都會區</summary></details>
 <div id="fac511"></div>
 <div class="hd30" id="travel511"><strong>未來交通</strong></div><div id="railMenu"></div>
 <div class="hd30" id="planning511"><strong>土地及規劃</strong></div>
 <div id="plan44"><button type="button" id="planBrowse44" onclick="PlanEntry.go()">規劃申請及改劃　›</button><button type="button" id="planOn44" role="switch" aria-checked="false" onclick="PlanEntry.go('toggle')">參考地標</button></div>
 <button type="button" id="switch54" role="switch" aria-checked="true" onclick="Near54.toggle()">放大地圖時顯示地名規劃提示</button>
 <div id="landGroup511"><button type="button" class="land04" onclick="LandView.open(false)">土地、預售及收地公告　›</button></div>
 <div class="hd30" id="works511"><strong>工程及環境</strong><button id="workFilters">篩選 ›</button></div>
 <small id="eScope59" hidden></small><div class="grid30" id="extraGrid">${Object.keys(extras).map((k,i)=>card(k,extras[k],i+6)).join('')}</div>
 <button id="direct30" hidden></button><small id="status30" role="status"></small></section>
 <section id="deck1" hidden><h3>地區</h3><div id="areas30"><button>全港</button><button>目前畫面</button><button>我的附近</button></div>
 <div id="time30"><h3>道路工程時段</h3><div id="range30" hidden><input type="date" aria-label="工期由" id="xpFrom"><input type="date" aria-label="工期至" id="xpTo"></div></div>
 <div id="env30"></div><h3>發展項目</h3></section>
 <section id="deck2" hidden><div class="hd30"><strong>底圖風格</strong><button id="auto30">自動切換</button></div>
 <div class="grid30" id="preview30">${maps.map((m,i)=>'<button data-map="'+m+'">'+preview(i)+titles[i]+'</button>').join('')}</div>
 <small>風格示意圖 · 選取後可在地圖預覽</small>
 <label>外觀<select id="appearance30"><option value="auto">跟隨系統</option><option value="light">淺色</option><option value="dark">深色</option></select></label>
 <label>道路標籤<select id="label30"><option value="simple">簡潔 · 圖示</option><option value="normal" selected>標準 · 名稱</option><option value="full">詳細 · 名稱及日期</option></select></label>
 <label>工程填色濃度<input type="range" min="5" max="80" value="26" id="opacity30"></label>
 <label>繪圖效能<select id="quality30"><option value="auto">自動</option><option value="fast">流暢</option><option value="fine">高畫質</option></select></label>
 <small>實線為准許期內，虛線為未到准許期，灰色為已過期。紅色為主要道路封線。</small></section>`)
 railEntry.menu();Footprints.mount();window.Future56?.mount()
 const panels=levels.map((_,i)=>$('deck'+i)),[a,b,c]=panels
 const move=(parent,...ids)=>ids.forEach(id=>parent.append(typeof id==='string'?$(id):id))
 const row=$('toggle').parentNode
 move($('sub30'),row,'layers','northControl')
 move(a,'roadPanel','epLayers','alert','count')
 move(b,'areaBox');$('areas30').after($('areaBox'))
 move($('time30'),'worksOptions','xpOptions')
 $('xpTime').after($('range30'))
 move($('env30'),'cOptions','eOptions')
 $('cOptions').insertAdjacentHTML('afterbegin','<h3>噪音許可證</h3>')
 $('eOptions').insertAdjacentHTML('afterbegin','<h3>環境影響評估</h3>')
 move(b,box,'activity','dates','focus','ft','facNote','consentTools','planTools','advanced',phase.parentNode)
 move(c,'mapOptions',form.querySelector('.mode'),form.querySelector('.prefs7'))
 $('advanced').hidden=false
 $('roadPanel').querySelector('summary').textContent='道路設定、通告及關注'
 $('epLayers').querySelector('summary').textContent='環境設定及收藏'
 $('xpOptions').insertAdjacentHTML('beforeend','<details id="multi30"><summary>選擇多個工程類別</summary><div></div></details>')
 $('map').insertAdjacentHTML('afterend','<div id="chips30"></div>')
 Work59.mount()
 Fac511.mount()
 window.Land511?.mount()
 let current=0
 const buttons=[$('filter'),$('filters30'),$('maps30')]
 function page(n){
  current=n
  panels.forEach((p,i)=>{p.hidden=i!==n;buttons[i].setAttribute('aria-pressed',n===i)})
  form.scrollTop=0;sync()
 }
 buttons.forEach((el,i)=>el.onclick=()=>{if(mode)tab(0);page(i)})
 $('future5').onclick=()=>{window.reset();hide()}
 $('impact5').onclick=()=>{for(const k of ['xpOn','tdOn','eC'])if(!$(k).checked)$(k).click();page(0);form.scrollTop=$('extraGrid').getBoundingClientRect().top-form.getBoundingClientRect().top-42}
 $('study5').onclick=()=>PlanEntry.go()
 $('workFilters').onclick=()=>{page(1);if(!$('time30').hidden)form.scrollTop=$('time30').getBoundingClientRect().top-form.getBoundingClientRect().top}
 $('direct30').onclick=()=> $('worksList').click()
 $('all30').onclick=()=>{window.Future56?.mix();$('toggle').click()}
 const choices=['label30','opacity30','quality30'],key='atlas.layers.30'
 function save(){
  if(window.restoringLink59)return
  try{localStorage.setItem(key,JSON.stringify(Object.fromEntries([...choices,...Object.keys(extras)].map(k=>[k,extras[k]?$(k).checked:$(k).value]))))}catch{}
 }
 function sync(){
  window.Near54?.sync()
  let on=0
  for(const el of a.querySelectorAll('[data-deck]')){
   const k=el.dataset.deck,group=city[k]?.[1],count=group?.filter(id=>enabled.has(id)).length
   const v=group?count===group.length?true:count?'mixed':false:$(k).checked
   if(v)on++
   el.setAttribute('aria-checked',v);el.lastElementChild.textContent=v==='mixed'?'−':v?'✓':''
  }
  $('all30').textContent=enabled.size===keys.length?'全部關閉':'全部開啟'
  $('showAtlas').dataset.n=on+Number(railEntry.enabled())+Number(Footprints.enabled())+Number(!!window.Plan44?.active())+Number(!!window.Future56?.mask())+Number(!!window.Land511?.mask())
  const roads=$('xpOn').checked||$('tdOn').checked
  $('time30').hidden=$('direct30').hidden=!roads
  $('xpFrom').max=$('xpTo').value;$('xpTo').min=$('xpFrom').value
  $('range30').hidden=$('xpTime').value!=='custom'
  $('epHome').hidden=!city[2][1].some(k=>enabled.has(k))&&!$('epHome').value
  $('env30').hidden=!$('eC').checked&&!$('eE').checked
  for(const el of c.querySelectorAll('[data-map]'))el.setAttribute('aria-pressed',el.dataset.map===modeMap)
  $('auto30').setAttribute('aria-pressed',modeMap==='auto')
  $('appearance30').value=pref
  $('chips30').innerHTML=Object.keys(extras).filter(k=>$(k).checked).map(k=>'<button data-off="'+k+'">'+(k==='xpOn'&&Work59.selected()?Work59.text(Work59.selected()):extras[k])+' ×</button>').join('')+(roads&&$('xpTime').selectedIndex>0?'<button data-off="time">'+esc($('xpTime').selectedOptions[0].text)+' ×</button>':'')
  railEntry.chip();Footprints.sync();window.Plan44?.chip();window.Future56?.sync();window.Land511?.sync();Fac511.sync();status()
 }
 function counts(){
  if(!$('xpOn').checked)Work59.progress()
  const solo=$('deck0').classList.contains('solo56')
  const totals={}
  for(const r of shown)totals[r.category]=(totals[r.category]||0)+1
  $('cityScope59').textContent=solo?'城市發展暫藏':(anchor&&radiusM?(privateView||anchor[3]==='關注地區'?'所選位置':anchor[0])+' '+fmt(radiusM):viewBox?'指定畫面':zone.value||'全港')+' · 已開啟及定位的發展項目'
  const road=$('worksList').dataset,env=$('eRows').dataset
  $('eScope59').hidden=!$('eE').checked
  if($('eE').checked)$('eScope59').textContent=$('eOld').checked?'環評包括歷史及未配對紀錄':'環評只計現有項目，篩選可加入歷史紀錄'
  const n={xpOn:road.permits,tdOn:road.traffic,eC:env.cnp,eE:env.eia}
  for(const el of a.querySelectorAll('[data-deck]')){
   const k=el.dataset.deck,group=city[k]?.[1],node=el.querySelector('.count59')
   if(group){
    const ids=group.filter(id=>enabled.has(id))
    node.hidden=solo||!ids.length
    if(!node.hidden)node.textContent=ids.reduce((v,id)=>v+(totals[id]||0),0)+' 項'
   }else{
    node.hidden=!$(k).checked
    if(!node.hidden)node.textContent=n[k]||'載入中'
   }
  }
 }
 function status(){
  counts()
  $('direct30').textContent=window.Works?.enabled()?$('worksList').textContent+' ›':'載入工程…'
  $('status30').textContent=[...(!$('direct30').hidden?[$('worksStatus').textContent]:[]),...(!$('env30').hidden?[$('eStatus').textContent]:[])].filter(Boolean).join(' · ')
 }
 const delegate=e=>{
  const el=e.target.closest('button[data-deck],button[data-off]')
  if(!el)return
  const k=el.dataset.deck||el.dataset.off
  if(k==='time'){$('xpTime').selectedIndex=0;$('xpTime').dispatchEvent(new Event('change',{bubbles:true}));return}
  if(extras[k]){$(k).click();return}
  window.Future56?.mix()
  const ids=city[k][1],all=ids.every(x=>enabled.has(x))
  for(const x of ids)if(all)enabled.delete(x);else enabled.add(x)
  if(!city[2][1].some(x=>enabled.has(x)))$('epHome').value=''
  render()
 }
 a.addEventListener('click',delegate);$('chips30').onclick=delegate
 const obs=new MutationObserver(status)
 for(const k of ['worksList','worksStatus','eStatus','eRows','count'])obs.observe($(k),{childList:true})
 side.addEventListener('change',e=>{
  const k=e.target.id
  if(k==='xpOn'||k==='tdOn')ensureWorks().then(w=>{if(!w){$(k).checked=false;Work59.clear();Work59.progress('工程資料暫缺');sync();save()}})
  if(choices.includes(k)||extras[k])save()
  if(k==='quality30'){economical=quality()==='fast'||quality()==='auto'&&lightDevice;survey?.redraw();roads()}
  if(k==='appearance30')theme(e.target.value)
  if(choices.includes(k)||k==='xpFrom'||k==='xpTo')window.Works?.update()
  sync()
 })
 const quality=()=>$('quality30').value
 function setBase(m){chooseBase(m);sync()}
 $('auto30').onclick=()=>setBase('auto')
 $('preview30').onclick=e=>{const el=e.target.closest('[data-map]');if(el)setBase(el.dataset.map)}
 const areas=$('areas30').children
 areas[0].onclick=()=>{clearArea();zone.value='';boundary();home();render()}
 areas[1].onclick=()=>{clearArea();viewBox=map.getBounds();zone.value='';boundary();updateArea();render()}
 areas[2].onclick=()=>{hide();$('gps').click()}
 function reset(){window.Land511?.reset();window.Future56?.set(0,false);window.Plan44?.clear();Footprints.reset();for(const k of Object.keys(extras))$(k).checked=false;Work59.clear();save();page(0)}
 function clear(){for(const k of choices)$(k).value={label30:'normal',opacity30:'26',quality30:'auto'}[k];economical=lightDevice;reset()}
 try{
  const v=JSON.parse(localStorage.getItem(key))||{}
  for(const k of choices)if(typeof v[k]==='string'&&($(k).type==='range'||[...$(k).options].some(o=>o.value===v[k])))$(k).value=v[k]
  if(quality()!=='auto')economical=quality()==='fast'
  if(!location.hash)for(const k of Object.keys(extras))if(v[k]===true&&!$(k).checked)$(k).click()
 }catch{}
 function route(){if(/^#work=[A-Z0-9-]{1,24}$/.test(location.hash))ensureWorks().then(w=>w?.locate(location.hash.slice(6)))}
 addEventListener('hashchange',route);route();page(0)
 return {page,sync,reset,clear,quality}
}
