// Labels identify localities. Never use their coordinates as application locations.
window.Local54=(()=>{
 let task,hooks56
 const byTime=(a,b)=>b[4].at(-1)[0].localeCompare(a[4].at(-1)[0])||a[0].localeCompare(b[0])
 const distinct=groups=>[...new Map(groups.flatMap(g=>g.rows.map(r=>[r[0],r]))).values()].sort(byTime)
 const select=(group,use)=>group.rows.filter(r=>!use||r[2].includes(use))
 function suggestions(groups){
  const output=[]
  function add(use,byCount){
   let pick=null
   for(const group of groups){
    const n=select(group,use).length
    if(n&&(!pick||n>pick.n))pick={name:group.name,use,n}
    if(pick&&!byCount)break
   }
   if(pick)output.push(pick)
  }
  // Social uses with the most applications first within each use, then nearest housing.
  add('安老',true);add('住宅',false);add('學校',true);add('醫療',true);add('商場',false)
  for(const g of groups){
   if(output.length>=4)break
   if(!output.some(v=>v.name===g.name))output.push({name:g.name,use:'',n:g.rows.length})
  }
  return output
 }
 function index(db,points){
  if(!task)task=Names54.build(db.items,points,base.zones).catch(e=>{task=null;throw e})
  return task
 }
 async function nearby(db,points,y,x,m=1000){
  return (await index(db,points)).around(y,x,m)
 }
 async function index56(db,points,hooks){
  const groups=(await index(db,points)).groups56()
  hooks56=hooks
  return groups
 }
 const kinds57={name:'地名／街道',lot:'地段補充',door:'門牌補充',place:'區內地方',estate:'屋苑名稱',ambiguous:'同名待核',unknown:'尚欠線索'}
 const hasClue57=c=>!!c&&c.kind!=='ambiguous'&&c.kind!=='unknown'
 const groupKey=g=>JSON.stringify([g.name,g.district,g.kind])
 function explore57(area=''){
  const clues=window.Clues57?.current?.()
  if(!hooks56||!clues)return
  // A district list contains every distinct application, including records
  // without any searchable locality. No coordinates are carried into this list.
  list([],clues.rows.slice().sort(byTime),hooks56,{explore:true,area,text:'',source:'',name:'',use:'',since:'',state:'',exclude:false,limit:35,period:'all',hideEnded:false})
 }
 function open56(selection,use=''){
  if(!hooks56||!selection.length)return
  const groups=[...new Map(selection.map(g=>[groupKey(g),g])).values()].sort((a,b)=>a.name.localeCompare(b.name,'zh-HK'))
  const name=groups.length===1?groups[0].name:''
  list(groups,distinct(groups),hooks56,{name,use,since:'',state:'',exclude:false,limit:35,period:'all',hideEnded:false})
 }
 async function prepare(db,points,hooks,y,x){
  const groups=await nearby(db,points,y,x)
  const rows=distinct(groups)
  const choices=suggestions(groups)
  const open=(name='',use='')=>list(groups,rows,hooks,{name,use,since:'',state:'',exclude:false,limit:35})
  return function display(strip,all){
   all.onclick=()=>open()
   for(const entry of choices){
    const b=document.createElement('button')
    b.type='button';b.dataset.use54=entry.use
    const title=entry.name+' · '+(entry.use||'全部')+' '+entry.n+' 宗'
    b.setAttribute('aria-label',title);b.title=title
    b.innerHTML='<b>'+esc(entry.name)+'</b> <span>'+esc(entry.use||'全部')+' '+entry.n+' 宗</span>'
    b.onclick=()=>open(entry.name,entry.use)
    strip.append(b)
   }
   if(!choices.length){
    const b=document.createElement('button')
    b.type='button';b.textContent='未找到相符地名，查閱全港申請 ›'
    b.onclick=()=>PlanEntry.go()
    strip.append(b)
   }
  }
 }
 function list(groups,rows,h,q,scroll=0){
  const opts=(a,first)=>'<option value="">'+first+'</option>'+a.map(k=>'<option value="'+esc(k)+'">'+esc(k)+'</option>').join('')
  const uses=[...new Set(rows.flatMap(r=>r[2]))].sort()
  const decisions=Object.keys(h.verdict).map(d=>'<option value="'+d+'">'+esc(h.verdict[d])+'</option>').join('')
  const future=!!q.period,one=future&&groups.length===1
  const clues=future?window.Clues57?.current?.():null
  // A short name may occur in multiple districts or in more than one dictionary.
  const nByName=new Map()
  for(const g of groups)nByName.set(g.name,(nByName.get(g.name)||0)+1)
  const keys=new Map(groups.map(g=>[nByName.get(g.name)===1?g.name:g.name+' · '+g.district+' · '+kinds57[g.kind],g]))
  const intro=future?'<small class="notice56"><b>地盤位置待核</b>　'+(q.explore?'每宗只列一類主要線索。':'按'+(one?esc(groups[0].district):'所選 '+groups.length+' 個地名')+'及地址比對。')+'不計入附近項目或距離。包括歷史及延期紀錄，部分季度待核。'+(clues?.partial?'部分查找索引未能載入。':'')+'</small>':
   '<small>按地圖中心 1 公里內的地名及街名查找同區申請。地名相符不代表地盤在圈內，不計入附近項目。包括歷史及延期紀錄，部分季度待核。</small>'
  const dates=future?'<div id="period56" role="group" aria-label="末次審議日期"><button type="button" id="allDates56" data-period="all">全部</button><button type="button" id="recent56" data-period="recent">近 730 日</button><button type="button" id="early56" data-period="early">早期紀錄 · 效力待核</button></div>':''
  const locations=q.explore?
   '<select id="scope57" aria-label="推算分區">'+opts(Object.keys(base.zones).sort((a,b)=>a.localeCompare(b,'zh-HK')),'全港地區')+'</select>':
   '<select id="zone54" aria-label="地名或街名"'+(one?' disabled':'')+'>'+opts([...keys.keys()],'全部地名')+'</select>'
  const source=q.explore?'<select id="source57" aria-label="按主要查找線索篩選"><option value="">全部申請</option><option value="found">有查找線索</option>'+
   Object.entries(kinds57).map(([v,t])=>'<option value="'+v+'">'+t+'</option>').join('')+'</select>':''
  const browse=q.explore?'<button type="button" id="backAreas57">‹ 十八區</button>':clues?'<button type="button" id="searchAll57">全港申請 ›</button>':'<button type="button" id="global54">全港清單 ›</button>'
  const query=q.explore?'<input type="search" id="search57" aria-label="搜尋規劃申請" placeholder="地名、地段、門牌或編號" maxlength="150" autocomplete="off">':''
  const credits=clues?'<small id="sources57"><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">© OpenStreetMap contributors · ODbL</a>　<a href="https://data.gov.hk/tc-data/dataset/hk-dpo-als_01-als" rel="noopener noreferrer" target="_blank">政府地址資料</a></small>':''
  panel(q.explore?'未來規劃 · 搜尋申請':future?'未來規劃 · 地名相關申請':'地名相關規劃','<div class="p44 local54"><div class="bar54"><strong>已審議 · 截至 '+esc(h.through)+'</strong>'+browse+'</div>'+
   intro+query+'<div class="pair44">'+locations+'<select id="use54" aria-label="申請用途">'+opts(uses,'全部用途')+'</select></div>'+source+dates+
   '<details id="refine54"'+(q.refine?' open':'')+'><summary>決定、日期及小型屋宇篩選</summary><label>末次審議結果<select id="state54"><option value="">全部結果</option>'+decisions+'</select></label><label>末次審議日期由<input id="since54" type="date"></label>'+
   (future?'<label class="skip54"><input type="checkbox" id="hideEnded56">隱藏已拒絕、撤回或失效的紀錄</label>':'')+
   '<label class="skip54"><input type="checkbox" id="exclude54">隱藏小型屋宇</label></details>'+
   credits+'<div id="list54"></div>'+h.credit()+'</div>')
  if($('global54'))$('global54').onclick=()=>PlanEntry.go()
  if($('searchAll57'))$('searchAll57').onclick=()=>explore57()
  if($('backAreas57'))$('backAreas57').onclick=()=>Future56.districts()
  const place=$('zone54'),kind=$('use54'),since=$('since54'),state=$('state54'),skip=$('exclude54')
  const field=$('search57'),scope=$('scope57'),sourceFilter=$('source57')
  if(q.explore){
   field.value=q.text;scope.value=q.area;sourceFilter.value=q.source
   // Keep the visible rows and the return-to-list state in sync, even if
   // the user taps an existing result immediately after completing input.
   field.oninput=e=>{if(!e.isComposing)render(true)}
   field.oncompositionend=()=>render(true)
  }else place.value=q.name
  kind.value=q.use;since.value=q.since;state.value=q.state;skip.checked=q.exclude
  const buttons=future?$('period56').querySelectorAll('button'):[]
  if(future){
   const hide=$('hideEnded56')
   hide.checked=q.hideEnded
   hide.onchange=()=>{q.hideEnded=hide.checked;render(true)}
   for(const b of buttons)b.onclick=()=>{q.period=b.dataset.period;render(true)}
  }
  function render(reset){
   if(reset)q.limit=35
   Object.assign(q,{name:place?.value||'',use:kind.value,state:state.value,since:since.value,exclude:skip.checked})
   if(q.explore)Object.assign(q,{text:field.value,area:scope.value,source:sourceFilter.value})
   const words=q.explore&&q.text?h.terms(q.text):[]
   for(const b of buttons)b.setAttribute('aria-pressed',String(q.period===b.dataset.period))
   // Date is one filter only. A recent entry may still be deferred or closed.
   const cutoff=future?new Date(Date.parse(currentHK())-730*86400000).toISOString().slice(0,10):''
   const a=(q.name?keys.get(q.name).rows.slice().sort(byTime):rows).filter(r=>{
    if(q.explore){
     const clue=clues.byID.get(r[0])
     if(q.area&&r[3]!==q.area||words.length&&!h.match(r,words))return false
     if(q.source&&(q.source==='found'?!hasClue57(clue):clue.kind!==q.source))return false
    }
    const [day,,decision]=r[4].at(-1)
    return (!q.use||r[2].includes(q.use))&&(!q.exclude||!r[2].includes('小型屋宇'))&&(!q.state||decision===q.state)&&(!q.since||day>=q.since)&&
     (!q.hideEnded||!['expired','no','withdraw'].includes(decision))&&
     (q.period!=='recent'||day>=cutoff)&&(q.period!=='early'||day<cutoff)
   })
   const box=$('list54')
   const found=q.explore?a.reduce((n,r)=>n+Number(hasClue57(clues.byID.get(r[0]))),0):0
   box.innerHTML='<h3 aria-live="polite">'+a.length+' 宗申請'+(q.explore?' <small id="found57">'+found+' 宗有查找線索</small>':'')+'</h3>'+
    (a.length?a.slice(0,q.limit).map(h.row).join(''):future&&q.period==='recent'?'<p>未找到近期紀錄，可按「早期紀錄」查看較早的決定。</p>':q.explore?'<p>未有符合條件的申請。可放寬篩選或改用申請編號查找。</p>':'<p>沒有符合篩選的地名紀錄。其他申請可能只列地段編號。</p>')+
    (a.length>q.limit?'<button id="more54">再顯示 35 宗</button>':'')
   for(const b of box.querySelectorAll('[data-case]')){
    const c=clues?.byID.get(b.dataset.case)
    if(c){
     const note=document.createElement('small')
     note.className='clue57'
     note.textContent=kinds57[c.kind]+(c.label?' · '+c.label:'')
     b.append(note)
    }
    b.onclick=()=>{
     const top=pop.scrollTop
     q.refine=$('refine54').open
     h.detail(b.dataset.case,()=>list(groups,rows,h,q,top))
    }
   }
   if($('more54'))$('more54').onclick=()=>{q.limit+=35;render(false)}
  }
  for(const el of [place,kind,state,since,skip,scope,sourceFilter])if(el)el.onchange=()=>render(true)
  render(false);pop.scrollTop=scroll
 }
 return {prepare,nearby,index56,open56,suggestions,explore57,hasClue57}
})()
