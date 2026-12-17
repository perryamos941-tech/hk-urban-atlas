// Report locations use only the sections already selected for this report.
// Keep the point that supplied the distance, direction and inferred street together.
window.Geo510=(()=>{
 'use strict'
 const directions=['北','東北','東','東南','南','西南','西','西北']
 const rad=Math.PI/180
 const point=p=>Array.isArray(p)&&p.length>=2&&Number.isFinite(p[0])&&Number.isFinite(p[1])&&
   p[0]>113&&p[0]<115&&p[1]>21&&p[1]<23
 const fraction=(x,y,a,b,u,v)=>Math.min(1,Math.max(0,((x-a)*u+(y-b)*v)/(u*u+v*v||1)))
 function address(s){
  // Drop contract suffixes and generic site wording, keeping address qualifiers.
  // The unabridged source stays in sections even if the print address is shortened.
  const original=String(s||'').replace(/[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/g,' ').replace(/\s+/g,' ').trim()
  const short=original.replace(/\s*[[【（(][^\]】）)]{0,65}(?:合約|工務計劃編號|contract\b|\b[A-Z]{2,6}:)[^\]】）)]*[\]】）)]\s*$/i,'')
   .replace(/^新界元朗(?=.{4})(?!區|站|公路|市中心)/u,'').replace(/^新界(?!東|西|北|南)(?=.{4})/u,'').replace(/(?:的|之)建築地盤[。.]?$/,'')
   .replace(/^construction sites? (?:at )?/i,'').replace(/,\s*(?:new territories|n\.?t\.?)\s*$/i,'')
   .replace(/\s+([）)])/g,'$1').trim()||original
  const letters=Array.from(short)
  return letters.length>76?letters.slice(0,75).join('')+'…':short
 }
 function measure(r,ctx){
  const [,lat,lon]=ctx.center,origin=[lon,lat],[x,y]=grid04(lon,lat)
  let best=Infinity,closest=null,nearSection=null,area=false
  function consider(d,p,section,inArea=false){
   if(d<best||d===best&&inArea&&!area){
    best=d;closest=p;nearSection=section;area=inArea
   }
  }
  function line(coords,section){
   let prev,a,b
   for(const p of coords){
    if(!point(p)){prev=null;continue}
    const [i,j]=grid04(...p)
    if(!prev)consider(Math.hypot(x-i,y-j),p,section)
    else{
     const u=i-a,v=j-b,t=fraction(x,y,a,b,u,v)
     const d=Math.hypot(x-a-u*t,y-b-v*t)
     if(d<best)consider(d,[prev[0]+(p[0]-prev[0])*t,prev[1]+(p[1]-prev[1])*t],section)
    }
    prev=p;a=i;b=j
   }
  }
  function inside(c){
   let yes=false
   for(let i=0,j=c.length-1;i<c.length;j=i++){
    const [a,b]=c[i],[u,v]=c[j]
    if((b>lat)!==(v>lat)&&lon<(u-a)*(lat-b)/(v-b)+a)yes=!yes
   }
   return yes
  }
  function visit(type,c,section){
   if(!Array.isArray(c))return
   if(type==='Point'){
    if(!point(c))return
    if(r.k==='cnp'){
     // Leaflet's radius and spherical distance, as in District.local.
     const h=Math.sin((c[1]-lat)*rad/2)**2+
      Math.cos(lat*rad)*Math.cos(c[1]*rad)*Math.sin((c[0]-lon)*rad/2)**2
     consider(12742000*Math.atan2(Math.sqrt(h),Math.sqrt(1-h)),c,section)
    }else line([c],section)
   }else if(type==='LineString')line(c,section)
   else if(type==='Polygon'&&c.length&&c.every(ring=>Array.isArray(ring)&&ring.every(point))){
    if(inside(c[0])&&!c.slice(1).some(inside))consider(0,origin,section,true)
    else for(const ring of c)line(ring,section)
   }else if(type?.startsWith('Multi'))for(const sub of c)visit(type.slice(5),sub,section)
  }
  const sections=r.sections||[]
  if(r.k==='permits'&&sections.length&&sections.every(s=>Array.isArray(s.geom510)&&s.geom510.length)){
   for(const s of sections)for(const g of s.geom510)visit(g.type,g.coordinates,s)
  }else for(const g of r.g||[])visit(g.type,g.coordinates,sections.length===1?sections[0]:null)
  if(!closest)return {distance:Infinity,direction:'',where:'距離待核',closest:null,nearSection:null}
  // True bearing, clockwise from north. Do not infer an orientation at zero distance.
  const a=lat*rad,b=closest[1]*rad,l=(closest[0]-lon)*rad
  const azimuth=Math.atan2(Math.sin(l)*Math.cos(b),Math.cos(a)*Math.sin(b)-Math.sin(a)*Math.cos(b)*Math.cos(l))/rad
  const direction=best<1?'':directions[Math.floor((azimuth+382.5)/45)%8]
  const where=area?'位於申報範圍內':best<10?direction+'不足 10 米':direction+'約 '+Math.round(best/10)*10+' 米'
  return {distance:best,direction,where,closest,nearSection}
 }

 // 64 m grid of named streets, retained only while the report's road network lives.
 // For a candidate within 30 m the only competing names that matter lie within 50 m.
 const indexes=new WeakMap()
 function roads(net){
  if(!net?.length)return ()=>''
  if(indexes.has(net))return indexes.get(net)
  const bins=new Map(),cell=n=>Math.floor(n/64),key=(i,j)=>i*16384+j
  function index(name,x,y,a,b){
   const u=a-x,v=b-y
   // Bound the index footprint of long diagonal segments.
   if(Math.max(Math.abs(u),Math.abs(v))>192){
    index(name,x,y,x+u/2,y+v/2);index(name,x+u/2,y+v/2,a,b);return
   }
   const segment={name,x,y,u,v}
   for(let i=cell(Math.min(x,a));i<=cell(Math.max(x,a));i++)
    for(let j=cell(Math.min(y,b));j<=cell(Math.max(y,b));j++){
     const k=key(i,j)
     if(!bins.has(k))bins.set(k,[])
     bins.get(k).push(segment)
    }
  }
  for(const [,kind,,,label,points]of net){
   if((kind!==3&&kind!==4)||!label||!Array.isArray(points))continue
   const name=String(label).trim()
   if(!name)continue
   let prev
   for(const p of points){
    if(!point(p)){prev=null;continue}
    const here=grid04(...p)
    if(prev)index(name,prev[0],prev[1],here[0],here[1])
    prev=here
   }
  }
  const lookup=p=>{
   if(!point(p))return ''
   const [a,b]=grid04(...p),byName=new Map()
   for(let i=cell(a)-1;i<=cell(a)+1;i++)for(let j=cell(b)-1;j<=cell(b)+1;j++){
    for(const {name,x,y,u,v}of bins.get(key(i,j))||[]){
     const t=fraction(a,b,x,y,u,v)
     const d2=(a-x-t*u)**2+(b-y-t*v)**2
     if(d2<(byName.get(name)??2500))byName.set(name,d2)
    }
   }
   let first=Infinity,second=Infinity,label=''
   for(const [name,d]of byName){
    if(d<first){second=first;first=d;label=name}
    else if(d<second)second=d
   }
   return first<=900&&Math.sqrt(second)-Math.sqrt(first)>=20?label:''
  }
  indexes.set(net,lookup)
  return lookup
 }
 function decorate(records,ctx,net){
  let lookup
  for(const r of records){
   if(r.k!=='permits'&&r.k!=='cnp')continue
   Object.assign(r,measure(r,ctx))
   if(r.k==='cnp')r.location=address(r.sections?.[0]?.title)
   else{
    const street=r.closest&&(lookup??=roads(net))(r.closest)
    r.location=street?'近'+street+'*':''
   }
  }
  return records
 }
 return {decorate,measure,roads}
})()
