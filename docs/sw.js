// Mes marchés : fonctionne hors ligne avec les dernières données vues.
// Données (data/*.json) : réseau d'abord, copie locale si pas de réseau. Application : copie locale d'abord.
const CACHE = "mes-marches-v2";
const COQUILLE = ["./", "index.html", "manifest.webmanifest", "icons/icon-192.png", "icons/icon-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(COQUILLE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;   // polices Google : laissées au navigateur
  const estDonnee = url.pathname.includes("/data/");
  const page = e.request.mode === "navigate";
  if (estDonnee || page) {
    e.respondWith(fetch(e.request).then(r => {
      if (r.ok) { const copie = r.clone(); caches.open(CACHE).then(c => c.put(page ? "index.html" : e.request, copie)); }
      return r;
    }).catch(() => caches.match(page ? "index.html" : e.request)));
    return;
  }
  e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(rr => {
    if (rr.ok) { const copie = rr.clone(); caches.open(CACHE).then(c => c.put(e.request, copie)); }
    return rr;
  })));
});
