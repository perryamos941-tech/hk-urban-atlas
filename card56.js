// Stand-alone application cards use the verified public record. Never serialize
// a map centre, proposed geometry, user-entered labels, notes or search text.
window.Card56=(()=>{
 'use strict'
 const official='https://www.tpb.gov.hk/tc/application-search.html'
 const ink='#103940',sea='#006c60',paper='#ffffff',muted='#426269',mint='#93efd0'
 const font='"Arial","Noto Sans CJK HK","Noto Sans CJK TC","PingFang HK","Microsoft JhengHei",sans-serif'
 function parse(hash,verdict){
  if(typeof hash!=='string'||!hash.startsWith('#case56=')||hash.length>260)return null
  let s
  try{s=decodeURIComponent(hash.slice(8))}catch{return null}
  const m=/^([AY]\/[A-Z0-9/-]{1,70})(?:@(\d{4}-\d\d-\d\d)(?:~([a-z]+))?)?$/.exec(s)
  if(!m)return null
  const [,id,day,result]=m
  if(result&&!Object.hasOwn(verdict,result))return null
  if(day&&(!Number.isFinite(Date.parse(day))||new Date(day).toISOString().slice(0,10)!==day))return null
  return {id,day,result,hash}
 }
 function draw(d){
  const canvas=document.createElement('canvas')
  canvas.width=1200;canvas.height=1500
  const c=canvas.getContext('2d')
  function box(x,y,w,h,fill,r=0){c.fillStyle=fill;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()}
  function text(label,x,y,size,color=ink,weight=600,width=1060,align='left'){
   c.font=weight+' '+size+'px '+font
   c.textAlign=align;c.fillStyle=color;c.fillText(label,x,y,width)
  }
  // Keep enough room for the actual use titles, including multiple inferred uses.
  function lines(label,size,weight,width,count){
   c.font=weight+' '+size+'px '+font
   const a=['']
   // Keep lot numbers, parenthesized qualifiers and trailing punctuation together.
   const words=label.replace(/\s+/g,' ').trim().match(/(?:[(（][^()（）]{1,7}[)）]|[a-zA-Z0-9]{1,12}|.)[、，。；）)]*/gu)||[]
   for(const ch of words){
    if(c.measureText(a.at(-1)+ch).width>width){
     if(a.length===count){
      const line=Array.from(a.pop())
      while(line.length&&c.measureText(line.join('')+'…').width>width)line.pop()
      a.push(line.join('')+'…')
      break
     }
     a.push(ch)
    }else a[a.length-1]+=ch
   }
   return a
  }
  box(0,0,1200,1500,paper)
  box(0,0,1200,332,ink)
  for(let i=0;i<3;i++)box(62+19*i,[50,61,44][i],13,39,mint,3)
  text('HK URBAN ATLAS',135,83,37,mint,700)
  text('規劃申請 · 收錄至 '+d.through,1138,83,37,paper,600,570,'right')
  const title=lines(d.use,70,730,1060,2)
  title.forEach((s,i)=>text(s,60,(title.length===1?205:175)+i*72,title.length===1?76:66,paper,730))
  text(d.region+'  ·  第 '+d.section+' 條',62,301,39,mint)
  text('申請編號',64,409,43,muted)
  text(d.id,1138,414,62,ink,740,824,'right')
  box(56,463,1088,204,'#edf5f2',24)
  box(588,503,3,125,'#cadbd6')
  text('收錄的末次審議',96,535,40,muted)
  text(d.day,96,616,60,ink,720,460)
  text('審議結果',635,535,40,muted)
  const status=['no','withdraw','expired'].includes(d.result)?'#903915':['wait','check'].includes(d.result)?'#754091':sea
  text(d.decision,635,616,59,status,730,467)
  text('申請地址',62,758,44,ink,700)
  box(795,697,347,81,'#ffefd4',18)
  text('地盤位置待核',968,752,42,'#814810',710,300,'center')
  const address=lines(d.address,44,510,1070,3)
  address.forEach((s,i)=>text(s,62,847+i*63,44,ink,510,1070))
  box(59,1027,1082,3,'#d6e2df')
  text('掃碼查看本站紀錄',64,1106,49,sea,740,680)
  text('地名及地段不代表申請範圍',64,1170,42,ink,560,705)
  text('請按編號到城規會查閱原圖',64,1229,42,ink,560,705)
  text('www.tpb.gov.hk/tc/application-search.html',64,1283,31,muted,560,705)
  if(d.check)text(d.check,64,1346,32,d.partial?'#814810':muted,640,705)
  const code=qrcode(0,'M');code.addData(d.href);code.make()
  const n=code.getModuleCount(),step=Math.floor(330/(n+8))
  const x=Math.round(963-step*n/2),y=Math.round(1206-step*n/2)
  c.fillStyle=ink
  for(let i=0;i<n;i++)for(let j=0;j<n;j++)if(code.isDark(i,j))c.fillRect(x+j*step,y+i*step,step,step)
  box(0,1381,1200,119,'#eff4f2')
  text('非官方整理 · 現時效力待核 · 規劃決定不代表已動工或落成',60,1417,31,ink,690,1080)
  // Keep the complete data portal name together, even with wider CJK fonts.
  const credit=d.credit.includes(' · ')?d.credit.split(/ · (.*)/s,2):[d.credit]
  credit.forEach((s,i)=>text(s,60,(credit.length===1?1467:1453)+i*33,25,muted,530,1080))
  return canvas
 }
 async function show(r,verdict,through,credit,back,coverage={}){
  const [day,section,result]=r[4].at(-1),id=r[0]
  const href=rootURL+'#case56='+encodeURIComponent(id)+'@'+day+'~'+result
  // Keep the latest source check separate from the last included quarter and hearing.
  // It is a caption only, never part of a shared URL or comparison key.
  const checked=/^\d{4}-\d\d-\d\d$/.test(coverage.checked)?'檢查 '+coverage.checked:''
  const check=[checked,coverage.partial?'部分季度待核':''].filter(Boolean).join(' · ')
  const d={id,day,section,result,through,credit,href,check,partial:coverage.partial,decision:verdict[result],address:r[1],use:r[2].join('、')||'用途待核',region:r[3]==='待核實'?'地區待核':r[3]}
  const caption=['HK Urban Atlas · 規劃申請 '+id,d.region+' · '+d.use,d.address,
   '第 '+section+' 條 · 末次審議 '+day+' · '+d.decision,
   '資料截至 '+through+(check?' · '+check:'')+'。地盤位置待核。地名及地段不代表申請範圍。現時效力請向城規會核實，規劃決定不代表已動工或落成。',
   credit,'城規會查詢 '+official,href].join('\n')
  panel('規劃申請卡','<div id="card56" class="p44">'+
   '<button id="backCase56">‹ 返回申請詳情</button>'+
   '<div id="art56" hidden><img id="image56" width="1200" height="1500"><div class="pair44"><button id="sendCase56">分享圖片</button><a id="saveCase56" download>下載 PNG</a></div></div>'+
   '<small role="status" id="statusCase56">正在製作圖片…</small>'+
   '<div class="pair44"><button id="copyCase56">複製連結</button><button id="copyText56">複製文字</button></div>'+
   '<div id="manual56" hidden><textarea id="manualText56" readonly rows="4" aria-label="手動複製"></textarea></div>'+
   '<small>長地址在圖片上會節錄。QR Code 及連結開啟本站同一申請的最新收錄紀錄，內容或會更新。沒有加入地圖坐標或私人備註。</small>'+
   '<details><summary>核對分享內容及來源</summary><p id="captionCase56"></p><a target="_blank" rel="noopener noreferrer" href="'+official+'">城規會查詢 ↗</a></details></div>')
  const root=$('card56'),status=$('statusCase56'),image=$('image56'),save=$('saveCase56'),send=$('sendCase56')
  const live=()=>root.isConnected&&pop.open
  image.alt=[d.id,d.use,d.day,d.decision,'地盤位置待核','收錄至 '+through,check].filter(Boolean).join(' · ')
  $('captionCase56').textContent=caption
  $('backCase56').onclick=back
  async function copy(value){
   try{await navigator.clipboard.writeText(value);status.textContent='已複製'}
   catch{
    if(!live())return
    const field=$('manualText56')
    $('manual56').hidden=false;field.value=value;field.focus();field.select()
    status.textContent='請長按已選文字複製。'
   }
  }
  $('copyCase56').onclick=()=>copy(href)
  $('copyText56').onclick=()=>copy(caption)
  try{
   await document.fonts.ready
   if(!live())return
   const blob=await new Promise(ok=>draw(d).toBlob(ok,'image/png'))
   if(!live())return
   if(!blob)throw Error()
   const src=URL.createObjectURL(blob)
   const watch=new MutationObserver(()=>{if(!root.isConnected)dispose()})
   function closed(){if(!pop.open)dispose()}
   function dispose(){URL.revokeObjectURL(src);watch.disconnect();pop.removeEventListener('close',closed)}
   watch.observe(pop,{childList:true});pop.addEventListener('close',closed)
   save.href=src;image.src=src
   save.download='HK-Urban-Atlas-'+id.replaceAll('/','-')+'-'+day+'.png'
   send.onclick=async()=>{
    try{
     const file=new File([blob],save.download,{type:'image/png'})
     if(!navigator.canShare?.({files:[file]}))throw Error()
     await navigator.share({files:[file],title:'規劃申請 '+id})
    }catch(e){
     if(e.name!=='AbortError')status.textContent='未能直接分享，請下載 PNG 或複製連結。'
    }
   }
   $('art56').hidden=false;status.textContent=''
  }catch{status.textContent='未能製作圖片，仍可複製連結及文字。'}
 }
 return {parse,show}
})()
