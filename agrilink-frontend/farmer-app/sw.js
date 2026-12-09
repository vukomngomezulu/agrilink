// Network-first service worker: always try the live file (so updates show up
// immediately), and fall back to the cached copy when offline. API calls are
// never cached.
const CACHE = 'agrilink-farmer-v8';
const SHELL = ['./', './app.js', './vision.js', './imagenet_groups.js', './manifest.json', './icon.png', '../branding/theme.css', '../branding/agrilink.js', '../branding/logo.png', '../branding/bg-field.jpg', '../branding/bg-wheat.jpg'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => Promise.all(SHELL.map(u => c.add(u).catch(() => null)))).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const req = e.request; const url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return;
  e.respondWith(fetch(req).then(res => { if (res.ok && res.type === 'basic') { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)).catch(() => {}); } return res; }).catch(() => caches.match(req)));
});
