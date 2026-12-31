/* Ateliê Nácar — keeps both screens working offline.
   Network first, so a change always shows up when there is a connection;
   the cache is only the fallback when there is not. */
var CACHE = 'nacar-v6';
var SHELL = [
  './', 'index.html', 'app/index.html',
  'css/base.css', 'css/site.css', 'css/app.css',
  /* the two typefaces: without them an offline visit fell back to the phone's own fonts */
  'vendor/fonts/fonts.css',
  'vendor/fonts/Archivo-latin-1.woff2', 'vendor/fonts/Archivo-latin-ext-0.woff2',
  'vendor/fonts/InstrumentSerif-latin-3.woff2', 'vendor/fonts/InstrumentSerif-latin-5.woff2',
  'vendor/fonts/InstrumentSerif-latin-ext-2.woff2', 'vendor/fonts/InstrumentSerif-latin-ext-4.woff2',
  'data.js', 'js/i18n.js', 'js/nacre.js', 'js/schedule.js', 'js/lacquer.js', 'js/site.js', 'js/app.js',
  'lacquer-hand.jpg', 'nails-pearl.jpg', 'nails-coral.jpg',
  'hair-bob.jpg', 'hair-copper-crop.jpg', 'hair-curls.jpg', 'studio.jpg'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE)
      .then(function (cache) { return cache.addAll(SHELL.map(function (url) { return new Request(url, { cache: 'reload' }); })); })
      .catch(function () { /* partial cache is still useful */ })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
      })
      .then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var request = event.request;
  if (request.method !== 'GET') return;

  event.respondWith(
    fetch(request)
      .then(function (response) {
        if (response && (response.ok || response.type === 'opaque')) {
          var copy = response.clone();
          caches.open(CACHE).then(function (cache) { cache.put(request, copy); }).catch(function () {});
        }
        return response;
      })
      .catch(function () {
        return caches.match(request, { ignoreSearch: true }).then(function (hit) {
          if (hit) return hit;
          if (request.mode === 'navigate') {
            var page = request.url.indexOf('/app/') !== -1 ? 'app/index.html' : 'index.html';
            return caches.match(page);
          }
          return new Response('', { status: 504, statusText: 'offline' });
        });
      })
  );
});
