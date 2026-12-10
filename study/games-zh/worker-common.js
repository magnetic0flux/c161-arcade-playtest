// Each Chinese game/arm has its own worker and cache. Original assets are read-only.
const scope = new URL(self.registration.scope);
const parts = scope.pathname.split('/').filter(Boolean);
const source = new URL('../../../../games/' + parts.at(-2) + '/' + parts.at(-1) + '/', scope);
const translated = new URL('../', scope);
const cacheName = 'p04-zh-v1|' + scope.pathname;
self.addEventListener('install', e => e.waitUntil(caches.open(cacheName).then(c => c.add(new URL('index.html',scope))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if(e.request.method!=='GET' || url.origin!==scope.origin || !(url.pathname.startsWith(source.pathname)||url.pathname.startsWith(translated.pathname)))return;
  e.respondWith((async () => {
    const c=await caches.open(cacheName);
    try {
      const response=await fetch(e.request);
      if(response.ok)await c.put(e.request,response.clone());
      return response;
    } catch(error) {
      const saved=await c.match(e.request);
      if(saved)return saved;
      if(e.request.mode==='navigate' && url.pathname===scope.pathname)return (await c.match(new URL('index.html',scope))) || Response.error();
      return Response.error();
    }
  })());
});
