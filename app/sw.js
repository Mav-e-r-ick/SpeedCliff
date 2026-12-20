// Keeps the app usable without signal once it has been opened. Standalone hosting only.
const C='speedcliff-1',A=['./','index.html','app.js','speedcore.js','data/summary.json','model/nanodet.json','model/ort.wasm.min.js','model/ort-wasm-simd-threaded.mjs','model/ort-wasm-simd-threaded.wasm'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(A)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x))))));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request).then(n=>{if(n.ok){const c=n.clone();caches.open(C).then(x=>x.put(e.request,c));}return n;})));});
