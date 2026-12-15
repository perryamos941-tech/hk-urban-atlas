const key='atlas-code-23'
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()))
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url),h=u.searchParams.get('v')
 if(e.request.method!=='GET'||!u.href.startsWith(self.registration.scope)||!h||!/^[a-f0-9]{64}$/.test(h)||!/[.](js|css)$/.test(u.pathname))return
 e.respondWith((async()=>{
 const c=await caches.open(key).catch(()=>null)
 const hit=await c?.match(e.request)
 if(hit)return hit
 const r=await fetch(e.request)
 if(r.ok&&c){
 const b=await r.clone().arrayBuffer()
 if(Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('')===h){
 try{await c.put(e.request,r.clone());for(const old of await c.keys())if(new URL(old.url).pathname===u.pathname&&old.url!==u.href)await c.delete(old)}catch{}
 }}
 return r
 })())
})