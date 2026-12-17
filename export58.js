// PDF code and fonts are versioned local assets, loaded only after a request.
window.Export58=(()=>{
 'use strict'
 const html='<section id="pdf58" aria-label="匯出 PDF">'+
  '<div class="pick58"><select id="pdfScope58" aria-label="報告內容"><option value="all">工程及發展報告</option><option value="current">本類總覽及清單</option><option value="brief">只要本圖一頁</option></select>'+
  '<button id="pdfMake58" type="button">下載 PDF</button></div>'+
  '<small id="pdfHint58"></small><p id="pdfStatus58" role="status" aria-live="polite"></p>'+
  '<button type="button" id="pdfCancel58" hidden>取消製作</button>'+
  '<div class="grid41" id="pdfReady58" hidden><button type="button" id="pdfShare58">分享 PDF</button><a id="pdfSave58">另存 PDF</a></div></section>'
 const scripts=new Map()
 const address=name=>{
  const hash=assets[name]
  if(!/^[a-f0-9]{64}$/.test(hash))throw Error('version')
  return rootURL+name+'?v='+hash
 }
 function loadScript(name,entry){
  if(!scripts.has(name)){
   const task=new Promise((ok,no)=>{
    const script=document.createElement('script')
    script.src=address(name)
    script.integrity='sha256-'+btoa(String.fromCharCode(...assets[name].match(/../g).map(t=>parseInt(t,16))))
    const fail=()=>{clearTimeout(timer);script.remove();no(Error('script'))}
    const timer=setTimeout(fail,30000)
    script.onerror=fail;script.onload=()=>{clearTimeout(timer);if(window[entry])ok();else fail()}
    document.head.append(script)
   }).catch(e=>{scripts.delete(name);throw e})
   scripts.set(name,task)
  }
  return scripts.get(name)
 }
 async function font(){
  const name='pdf58.ttf',control=new AbortController()
  const timer=setTimeout(()=>control.abort(),30000)
  try{
   const response=await fetch(address(name),{signal:control.signal})
   if(!response.ok)throw Error('font')
   const bytes=await response.arrayBuffer()
   const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),n=>n.toString(16).padStart(2,'0')).join('')
   if(hash!==assets[name])throw Error('font')
   return new Uint8Array(bytes)
  }finally{clearTimeout(timer)}
 }
 let pending
 function assetsForPDF(){
  return pending??=Promise.all([font(),loadScript('pdf-lib58.js','PDFLib'),loadScript('fontkit58.js','fontkit'),loadScript('report58.js','Report58')])
   .then(([bytes])=>bytes).catch(e=>{pending=null;throw e})
 }
 // One clock reading per export, independent of filters and of the device timezone.
 function issued(ms=Date.now()){
  return {generatedAt:new Date(ms).toISOString(),generatedHK:new Date(ms+28800000).toISOString().slice(0,16).replace('T',' ')}
 }
 function mount(root,collect,live){
  const button=id=>root.querySelector('#pdf'+id+'58')
  const scope=button('Scope'),make=button('Make'),save=button('Save'),cancel=button('Cancel'),share=button('Share'),ready=button('Ready')
  const message=s=>button('Status').textContent=s
  let job=0,shot,link,file
  function stop(){
   job++;file=null
   if(link)URL.revokeObjectURL(link)
   link=null;save.removeAttribute('href')
   make.disabled=false;ready.hidden=true;cancel.hidden=true;message('')
  }
  function hint(){
   const both=scope.value==='all'
   let title=both?'兩類總覽及清單，沿用各自篩選。':scope.value==='brief'?'只收錄目前預覽。':'本類總覽及完整清單。'
   if(shot&&both){
    const v=shot.values
    if(v.permits||v.cnp){
     const time=root.querySelector('#time41')
     if(v.permits&&v.workMask)title+='挖掘按'+root.querySelector('#workKind59').selectedOptions[0].textContent+'。'
     title+='工程按'+(v.time==='custom'?v.a+' 至 '+v.b:'「'+time.selectedOptions[0].textContent+'」')+'。'
    }else title+=v.eia?'工程不列許可。':v.layer511&256?'工程只列斜坡。':'請先選工程圖層。'
    if(v.eia&&v.age510!=='all')title+='環評按'+Share55.eiaScope(v.age510,shot.d.t)+'。'
    if(v.layer511)title+='另列'+Land511.label(v.layer511)+'。'
   }
   button('Hint').textContent=title+'在本機製作，首次須連線。'
  }
  function reset(){stop();shot=null}
  scope.onchange=()=>{stop();hint()}
  cancel.onclick=()=>{stop();message('已取消製作。')}
  async function run(){
   if(!live()||!shot||make.disabled)return
   stop()
   const version=job,current=shot,ctx=shot.ctx,mode=scope.value,brief=mode==='brief',stamp=issued()
   const alive=()=>job===version&&live()&&shot===current
   const progress=s=>{if(alive())message(s)}
   make.disabled=true;cancel.hidden=false
   let stage='工具或中文字型'
   try{
    progress('載入 PDF 工具及中文字型…')
    const fontBytes=await assetsForPDF()
    if(!alive())return
    const parts=[]
    stage='報告資料'
    for(const dev of mode==='all'?[false,true]:[current.o.dev]){
     progress(dev?'整理發展及鐵路資料…':'整理工程及環評資料…')
     const same=dev===current.o.dev
     const o=brief?{...current.o}:{...current.values,dev,layout:'summary',page:0,wide:false,asOf:current.d.t,qrLabel:'掃碼看相同篩選'}
     if(!o.permits&&!o.cnp)o.time='now'
     if(ctx.restricted)o.qr=false
     o.pdfCover=o.layout==='summary'
     const source=same&&(brief||current.o.layout==='summary')?current.d:await collect(ctx,o,current.net)
     const d={...source,...stamp}
     if(!alive())return
     if(!d.signature)d.signature=Share55.stamp(d)
     const url=o.qr?Share55.encode(ctx,o,d,false):''
     if(url.length>460)o.qr=false
     const cover=async()=>{
      const canvas=Render55.draw(ctx,o,d,current.net,url)
      try{
       const blob=await new Promise(ok=>canvas.toBlob(ok,'image/png'))
       if(!blob)throw Error('PNG')
       return new Uint8Array(await blob.arrayBuffer())
      }finally{canvas.width=canvas.height=0}
     }
     parts.push({ctx,o,d,url:o.qr?url:'',cover,brief})
    }
    stage='PDF 排版'
    progress('正在製作 PDF…')
    const output=await Report58.generate({parts,fontBytes,progress,alive})
    if(!alive())return
    const name='HK-Urban-Atlas-'+(mode==='all'?'report':current.o.dev?'development':'works')+'-'+ctx.m+'m-'+current.d.t+(brief?'-summary':'')+'.pdf'
    const blob=new Blob([output],{type:'application/pdf'})
    if(typeof File==='function')file=new File([blob],name,{type:blob.type})
    link=URL.createObjectURL(blob);save.href=link;save.download=name;ready.hidden=false
    const warning=parts.some(p=>p.d.rail.status==='unavailable')?'鐵路資料暫缺。':''
    message('PDF 已備妥 · '+stamp.generatedHK+' HKT · '+(blob.size/1048576).toFixed(1)+' MB。'+warning+'未自動下載可按「另存 PDF」。')
    save.click()
   }catch(e){
    if(alive())message(/^請/.test(e?.message)?e.message:stage+'未能完成。請檢查連線再試，或選擇較小範圍。仍可下載 PNG。')
   }finally{if(alive()){make.disabled=false;cancel.hidden=true}}
  }
  make.onclick=run
  share.onclick=async()=>{
   const current=job
   if(!live()||!link)return
   try{
    if(!file||!navigator.share||!navigator.canShare?.({files:[file]}))throw Error('unsupported')
    await navigator.share({files:[file]})
    if(current===job)message('PDF 已交給系統分享。')
   }catch(e){if(current===job)message(e.name==='AbortError'?'已取消分享。':'未能直接分享，請先另存 PDF。')}
  }
  return {reset,run,ready:s=>{shot=s;hint()}}
 }
 return {mount,html,issued}
})()
