// Exact substring search over a bigram posting list. No query history stored.
let docs=[],postings=new Map()
onmessage=({data:d})=>{
 if(d.docs){
  docs=d.docs;postings.clear()
  docs.forEach((s,i)=>{
   for(let j=1;j<s.length;j++){
    const k=s.slice(j-1,j+1)
    if(!postings.has(k))postings.set(k,[])
    const p=postings.get(k)
    if(p.at(-1)!==i)p.push(i)
   }
  })
  return
 }
 const {term,id}=d
 let p=null
 for(let j=1;j<term.length;j++){
  const a=postings.get(term.slice(j-1,j+1))||[]
  if(!p||a.length<p.length)p=a
 }
 postMessage({id,rows:(p||Array.from(docs.keys())).filter(i=>docs[i].includes(term))})
}
