// Minimal service worker to enable standalone PWA install on Android/Chrome.
self.addEventListener('install', () => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener('fetch', (event) => {
  // Always prefer network so timetable.json updates reflect immediately.
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});
