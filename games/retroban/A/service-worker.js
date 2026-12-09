// Scoped offline cache for the mounted game, including level collections actually opened.
const cacheName = 'retroban-local-v1:' + self.registration.scope;
self.addEventListener('install', event => {
  event.waitUntil(caches.open(cacheName).then(cache => cache.addAll([
    './', './index.html', './js/game.js', './themes/default.css', './tab-storage.js', './puzzles/list.txt'
  ])));
});
self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET' || !request.url.startsWith(self.registration.scope)) return;
  event.respondWith(caches.open(cacheName).then(async cache => {
    try {
      const live = await fetch(request);
      if (live.ok) await cache.put(request, live.clone());
      return live;
    } catch (error) {
      const saved = await cache.match(request);
      if (saved) return saved;
      throw error;
    }
  }));
});
