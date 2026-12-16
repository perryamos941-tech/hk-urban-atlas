// Locality results never populate a project, radius counter, map pin or share card.
window.Local54=(()=>{
 let task
 const byTime=(a,b)=>b[4].at(-1)[0].localeCompare(a[4].at(-1)[0])||a[0].localeCompare(b[0])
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
 async function nearby(db,points,y,x,m=1000){
  if(!task)task=Names54.build(db.items,points,base.zones).catch(e=>{task=null;throw e})
  return (await task).around(y,x,m)
 }
 async function prepare(db,points,hooks,y,x){
  const groups=await nearby(db,points,y,x)
  const rows=[...new Map(groups.flatMap(g=>g.rows.map(r=>[r[0],r]))).values()].sort(byTime)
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
  panel('地名相關規劃','<div class="p44 local54"><div class="bar54"><strong>已審議 · 截至 '+esc(h.through)+'</strong><button type="button" id="global54">全港清單 ›</button></div>'+
   '<small>按地圖中心 1 公里內的地名及街名查找同區申請。地名相符不代表地盤在圈內，不計入附近項目。包括歷史及延期紀錄，部分季度待核。</small>'+
   '<div class="pair44"><select id="zone54" aria-label="地名或街名">'+opts(groups.map(g=>g.name),'全部地名')+'</select><select id="use54" aria-label="申請用途">'+opts(uses,'全部用途')+'</select></div>'+
   '<details id="refine54"'+(q.refine?' open':'')+'><summary>決定、日期及小型屋宇篩選</summary><label>末次審議結果<select id="state54"><option value="">全部結果</option>'+decisions+'</select></label><label>末次審議日期由<input id="since54" type="date"></label>'+
   '<label class="skip54"><input type="checkbox" id="exclude54">隱藏小型屋宇</label></details>'+
   '<div id="list54"></div>'+h.credit()+'</div>')
  $('global54').onclick=()=>PlanEntry.go()
  const place=$('zone54'),kind=$('use54'),since=$('since54'),state=$('state54'),skip=$('exclude54')
  place.value=q.name;kind.value=q.use;since.value=q.since;state.value=q.state;skip.checked=q.exclude
  function render(reset){
   if(reset)q.limit=35
   Object.assign(q,{name:place.value,use:kind.value,state:state.value,since:since.value,exclude:skip.checked})
   const a=(q.name?groups.find(g=>g.name===q.name).rows.slice().sort(byTime):rows).filter(r=>
    (!q.use||r[2].includes(q.use))&&(!q.exclude||!r[2].includes('小型屋宇'))&&(!q.state||r[4].at(-1)[2]===q.state)&&(!q.since||r[4].at(-1)[0]>=q.since))
   const box=$('list54')
   box.innerHTML='<h3 aria-live="polite">'+a.length+' 宗申請</h3>'+
    (a.length?a.slice(0,q.limit).map(h.row).join(''):'<p>沒有符合篩選的地名紀錄。其他申請可能只列地段編號。</p>')+
    (a.length>q.limit?'<button id="more54">再顯示 35 宗</button>':'')
   for(const b of box.querySelectorAll('[data-case]'))b.onclick=()=>{
    const top=pop.scrollTop
    q.refine=$('refine54').open
    h.detail(b.dataset.case,()=>list(groups,rows,h,q,top))
   }
   if($('more54'))$('more54').onclick=()=>{q.limit+=35;render(false)}
  }
  for(const el of [place,kind,state,since,skip])el.onchange=()=>render(true)
  render(false);pop.scrollTop=scroll
 }
 return {prepare,nearby}
})()
