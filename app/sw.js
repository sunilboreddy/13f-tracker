// Always tries the network first, so new figures show at once; the saved copy is only for when there is no connection.
const C="13f-v1";
self.addEventListener("install",()=>self.skipWaiting());
self.addEventListener("activate",e=>e.waitUntil(self.clients.claim()));
self.addEventListener("fetch",e=>{
  if(e.request.method!=="GET"||new URL(e.request.url).origin!==location.origin)return;
  e.respondWith((async()=>{const c=await caches.open(C);
    try{const r=await fetch(e.request,{cache:"no-cache"});if(r.ok)c.put(e.request,r.clone());return r}
    catch(x){const r=await c.match(e.request,{ignoreSearch:true});if(r)return r;throw x}})());
});
