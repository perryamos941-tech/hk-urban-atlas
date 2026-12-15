// On-demand export. Only public geometry and labels are drawn, never map screenshots.
window.Poster41=(()=>{
 const ink='#0b3439',green='#007569',blue='#2455bc',violet='#823e85',orange='#b34c16',white='#fff'
 const colors={ho:blue,ha:blue,bd:violet,rd:orange,walk:orange,permits:orange,cnp:violet,eia:green,rail:'#b0274c'}
 const iso=t=>new Date(t).toISOString().slice(0,10),DAY=86400000
 const modes={now:'目前有效',7:'未來 7 日',30:'未來 30 日',90:'未來 90 日',end:'7 日內到期',custom:'自訂日期'}
 const num=n=>n.toLocaleString('en-US')
 function range(k,t,a,b){
  const x=k==='custom'?a:t,y=k==='custom'?b:iso(Date.parse(t)+(k==='end'?7:(Number(k)||1)-1)*DAY)
  if(!x||!y||x>y||![x,y].every(s=>/^20\d\d-\d\d-\d\d$/.test(s)&&Number.isFinite(Date.parse(s))&&iso(Date.parse(s))===s))throw Error('請選擇正確日期，結束日不可早於開始日。')
  return {x,y,test:r=>!!r.start&&!!r.end&&r.start<=r.end&&r.start<=(k==='end'?t:y)&&r.end>=x&&(k!=='end'||r.end<=y)}
 }
 function state(r,t){
  const days=d=>(Date.parse(d)-Date.parse(t))/DAY
  return r.end<t?'已結束':r.start>t?days(r.start)+' 日後開始':r.end===t?'今日到期':'尚餘 '+days(r.end)+' 日'
 }
 function mapLink([name,y,x],r){
  const obj={a:[Array.from(name).slice(0,38).join(''),y,x],r}
  return location.href.split(/[?#]/)[0]+'#atlas='+btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(obj)))).replaceAll('+','-').replaceAll('/','_')
 }
 // Independent requests share hash-verified caches but cannot abort visible map requests.
 async function roads([,y,x],m){
  const cells=[],seen=new Map(),indexes=new Map(),s=40
  if(!base.roadDate||m>5000)return []
  for(let i=Math.floor((x-m/52000)*s);i<=Math.floor((x+m/52000)*s);i++)
   for(let j=Math.floor((y-m/80000)*s);j<=Math.floor((y+m/80000)*s);j++){
    const n='net'+Math.floor(i/4)+'_'+Math.floor(j/4)
    if(assets[n])cells.push([n,'g40_'+i+'_'+j])
   }
  await Promise.all(Array.from({length:4},async()=>{
   while(cells.length){
    const [n,file]=cells.pop()
    if(!indexes.has(n))indexes.set(n,asset(n))
    const hashes=await indexes.get(n)
    if(hashes[file])for(const row of (await getAsset(file,hashes,rootURL)).lines)seen.set(row[0],row)
   }
  }))
  return [...seen.values()]
 }
 const counts=list=>{const out=new Map();for(const v of list)out.set(v,(out.get(v)||0)+1);return [...out].sort((a,b)=>b[1]-a[1])}
 // Keep stand-alone PNGs and text copies attributable even without a QR code.
 function credits({center,rows},o){
  const providers=new Set()
  if(center[3]==='屋苑／地標')providers.add('數字政策辦公室')
  if(center[3]==='行政區')providers.add('民政事務總署')
  if(o.dev){
   for(const r of rows){
    const name=meta.policies?.[r.origin]?.provider
    if(name)providers.add(({房協:'香港房屋協會',房委會:'香港房屋委員會'})[name]||name)
   }
   if(o.rail){providers.add('路政署');providers.add('政府新聞處')}
  }else{
   if(o.permits)providers.add('路政署')
   if(o.cnp||o.eia)providers.add('環境保護署')
  }
  return [
   '資料來源　香港特別行政區政府 · DATA.GOV.HK · CSDI　｜　知識產權屬政府、香港房屋協會（HKHS）及相關機構',
   '非官方整理'+(providers.size?'　｜　資料提供機構　'+[...providers].join('、'):''),
   '© OpenStreetMap contributors · ODbL 1.0 · openstreetmap.org/copyright'
  ]
 }
 async function collect(ctx,o){
  const {center:[,y,x],m,rows,load,local,roadNames}=ctx
  const t=currentHK(),period=range(o.dev||(!o.cnp&&!o.permits)?'now':o.time,t,o.a,o.b),records=[],sources=[],legend=[]
  const project=r=>({name:r.title,g:r.g,c:colors[r.category]||green,sub:r.period?(r.origin==='de'?'供地 ':'預計落成 ')+r.period:stageName(r)})
  const groups=r=>({ho:'房委會',ha:'房協',bd:'樓宇',rd:'道路',walk:'行人設施',ce:'基建',de:'供地',ac:'公共建築'})[r.category]||'其他'
  let title,subtitle,metric,stats=[],detail=[],note
  if(o.dev){
   const housing=rows.filter(r=>['ho','ha'].includes(r.origin)&&Number.isInteger(r.flats)&&r.flats>0)
   const units=housing.reduce((n,r)=>n+r.flats,0)
   const dated=rows.filter(r=>r.period&&r.origin!=='de'),land=rows.filter(r=>r.period&&r.origin==='de')
   const facilities=counts(rows.flatMap(r=>Object.keys(r.facilities||{})))
   title='未來發展圖';metric=rows.length+' 項'
   subtitle=ctx.filter+'　·　資料 '+day
   stats.push('預計落成 '+dated.length+' 項　供地 '+land.length+' 項　年期待定 '+(rows.length-dated.length-land.length)+' 項')
   if(o.units&&housing.length)stats.push('房委會／房協已披露 '+housing.length+' 項，約 '+num(units)+' 伙')
   if(o.fac&&facilities.length)stats.push(facilities.slice(0,3).map(([k,n])=>k+' '+n+' 項').join(' · '))
   for(const [name,n]of counts(rows.map(groups)))legend.push([name,n,project(rows.find(r=>groups(r)===name)).c])
   for(const r of rows)records.push(project(r))
   const byYear=counts(dated.map(r=>r.period)).sort((a,b)=>a[0].localeCompare(b[0]))
   if(o.timeline)for(const [year,n] of byYear){
    const list=dated.filter(r=>r.period===year),h=housing.filter(r=>list.includes(r))
    detail.push({name:year+'　預計落成 '+n+' 項'+(o.units&&h.length?'  ·  房屋約 '+num(h.reduce((v,r)=>v+r.flats,0))+' 伙':''),sub:list.map(r=>r.title).join('、'),c:blue})
   }
   if(!detail.length)detail=records.slice()
   sources.push('發展 '+meta.checked.slice(0,10))
   note='不含規劃地標及未定位申請。年期為預測，鐵路另列。'
  }else{
   title='工程影響圖'
   subtitle=o.permits||o.cnp?modes[o.time]+'　·　'+period.x+(period.y===period.x?'':' 至 '+period.y):'環評登記紀錄 · 包括歷史資料'
   if(!o.permits&&!o.cnp&&!o.eia)throw Error('請至少選擇一個工程圖層。')
   const sets=await Promise.all(['permits','cnp','eia'].filter(k=>o[k]).map(async k=>[k,await local(k,y,x,m,period.test),await load(k)]))
   for(const [k,batch,source]of sets){
    const name={permits:'挖掘准許證',cnp:'噪音許可證',eia:'環評'}[k]
    sources.push(name+' '+(source.ok||source.checked).slice(0,10))
    legend.push([name,batch.length,colors[k]])
    for(const r of batch){
     const sections=(r.sections||[r]).slice().sort((a,b)=>a.end.localeCompare(b.end)||a.start.localeCompare(b.start))
     const one=sections[0],extra=new Set(sections.map(s=>s.start+s.end)).size
     const desc=k==='permits'?(roadNames[one.cat]||'挖掘工程'):k==='cnp'?r.kind||'施工噪音':r.title||r.en
     const sub=k==='eia'?'登記 '+(r.reg?.match(/\d{4}$/)?.[0]||'年份未列')+' · '+r.status+' · 無有效期資料':
      (k==='permits'?'工期 ':'有效期 ')+one.start+' 至 '+one.end+' · '+state(one,t)+(extra>1?'（另有分段）':'')
     records.push({name:(k==='eia'?r.reg||r.id:r.id)+'　'+desc,g:r.g||[{type:'Point',coordinates:[r.x,r.y]}],c:colors[k],sub,k,order:one.end||'9999',sections})
    }
   }
   records.sort((a,b)=>a.order.localeCompare(b.order)||a.name.localeCompare(b.name))
   const permits=records.filter(r=>r.k!=='eia').length
   metric=records.length+' 筆'
   stats=['工期或有效期符合 '+permits+' 筆'+(o.eia?'　環評另列 '+(records.length-permits)+' 筆':''),'按證號去重，列最早到期分段。基準日 '+t]
   const first=['permits','cnp','eia'].map(k=>records.find(r=>r.k===k)).filter(Boolean)
   detail=first.concat(records.filter(r=>!first.includes(r)))
   note='准許證不代表實際施工。環評含歷史紀錄，不套用日期。跨區未定位紀錄不計。'
  }
  if(o.dev&&o.rail){
   const [g,n]=await Promise.all([load('rail-osm'),load('rail-news')])
   const names=new Set()
   for(const [id,v]of Object.entries(g.layers)){
    const r=n.rows[id];if(!r||['done','cancelled','withdrawn'].includes(r.phase))continue
    const gs=[...Object.values(v.tracks).map(coordinates=>({type:'LineString',coordinates})),...v.points.map(p=>({type:'Point',coordinates:p.p}))]
    if(gs.length&&distance({g:gs},y,x)<=m){
     names.add(r.name);records.push({name:r.name,g:gs,c:colors.rail,sub:'鐵路示意 · '+(r.year||'待定')})
    }
   }
   legend.push(['鐵路示意',names.size,colors.rail]);stats.push('鐵路示意 · '+([...names].join('、')||'此範圍未有走線'))
  }
  return {t,title,metric,subtitle,stats,detail,records,legend,note,sources,period,credits:credits(ctx,o)}
 }
 function draw(ctx,o,d,network,url){
  const wide=o.wide,W=wide?1920:1200,H=wide?1080:1500,canvas=document.createElement('canvas')
  canvas.width=W;canvas.height=H
  const c=canvas.getContext('2d'),{center:[name,y,x],m}=ctx
  function box(a,b,w,h,col,r=0){c.fillStyle=col;c.beginPath();c.roundRect(a,b,w,h,r);c.fill()}
  function dot(a,b,r,col){c.fillStyle=col;c.beginPath();c.arc(a,b,r,0,Math.PI*2);c.fill()}
  function line(a,b,u,v,col,w){c.beginPath();c.moveTo(a,b);c.lineTo(u,v);c.lineWidth=w;c.strokeStyle=col;c.stroke()}
  function txt(val,a,b,max,size,col=ink,weight=600,align='left'){
   c.font=weight+' '+size+'px Arial,"Noto Sans CJK HK","PingFang HK","Microsoft JhengHei",sans-serif'
   c.textAlign=align;c.fillStyle=col
   let t=String(val).replace(/\s+/g,' ')
   if(c.measureText(t).width>max){
    const arr=Array.from(t);let left=0,right=arr.length
    while(right-left>1){const mid=(left+right)>>1;if(c.measureText(arr.slice(0,mid).join('')+'…').width<=max)left=mid;else right=mid}
    t=arr.slice(0,left).join('')+'…'
   }
   c.fillText(t,a,b,max)
  }
  box(0,0,W,H,'#fbfcfa')
  box(0,0,W,172,ink)
  for(let i=0;i<3;i++)box(42+i*15,i===1?37:29,12,33,'#8ae8c9',3)
  txt('HK URBAN ATLAS',102,59,405,31,'#b4efdc',700)
  txt(d.title+'   /   '+d.t,W-44,59,W-540,30,'#d3eee8',600,'right')
  txt(name,40,139,W-567,60,white,700)
  txt(fmt(m)+' 內',W-345,136,180,37,'#cff3e8',600,'right')
  txt(d.metric,W-44,138,280,54,'#86ebc9',700,'right')
  const mapW=wide?1050:W,top=172,mapH=wide?666:o.layout==='map'?810:o.layout==='analysis'?472:584
  const cx=mapW/2,cy=top+mapH/2,R=mapH/2-36,scale=R/m,[u,v]=grid04(x,y)
  const pt=([a,b])=>{const [i,j]=grid04(a,b);return [cx+(i-u)*scale,cy+(v-j)*scale]}
  c.save();c.beginPath();c.rect(0,top,mapW,mapH);c.clip()
  box(0,top,mapW,mapH,'#edf3ee')
  const ways=[0,1,2,3,4].map(()=>new Path2D())
  for(const [,kind,,, ,coords] of network){
   if((m>1700&&kind===2)||(m>3200&&kind===3))continue
   const path=ways[kind];coords.forEach((p,i)=>path[i?'lineTo':'moveTo'](...pt(p)))
  }
  for(const [k,col,w]of [[2,'#d3dfd7',1.6],[3,'#d1ded8',5],[3,white,3],[4,'#c1cec8',11],[4,white,8],[1,'#8c9e9d',5],[1,white,2]]){
   c.lineWidth=w*Math.min(1.2,Math.max(.46,1000/m));c.strokeStyle=col;c.setLineDash(k===1&&w===2?[7,7]:[]);c.stroke(ways[k])
  }
  c.setLineDash([]);dot(cx,cy,R,'#05846c12');c.lineWidth=4;c.strokeStyle=green;c.setLineDash([11,8]);c.stroke();c.setLineDash([])
  const positions=[],used=[],inside=(a,b)=>Math.hypot(a-cx,b-cy)<=R+.2
  c.save();c.beginPath();c.arc(cx,cy,R+1,0,2*Math.PI);c.clip()
  for(const rec of d.records){
   const points=[]
   function trace(coords){
    const path=new Path2D()
    coords.forEach((z,i)=>{const p=pt(z);if(inside(...p))points.push(p);path[i?'lineTo':'moveTo'](...p)})
    c.lineWidth=rec.c===colors.rail?6:5;c.strokeStyle=rec.c;c.stroke(path)
   }
   for(const g of rec.g){
    const z=g.coordinates
    if(g.type==='Point')points.push(pt(z))
    else if(g.type==='MultiPoint')points.push(...z.map(pt))
    else if(g.type==='LineString')trace(z)
    else if(g.type==='MultiPolygon')z.forEach(a=>a.forEach(trace))
    else z.forEach(trace)
   }
   points.sort((a,b)=>Math.hypot(a[0]-cx,a[1]-cy)-Math.hypot(b[0]-cx,b[1]-cy))
   const pos=points.find(p=>inside(...p))
   if(pos)positions.push({rec,pos})
  }
  c.restore()
  const r=d.records.length>40?7:12
  for(const {pos:[a,b],rec}of positions){dot(a,b,r+3,white);dot(a,b,r,rec.c)}
  const obstacles=[[cx-115,cy-82,230,100],[mapW-100,top,100,125],[0,top+mapH-100,208,100]]
  const overlaps=(a,b,w,h,[l,t,i,j])=>a<l+i&&a+w>l&&b<t+j&&b+h>t
  const capacity=o.layout==='map'?6:4
  const focus=d.detail.slice(o.page*capacity,(o.page+1)*capacity)
  const candidates=o.dev?positions.slice().sort((a,b)=>+(b.rec.c===blue)-+(a.rec.c===blue)):positions.filter(t=>focus.includes(t.rec))
  for(const {pos:[a,b],rec}of candidates){
   if(used.length>=capacity)break
   const w=256,h=70
   let chosen
   for(const sign of [a>=cx?1:-1,a>=cx?-1:1]){
    for(const dy of [0,-93,93,-175,175]){
     const l=sign===1?mapW-w-22:22,t=Math.max(top+12,Math.min(top+mapH-h-12,b-h/2+dy))
     if(obstacles.some(z=>overlaps(l-8,t-8,w+16,h+16,z))||positions.some(({pos:[i,j]})=>overlaps(l-15,t-15,w+30,h+30,[i,j,1,1])))continue
     chosen=[l,t,sign===1?l:l+w];break
    }
    if(chosen)break
   }
   if(!chosen)continue
   const [l,t,end]=chosen
   line(a,b,end,t+35,white,5);line(a,b,end,t+35,rec.c,2)
   box(l,t,w,h,white,11);box(l,t,6,h,rec.c,3)
   txt(rec.name,l+16,t+29,w-26,rec.k==='cnp'?20:23,ink,700)
   txt(o.dev?rec.sub:rec.k==='eia'?rec.sub:state(rec.sections[0],d.t),l+16,t+56,w-25,20,rec.c)
   obstacles.push([l,t,w,h]);used.push(rec)
  }
  dot(cx,cy,18,white);dot(cx,cy,14,ink);dot(cx,cy,5,white)
  box(cx-110,cy-77,220,50,ink,11);txt(name,cx,cy-42,202,27,white,700,'center')
  txt('N',mapW-50,top+43,55,26,ink,700,'center')
  line(mapW-50,top+56,mapW-50,top+94,ink,4);line(mapW-60,top+74,mapW-50,top+55,ink,4);line(mapW-40,top+74,mapW-50,top+55,ink,4)
  box(18,top+mapH-86,R/2+32,72,white,9);txt(fmt(m/2),34+R/4,top+mapH-51,R/2,22,ink,600,'center')
  line(34,top+mapH-32,34+R/2,top+mapH-32,ink,4)
  c.restore()
  const ly=top+mapH
  box(0,ly,mapW,80,'#e2f0ec')
  const categories=d.legend.filter(g=>g[2]!==colors.rail)
  const groups=categories.slice(0,4)
  if(categories.length>4)groups[3]=['其他',categories.slice(3).reduce((n,a)=>n+a[1],0),ink]
  if(o.dev&&o.rail)groups.push(['另列鐵路',d.legend.at(-1)[1],colors.rail])
  const dx=(mapW-48)/Math.max(1,groups.length)
  groups.forEach(([s,n,color],i)=>{dot(42+i*dx,ly+40,10,color);txt(s+' '+n,62+i*dx,ly+50,dx-38,26)})
  if(!network.length)txt(m>5000?'大範圍位置示意':'位置示意 · 街道底圖暫缺',32,top+40,380,22)
  const left=wide?1090:38,right=wide?W-40:W-36,body=wide?214:ly+121
  const qr=o.qr?wide?248:238:0,space=right-left-(wide?0:qr)
  const foot=H-132,qrY=foot-qr/2-62
  txt(d.subtitle,left,body,space,o.dev?28:26,green,700)
  const stats=o.layout==='map'?d.stats.slice(0,1):d.stats
  stats.forEach((s,i)=>txt(s,left,body+44+i*38,space,i?26:28,ink,i?500:700))
  const sy=body+stats.length*38+24
  if(o.layout!=='map'){
   const avail=(wide&&qr?qrY-qr/2-10:foot-26)-sy
   const step=Math.min(95,avail/4)
   for(const [i,z]of focus.entries()){
    const b=sy+i*step
    box(left,b+4,5,step-9,z.c,2)
    txt(z.name,left+17,b+step*.43,space-22,Math.min(30,step*.39),ink,700)
    txt(z.sub,left+17,b+step*.86,space-23,Math.min(25,step*.36),'#426460',500)
   }
   if(!focus.length)txt('範圍內沒有符合條件的紀錄',left,sy+48,space,27)
  }
  if(o.qr){
   const code=qrcode(0,'M');code.addData(url);code.make()
   const n=code.getModuleCount(),sz=Math.floor(qr/(n+8)),a=right-qr/2,b=qrY
   box(a-qr/2,b-qr/2,qr,qr,white)
   for(let i=0;i<n;i++)for(let j=0;j<n;j++)if(code.isDark(i,j))box(Math.round(a+(j-n/2)*sz),Math.round(b+(i-n/2)*sz),sz,sz,ink)
   txt('掃碼看最新範圍',a,b+qr/2+22,qr,22,green,700,'center')
  }
  const note=d.detail.length>4&&o.layout!=='map'?'節錄 '+(o.page*4+1)+'–'+Math.min(o.page*4+4,d.detail.length)+'／'+d.detail.length+'　':''
  txt(note+d.note,38,foot,W-76,21,'#3b5c57',500)
  txt('資料快照　'+d.sources.join('　')+'　·　半徑按直線距離，圖示可重疊',38,foot+28,W-76,20,'#476360',500)
  // Use the full strings, not the ellipsising label helper. Fit unusually long provider lists to the row.
  c.fillStyle='#294e49'
  d.credits.forEach((s,i)=>c.fillText(s,38,foot+56+i*28,W-76))
  return canvas
 }
 function open(ctx){
  const {center,m,impact}=ctx,t=currentHK(),url=mapLink(center,m)
  const check=(id,title,yes=true)=>'<label><input type="checkbox" id="'+id+'41" '+(yes?'checked':'')+'>'+title+'</label>'
  panel('一圖分享','<div id="post41"><b>'+esc(center[0])+' · '+fmt(m)+'</b>'+
   '<div class="grid41"><button id="dev41">未來發展圖</button><button id="work41">工程影響圖</button></div>'+
   '<div id="dates41"><select id="time41" aria-label="工程日期">'+Object.entries(modes).sort(([a],[b])=>['now','7','30','90','end','custom'].indexOf(a)-['now','7','30','90','end','custom'].indexOf(b)).map(([k,v])=>opt(k,v)).join('')+'</select>'+
   '<div class="grid41" id="custom41" hidden><input type="date" aria-label="開始日期" id="a41" min="2000-01-01" max="2099-12-31" value="'+t+'"><input type="date" aria-label="結束日期" id="b41" min="2000-01-01" max="2099-12-31" value="'+iso(Date.parse(t)+29*DAY)+'"></div>'+
   '<small>未來日數由今日起計，首尾兩日均包括。環評不設有效期篩選。</small></div>'+
   '<details><summary>版面及顯示內容</summary><div class="grid41"><select id="layout41" aria-label="圖片內容"><option value="all">綜合版</option><option value="map">地圖版</option><option value="analysis">分析版</option></select><select id="size41" aria-label="圖片比例"><option value="p">直向 4:5</option><option value="w">橫向 16:9</option></select></div>'+
   '<div class="grid41" id="project41">'+check('units','住宅伙數')+check('fac','設施摘要')+check('timeline','落成年期表')+check('rail','鐵路示意',false)+'</div>'+
   '<div class="grid41" id="layers41">'+check('permits','道路挖掘')+check('cnp','施工噪音')+check('eia','環評紀錄')+'</div>'+check('qr','QR Code · 開啟最新附近地圖')+'</details>'+
   '<small>圖片保留資料日期。連結只還原中心和半徑，不含私人備註或圖片篩選。</small>'+
   '<p id="msg41" role="status"></p><button id="retry41" hidden>重新載入</button>'+
   '<div id="output41" hidden><button id="zoom41" aria-label="放大或縮小圖片" aria-expanded="false"><img id="img41" alt="分享圖預覽"></button>'+
   '<div class="grid41" id="pages41"><button id="prev41">上一組</button><button id="next41">下一組</button></div>'+
   '<div class="grid41"><button id="send41">分享圖片</button><a id="save41">下載 PNG</a></div><p id="shareStatus41" role="status"></p>'+
   '<details><summary>分享文字及地圖連結</summary><textarea readonly id="caption41" aria-label="摘要文字"></textarea><div class="grid41"><button id="copy41">複製文字</button><button id="url41">複製連結</button></div><textarea readonly hidden id="link41" aria-label="地圖連結"></textarea></details>'+
   '<details><summary>核對圖中資料</summary><div id="list41"></div></details></div><button id="back41">‹ 返回地區摘要</button></div>')
  const root=$('post41'),get=k=>root.querySelector('#'+k+'41')
  let dev=!impact,seq=0,file,network,page=0,outputURL
  const live=()=>root.isConnected&&pop.open
  function cleanup(){
   seq++;if(outputURL)URL.revokeObjectURL(outputURL)
   watch.disconnect();pop.removeEventListener('close',close)
  }
  const watch=new MutationObserver(()=>{if(!root.isConnected)cleanup()})
  function close(){if(!pop.open)cleanup()}
  watch.observe(pop,{childList:true});pop.addEventListener('close',close)
  const values=()=>Object.fromEntries([...root.querySelectorAll('input,select')].map(el=>[el.id.slice(0,-2),el.type==='checkbox'?el.checked:el.value]))
  async function build(reset=true){
   if(reset)page=0
   const id=++seq
   file=null;get('output').hidden=true;get('retry').hidden=true
   get('work').setAttribute('aria-pressed',!dev);get('dev').setAttribute('aria-pressed',dev)
   get('project').hidden=!dev;get('dates').hidden=get('layers').hidden=dev
   get('custom').hidden=get('time').value!=='custom'
   get('msg').textContent='正在整理資料及繪製圖片…'
   get('shareStatus').textContent=''
   const o={...values(),dev,wide:get('size').value==='w',page}
   get('dates').hidden=dev||(!o.permits&&!o.cnp)
   try{
    const [d,net]=await Promise.all([collect(ctx,o),network??=roads(ctx.center,m).catch(()=>{network=null;return []}),document.fonts.ready])
    if(!live()||id!==seq)return
    const canvas=draw(ctx,o,d,net,url)
    const blob=await new Promise(ok=>canvas.toBlob(ok,'image/png'))
    if(!live()||id!==seq)return
    if(!blob)throw Error()
    const filename='HK-Urban-Atlas-'+(dev?'development':'works')+'-'+m+'m-'+d.t+'-'+(page+1)+'.png'
    if(outputURL)URL.revokeObjectURL(outputURL)
    outputURL=URL.createObjectURL(blob)
    get('img').src=outputURL;get('save').href=outputURL;get('save').download=filename
    if(typeof File==='function')file=new File([blob],filename,{type:'image/png'})
    get('pages').hidden=d.detail.length<=4||o.layout==='map'
    get('prev').disabled=!page;get('next').disabled=(page+1)*4>=d.detail.length
    get('link').hidden=true
    get('caption').value=['📍 '+center[0]+' · '+fmt(m)+' '+d.title+'｜'+d.metric,d.subtitle,...d.stats,d.note,'HK Urban Atlas · '+d.t,...d.credits,o.qr?url:''].filter(Boolean).join('\n')
    get('msg').textContent=d.metric+' · '+canvas.width+' × '+canvas.height+' · '+(net.length?'按圖放大':m>5000?'大範圍位置示意':'街道暫缺，僅顯示位置')+(get('pages').hidden?'':' · 第 '+(page+1)+' 組')
    get('list').innerHTML=d.records.map(r=>'<p><b>'+esc(r.name)+'</b><br>'+esc(r.sub)+(r.sections?.length>1?'<br>'+esc([...new Set(r.sections.map(s=>s.start+' 至 '+s.end))].join('、')):'')+'</p>').join('')||'沒有符合條件的資料'
    get('output').hidden=false
   }catch(err){
    if(id!==seq||!live())return
    get('msg').textContent=/^請/.test(err.message)?err.message:'資料或圖片未能完整載入，請重試。'
    get('retry').hidden=false
   }
  }
  get('dev').onclick=()=>{dev=true;build()}
  get('work').onclick=()=>{dev=false;build()}
  get('back').onclick=ctx.back
  get('prev').onclick=()=>{page--;build(false)}
  get('next').onclick=()=>{page++;build(false)}
  get('retry').onclick=()=>build()
  root.onchange=()=>build()
  get('zoom').onclick=()=>get('zoom').setAttribute('aria-expanded',get('zoom').getAttribute('aria-expanded')!=='true')
  for(const k of ['copy','url'])get(k).onclick=async()=>{
   const text=k==='url'?url:get('caption').value
   try{await navigator.clipboard.writeText(text);get('shareStatus').textContent='已複製'}
   catch{
    const field=get(k==='url'?'link':'caption')
    field.value=text;field.hidden=false;field.select();get('shareStatus').textContent='請長按選取文字複製。'
   }
  }
  get('send').onclick=async()=>{
   if(!live()||get('output').hidden)return
   const status=get('shareStatus')
   try{
    if(!file||!navigator.share||!navigator.canShare?.({files:[file]}))throw Error()
    const share={files:[file],text:get('caption').value}
    await navigator.share(navigator.canShare(share)?share:{files:[file]})
    status.textContent='已交給系統分享。'
   }catch(e){status.textContent=e.name==='AbortError'?'已取消分享。':'此裝置未能直接分享，請下載 PNG 或長按圖片儲存。'}
  }
  build()
 }
 return {open,range,state,collect,draw}
})()
