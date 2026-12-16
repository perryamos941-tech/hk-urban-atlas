// The map only asks for the planning module at neighbourhood scale.
// Keep this independent from the opt-in reference pins and project counters.
window.Near54=(()=>{
 const setting='atlas.locality.54',minZoom=13
 let enabled=true,compact=false,timer,serial=0,ready=false
 try{const v=localStorage.getItem(setting);enabled=v!=='off';compact=v==='compact'}catch{}
 const main=document.querySelector('main')
 const dock=document.createElement('div')
 dock.id='dock54';dock.hidden=true
 dock.innerHTML='<button type="button" id="expand54" hidden>地名規劃提示　⌃</button><section id="clues54" aria-label="附近地名相關規劃" hidden></section>'
 main.append(dock)
 const box=$('clues54'),mini=$('expand54')
 const canShow=()=>ready&&enabled&&!window.Future56?.mask()&&map.getZoom()>=minZoom
 function sync(){
  const button=$('switch54')
  if(button)button.setAttribute('aria-checked',String(enabled))
 }
 function save(){
  try{localStorage.setItem(setting,enabled?(compact?'compact':'on'):'off')}catch{}
  sync()
 }
 function dismiss(){
  serial++;clearTimeout(timer);dock.hidden=true
 }
 function header(){
  box.innerHTML='<div class="bar54"><b>地名相關規劃</b><span>未定位</span><button type="button" id="all54">全部 ›</button><button type="button" id="collapse54" aria-label="收起地名規劃提示">⌄</button></div><div id="short54"></div>'
  $('collapse54').onclick=()=>{compact=true;save();schedule(0);mini.focus({preventScroll:true})}
 }
 async function update(n){
  if(!canShow()||n!==serial)return
  const {lat,lng}=map.getCenter()
  try{
   const display=await PlanEntry.go('local54',lat,lng)
   if(!canShow()||n!==serial)return
   header();display($('short54'),$('all54'));dock.hidden=false
  }catch{
   if(n!==serial||!canShow())return
   header()
   $('all54').onclick=()=>PlanEntry.go()
   const retry=document.createElement('button')
   retry.textContent='地名提示未能載入，按此重試'
   retry.onclick=()=>schedule(0)
   $('short54').append(retry);dock.hidden=false
  }
 }
 function schedule(delay=175){
  dismiss()
  if(!canShow())return
  mini.hidden=!compact;box.hidden=compact
  if(compact){dock.hidden=false;return}
  const n=serial
  timer=setTimeout(()=>update(n),delay)
 }
 mini.onclick=()=>{compact=false;save();schedule(0)}
 function toggle(){
  enabled=!enabled;compact=false;save();schedule(0)
 }
 function start(){
  if(ready)return
  ready=true
  map.on('movestart',dismiss)
  map.on('moveend',()=>schedule())
  window.addEventListener('pageshow',()=>schedule())
  sync();schedule(400)
 }
 return {toggle,sync,start,schedule}
})()
