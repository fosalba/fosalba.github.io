// La app se ha movido a /pitch/can-rafel/: este service worker borra la copia antigua y se da de baja
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil((async()=>{const k=await caches.keys();await Promise.all(k.filter(x=>x.startsWith('can-rafel-')).map(x=>caches.delete(x)));await self.registration.unregister();const c=await self.clients.matchAll({type:'window'});c.forEach(w=>{const u=new URL(w.url);w.navigate(u.pathname.replace('/can-rafel/','/pitch/can-rafel/')+u.hash)})})()));
