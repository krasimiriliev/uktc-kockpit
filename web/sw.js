// sw.js — офлайн калъп: последен генериран data.js + черупката
const ASSETS = ["./", "./index.html", "./data.js", "./manifest.webmanifest", "./icon.svg"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open("kokpit-v1").then(c => c.addAll(ASSETS)));
  self.skipWaiting();
});
self.addEventListener("fetch", e => {
  e.respondWith(
    fetch(e.request).then(r => {
      const copy = r.clone();
      caches.open("kokpit-v1").then(c => c.put(e.request, copy));
      return r;
    }).catch(() => caches.match(e.request))
  );
});
