// Join verified address or lot references only to the same current public decision.
// Nothing in this layer is a map coordinate or a permit to merge applications.
window.Reference53=(()=>{
 const labels={
  lot:{single:'單一地段已配對',multi:'多個地段已配對',history:'地段曾分割或合併',partial:'部分用地或範圍待核',ambiguous:'地段資料有歧義',unknown:'地段未能配對'},
  door:{exact:'單一門牌參考',range:'門牌範圍待核',conflict:'門牌資料不符',ambiguous:'門牌有多種可能',unknown:'門牌未能配對'}
 }
 const messages={
  lot:{single:'中英文地段資料一致，對到唯一地段紀錄。',multi:'申請列出的中英文地段一致，每個編號都對到唯一紀錄。',history:'相關地段有分割或合併紀錄，原有地段未必等同現況。',partial:'原文涉及部分用地、政府土地或範圍描述，只列出可辨認的編號。',ambiguous:'原文、分段或地段紀錄不足以作唯一配對。',unknown:'未能以中英文及地段紀錄交叉核實。'},
  door:{exact:'街名和完整門牌只對到一個地址點，分區相符。現址可能只涵蓋申請範圍的一部分。',range:'涉及一段街號或多個門牌，未指定單一位置。',conflict:'中英文地址或所屬地區不一致。',ambiguous:'地址、樓宇或用地資料不足以確定單一門牌。',unknown:'未能以地址搜尋服務核實這個門牌。'}
 }
 const shared=new Map(),urban=new Set()
 let data=null,available=false
 const canonical=s=>norm(s).replace(/['’]/g,'').replace(/臺/g,'台')
 const token=s=>'|#'+canonical(s)+'|'
 function keys(r){
  const a=r.ev53?.lot?.keys||[]
  const b=(r.ev53?.door?.keys||[]).map(k=>r[3]+' '+k)
  return a.concat(b)
 }
 function init(d,rows){
  data=d
  available=!!(d?.rows&&d.meta)
  shared.clear();urban.clear()
  for(const r of rows){
   r.ev53=data?.rows[r[0]]
   r.same53=new Map()
   for(const key of keys(r)){
    if(!shared.has(key))shared.set(key,[])
    shared.get(key).push(r)
   }
  }
  for(const [key,group]of shared)if(group.length>1){
   for(const r of group)for(const other of group)if(r!==other&&!r.same53.has(other[0]))r.same53.set(other[0],[other,key])
  }
 }
 // Search structured numbers as whole identifiers. Preserve subdivision context.
 function index(r){
  const doc=new Set()
  const entry=r.ev53
  for(const m of r[1].matchAll(/(丈量|測量)約份?\s*第?\s*([0-9]{1,3}[A-Z]?)\s*約/g))doc.add(token((m[1]==='丈量'?'dd':'sd')+m[2]))
  if(!entry)return [...doc].join('')
  for(const s of entry.lot?.aliases||[]){
   // In Chinese, a list usually omits the district/series after the first lot.
   // Include the complete name of every listed lot for text searches.
   if(!/^[A-Z]/.test(s)){doc.add('|'+norm(s)+'|');continue}
   const main=s.split(/ S\.| RP/)[0]
   if(/^[A-Z]{1,5}L /.test(main))urban.add(main.split(' ')[0].toLowerCase())
   doc.add(token(main))
   if(s!==main)doc.add(token(s))
   if(/^[DS]D /.test(s))doc.add(token(s.split(' LOT ')[0]))
  }
  for(const s of entry.door?.aliases||[]){
   doc.add(token(s))
   if(/^[0-9]/.test(s))doc.add(canonical(s))
  }
  return [...doc].join('')
 }
 function query(value){
  if(/^\s*[ay]\s*[／/]/i.test(value))return ''
  let q=canonical(value)
  const reverse=q.match(/^lot(?:no)?([0-9]{1,5}[a-z]{0,2}(?:s{1,2}[a-z0-9]+)*(?:rp)?)in([ds]d)(?:no)?(\d{1,3}[a-z]{0,2})$/)
  if(reverse)q=reverse[2]+reverse[3]+'lot'+reverse[1]
  q=q.replace(/^([ds]d)(?:no)?0*(?=[1-9])/,'$1').replace(/lotno(?=\d)/,'lot')
  if(/^[ds]d\d{1,3}(?:tc|mw|li|l)?(?:lot\d+[a-z]{0,2}(?:s{1,2}[a-z0-9]+)*(?:rp)?)?$/.test(q))return token(q)
  if(urban.has(q.match(/^[a-z]+/)?.[0])&&/^[a-z]{1,5}l\d+[a-z]{0,2}(?:s{1,2}[a-z0-9]+)*(?:rp)?$/.test(q))return token(q)
  if(/^\d+[a-z]?[a-z]{3,}(?:road|street|avenue|ave|place|rd|st|ln|drive|dr|lane|pl|sq|square|path|way|court|terrace|ter|crescent|cres|highway|hwy|walk|blvd|boulevard|quadrant|ct)(?:south|north|east|west|central|upper|lower)?$/.test(q))return token(q)
  return ''
 }
 function accept(r,filter){
  const a=r.ev53?.lot?.status,b=r.ev53?.door?.status
  if(!filter)return true
  if(filter==='lot')return a==='single'||a==='multi'
  if(filter==='door')return b==='exact'
  if(filter==='related')return r.same53.size>0
  if(filter==='unclear')return ['range','ambiguous','unknown','conflict'].includes(b)
  return a===filter
 }
 function select(){
  if(!available)return '<small class="age5">地段及門牌索引暫未能載入，仍可搜尋季度原文。</small>'
  const list=[['','全部配對狀態'],['lot','地段已配對'],['multi','多個地段已配對'],['door','單一門牌參考'],['related','有相同地段或門牌的其他申請'],['history','曾分割或合併'],['partial','部分用地或範圍待核'],['unclear','門牌待核']]
  return '<select id="evidenceFilter53" aria-label="按地段或門牌配對篩選">'+list.map(([v,t])=>'<option value="'+v+'">'+t+'</option>').join('')+'</select>'+
   (Object.values(data.meta).some(s=>s.state!=='ok')?'<small class="age5">部分配對資料未完成更新。只保留與現有審議紀錄相符的結果。</small>':'')
 }
 function brief(r){
  const a=r.ev53?.lot,b=r.ev53?.door
  const s=[a&&labels.lot[a.status],b&&labels.door[b.status],r.same53.size?'另有 '+r.same53.size+' 宗共用編號或門牌':''].filter(Boolean)
  return s.length?'<small class="ref53">'+s.join(' · ')+'</small>':''
 }
 function detail(r){
  if(!available)return '<small>地段及門牌索引暫未載入，請稍後重新開啟地圖。</small>'
  let html=''
  for(const kind of ['lot','door']){
   const a=r.ev53?.[kind]
   if(!a)continue
   const meta=data.meta[kind],d=a.keys||a.aliases.filter(s=>/^[A-Z]/.test(s))
   const name=kind==='lot'?'地政總署地段':'地址搜尋服務'
   const id=kind==='lot'&&a.count>1?' · '+a.count+' 個編號':''
   const display=d.map(s=>'<button data-refquery53="'+esc(s)+'">'+esc(s)+'</button>').join('')
   const chips=display?'<small>按編號或門牌搜尋其他文字相符的紀錄</small><div class="keys53">'+display+'</div>':''
   html+='<div><b>'+labels[kind][a.status]+id+'</b><p>'+messages[kind][a.status]+'</p>'+
    (d.length>4?'<details><summary>展開可搜尋的地段編號</summary>'+chips+'</details>':chips)+
    '<small><a target="_blank" rel="noopener" href="'+esc(data.source[kind])+'">'+name+' ↗</a> · '+(meta.state==='ok'?'核對於 ':'沿用 ')+esc(meta.checked||'日期未列明')+'</small></div>'
  }
  if(!html)return ''
  const others=[...r.same53.values()].sort((a,b)=>b[0][4].at(-1)[0].localeCompare(a[0][4].at(-1)[0]))
  if(others.length){
   html+='<div><b>其他申請 · '+others.length+' 宗</b><small>共用至少一個完整地段編號或同區門牌，可能屬不同工程。</small>'+
   others.map(([other,key])=>'<button class="other53" data-related53="'+esc(other[0])+'"><b>'+esc(other[0])+'　›</b><small>'+esc(key)+' · '+other[4].at(-1)[0]+'<br>'+esc(other[2].join('、'))+'</small></button>').join('')+'</div>'
  }
  return '<section id="evidenceDetail53" aria-label="地段及門牌核對">'+html+'<small>只供查閱，不代表已核實地盤界線或施工位置。</small></section>'
 }
 function credit(){
  return available?'<small class="pc44"><a href="evidence53.json" download>地段與門牌配對資料</a> · <a href="sources52.json" target="_blank" rel="noopener">來源及使用條款</a><br>'+esc(data.credit)+'</small>':''
 }
 return {init,query,index,accept,select,brief,detail,credit}
})()
