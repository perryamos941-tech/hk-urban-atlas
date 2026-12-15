// One posting list for the most selective bigram, then verify every token.
// An empty token list requests all documents. Never retain user queries.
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
 const {terms,id}=d
 let p=null
 for(const term of terms)for(let j=1;j<term.length;j++){
  const a=postings.get(term.slice(j-1,j+1))||[]
  if(!p||a.length<p.length)p=a
 }
 const rows=(p||Array.from(docs.keys())).filter(i=>terms.every(t=>docs[i].includes(t)))
 postMessage({id,rows})
}
