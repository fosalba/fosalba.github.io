// Cambia la version al actualizar la app
const V='pitch-can-rafel-20',F=["./", "greens/", "three.min.js", "manifest.webmanifest", "icon-192.png", "icon-512.png", "icon-180.png", "barlow-condensed-latin-600-normal.woff2", "barlow-condensed-latin-700-normal.woff2", "barlow-latin-400-normal.woff2", "barlow-latin-500-normal.woff2", "barlow-latin-600-normal.woff2"];
self.addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>(x.startsWith('can-rafel-')||x.startsWith('pitch-can-rafel-'))&&x!==V).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||!e.request.url.startsWith(self.registration.scope))return;
e.respondWith(caches.open(V).then(c=>c.match(e.request.mode==='navigate'?(new URL(e.request.url).pathname.includes('/greens')?'greens/':'./'):e.request,{ignoreSearch:true})).then(r=>r||fetch(e.request)))});
