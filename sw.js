const C = "sam-v5";
self.addEventListener("install", e => {
  e.waitUntil(caches.open(C).then(c => c.addAll(["./", "./index.html", "./icon.svg", "./manifest.json"])));
  self.skipWaiting();
});
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET" || e.request.url.includes("/job/")) return;
  e.respondWith(fetch(e.request).then(r => {
    const cp = r.clone();
    caches.open(C).then(c => c.put(e.request, cp)).catch(()=>{});
    return r;
  }).catch(() => caches.match(e.request).then(r => r || caches.match("./index.html"))));
});
