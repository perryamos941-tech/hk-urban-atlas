// Explicit opt-in, public app shell only. Never store searches, GPS links or third-party tiles.
const manifest=/*SHELL*/{},prefix='atlas5:'+self.registration.scope,version=prefix+manifest['index.html']
const absolute=n=>new URL(n,self.registration.scope).href
self.addEventListener('install',event=>event.waitUntil((async()=>{
 const entries=Object.entries(manifest)
 for(let i=0;i<entries.length;i+=4)await Promise.all(entries.slice(i,i+4).map(async([file,hash])=>{
  const url=absolute(file),res=await fetch(url,{cache:'no-store'})
  if(!res.ok)throw Error(file)
  const code=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await res.clone().arrayBuffer())),x=>x.toString(16).padStart(2,'0')).join('')
  if(code!==hash)throw Error(file)
  await (await caches.open(version)).put(url,res)
 }))
 await self.skipWaiting()
})()))
self.addEventListener('activate',e=>e.waitUntil((async()=>{
 for(const key of await caches.keys())if(key.startsWith(prefix)&&key!==version)await caches.delete(key)
 await self.clients.claim()
})()))
self.addEventListener('fetch',e=>{
 const req=e.request,u=req.url
 if(req.method!=='GET'||!u.startsWith(self.registration.scope))return
 const name=u.slice(self.registration.scope.length),page=req.mode==='navigate'&&['','index.html'].includes(name.split(/[?#]/)[0])
 if(!page&&!Object.hasOwn(manifest,name))return
 e.respondWith((async()=>{
  if(!page){const hit=await (await caches.open(version)).match(req);if(hit)return hit}
  try{return await fetch(req)}catch(err){
   const r=await (await caches.open(version)).match(absolute(page?'index.html':name))
   if(!r)throw err
   return r
  }
 })())
})
