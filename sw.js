// Offline support: fishers lose network a few km out to sea.
// App shell = cache-first (new cache per build); data = network-first with last copy as fallback; small tile cache.
const BUILD = "202612191535";
const SHELL_CACHE = "meenvazhi-shell-" + BUILD;
const DATA_CACHE = "meenvazhi-data";
const TILE_CACHE = "meenvazhi-tiles";
const MAX_TILES = 300;
const SHELL = ["./", "index.html", "style.css?v=" + BUILD, "app.js?v=" + BUILD, "manifest.webmanifest", "icon.svg",
  "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css", "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(SHELL_CACHE).then((c) => c.addAll(SHELL.map((u) => new Request(u, { cache: "reload" })))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  const keep = [SHELL_CACHE, DATA_CACHE, TILE_CACHE];
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => !keep.includes(k)).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

async function trimTiles() {
  const c = await caches.open(TILE_CACHE);
  const keys = await c.keys();
  for (let i = 0; i < keys.length - MAX_TILES; i++) await c.delete(keys[i]);
}

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin === location.origin && url.pathname.includes("/data/")) {
    e.respondWith(fetch(req).then((res) => {
      const copy = res.clone();
      caches.open(DATA_CACHE).then((c) => c.put(req, copy));
      return res;
    }).catch(() => caches.match(req, { ignoreSearch: true })));
  } else if (url.hostname.endsWith("open-meteo.com")) {
    // Live sea state: always try the network; keep the last answer for use out of signal range.
    e.respondWith(fetch(req).then((res) => {
      const copy = res.clone();
      caches.open(DATA_CACHE).then((c) => c.put(req, copy));
      return res;
    }).catch(() => caches.match(req)));
  } else if (url.hostname.endsWith("arcgisonline.com")) {
    e.respondWith(caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      const copy = res.clone();
      caches.open(TILE_CACHE).then((c) => c.put(req, copy)).then(trimTiles);
      return res;
    })));
  } else {
    e.respondWith(caches.match(req, { ignoreSearch: true }).then((hit) => hit || fetch(req)));
  }
});
