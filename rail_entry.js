window.railEntry=(()=>{
 const index=/*INDEX*/[]
 const enabled=()=>window.Rail?.enabled()||false
 let task
 const clean=s=>norm(s.replaceAll('綫','線').replaceAll('厦','廈')).replace(/[（()）／╱ -]/g,'').replace(/站$/,'')
 function go(action,...args){
  if(!task)task=new Promise((ok,bad)=>{
   const tag=document.createElement('script')
   tag.onload=()=>window.Rail?ok(window.Rail):bad(Error());tag.onerror=bad
   tag.src=rootURL+'rail.js?v='+assets.rail;document.body.appendChild(tag)
  }).catch(e=>{task=null;throw e})
  return task.then(api=>api[action](...args)).catch(()=>{alertText('鐵路資料暫未載入，請重試')})
 }
 function menu(){
  $('railMenu').innerHTML='<button id="railSwitch" role="switch" aria-checked="false"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="5" y="2" width="14" height="16" rx="4"/><path d="M5 11h14M12 3v8M8 14h2m4 0h2M9 18l-4 4m10-4 4 4"/></svg>未來鐵路<i></i></button><button id="railBrowse">路線及車站 ›</button>'
  $('railSwitch').onclick=()=>go('toggle')
  $('railBrowse').onclick=()=>go('list')
  chip()
 }
 function chip(){
  if(!$('railSwitch'))return
  $('railSwitch').setAttribute('aria-checked',enabled())
  if(!$('chips30'))return
  $('railChip')?.remove()
  if(enabled()){
   const b=document.createElement('button');b.id='railChip';b.textContent='未來鐵路 ×';b.onclick=()=>go('toggle')
   $('chips30').prepend(b)
  }
 }
 function render(term){
  window.Rail?.update()
  if(!mode)return
  const t=clean(term),hits=[],all=['铁路','地铁','港铁','未来铁路','车站'].includes(term)
  if(t&&t.length>=2){
   for(const [id,name,aliases,points,phase]of index){
    const match=points.find(([j,n,e,o])=>[n,e,o].some(x=>x&&clean(x)===t))
    if(all||match||[name,...aliases,...points.flatMap(p=>p.slice(1))].some(x=>x&&clean(x).includes(t)))hits.push([id,match?.[0],(match&&match[1]+'站'!==name?match[1]+'站 · ':'')+name+(phase==='open'?'（已通車）':''),match?110:clean(name)===t?100:clean(name).startsWith(t)?80:aliases.some(a=>clean(a)===t)?70:20])
   }
  }
  hits.sort((a,b)=>b[3]-a[3])
  if(all)hits.unshift(['browse',null,'全部未來鐵路及車站'])
  if(!hits.length&&!(!term&&(viewBox||anchor)))return
  const el=document.createElement('section');el.className='railSearch'
  if(!hits.length)hits.push(['',null,'附近未來車站 · 按直線距離排列'])
  for(const [id,j,label] of hits.slice(0,6)){
   const b=document.createElement('button');b.textContent='鐵路　'+label+' ›';b.onclick=()=>id==='browse'?go('list'):id?go('open',id,j,true):go('nearest');el.append(b)
  }
  $('results').prepend(el)
 }
 function route(){
  const m=location.hash.match(/^#rail=([a-z0-9_]{1,35})(?:\.(\d{1,3}))?$/)
  if(m)go('open',m[1],m[2]===undefined?undefined:Number(m[2]),true)
 }
 function start(){
  addEventListener('hashchange',route)
  if(location.hash.startsWith('#rail='))route()
  else if(!location.hash)try{if(localStorage.getItem('atlas.rail.on')==='1')go('toggle',true)}catch{}
 }
 return {menu,chip,enabled,go,render,start}
})()
