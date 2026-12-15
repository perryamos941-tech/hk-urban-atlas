// One immutable, lazily built search index per loaded permit dataset.
const bySource=new Map()
let convert
onmessage=({data:{job,n,rows,q,vendor}})=>{
 try{
  if(!convert){
   importScripts(vendor)
   convert=OpenCC.Converter({from:'hk',to:'cn'})
  }
  const key=s=>convert(s.normalize('NFKC').replaceAll('峯','峰')).toLowerCase().replace(/[\s,，.、·/()（）-]/g,'')
  if(rows)bySource.set(n,rows.map(key))
  const out=[]
  bySource.get(n).forEach((s,i)=>{if(s.includes(q))out.push(i)})
  postMessage({job,out})
 }catch{postMessage({job})}
}
