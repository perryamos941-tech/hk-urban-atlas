// Search shortcut and lazy controller. No planning data request on initial map load.
window.PlanEntry=(()=>{
 let task
 function go(fn='open',...args){
  if(!task)task=new Promise((ok,bad)=>{
   const s=document.createElement('script')
   s.onload=()=>window.Plan44?ok(Plan44):bad(Error())
   s.onerror=bad;s.src=rootURL+'planning.js?v='+assets.planning_ui;document.body.append(s)
  }).catch(e=>{task=null;throw e})
  return task.then(m=>m[fn](...args)).catch(()=>alertText('規劃資料暫時未能載入，請重試'))
 }
 function search(t){
  if(!mode||near||reviewOnly||rail)return
  const special=/恒香|恆香|[ay]yl(19|263)$|hangheung/.test(t)
  if(!t&&quickKey!=='規劃')return
  const el=document.createElement('button')
  el.id='ps44';el.className='dmore'
  el.textContent=special?'恆香餅廠一帶 · 安老院及住宅改劃 ›':'查閱城規會申請與法定圖則 ›'
  el.onclick=()=>go('open',special&&/香|hangheung/.test(t)?'恆香':q.value.trim())
  if(quickKey==='規劃'){
   $('results').replaceChildren(el)
   const box=document.createElement('div');$('results').append(box)
   go('preview',box,t)
  }else if(special||/^[ay][a-z]+\d+$/.test(t))$('results').prepend(el)
  else $('results').append(el)
 }
 return {go,search}
})()
