async function getAsset(n,v,root){
 let url=root+n+'.json?v='+v[n],cache
 try{cache=await caches.open('atlas-data-23')}catch{}
 for(let pass=0;pass<2;pass++){
 try{
 const hit=pass?null:await cache?.match(url)
 const r=hit||await fetch(url,{cache:pass?'reload':'default',signal:AbortSignal.timeout(16000)})
 if(!r.ok)throw Error(n)
 const buf=await r.arrayBuffer()
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buf)),x=>x.toString(16).padStart(2,'0')).join('')
 if(hash!==v[n])throw Error('舊版本')
 const obj=JSON.parse(new TextDecoder().decode(buf))
 if(!hit&&cache)try{await cache.put(url,new Response(buf));for(const req of await cache.keys())if(req.url.startsWith(root+n+'.json?')&&req.url!==url)await cache.delete(req)}catch{}
 return obj
 }catch(err){if(pass)throw err}
 }
}
onmessage=async({data:{assets,root}})=>{
 try{
 importScripts(root+'vendor.js?v='+assets.vendor)
 const toCN=OpenCC.Converter({from:'hk',to:'cn'})
 const norm=s=>toCN(String(s||'').normalize('NFKC').replaceAll('峯','峰')).toLowerCase().replace(/[\s,，.、·/()（）-]/g,'')
 const lists=await Promise.allSettled(['landmarks','names'].map(async n=>(await getAsset(n,assets,root)).places))
 let rows=lists.map(x=>x.value||[])
 postMessage({rows,failed:lists.some(x=>x.status==='rejected'),index:rows.flat().map(a=>[norm(a[0]),norm(a[4])])})
 }catch{postMessage({error:true})}
}
