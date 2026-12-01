const CACHE = "vpt-v12";
const SHELL = ["./", "index.html", "vendor/jsqr.js", "manifest.webmanifest", "icons/valve-192.png", "icons/valve-512.png"];
self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
// Serve from cache right away, refresh the cache in the background.
// The page itself: try the network first so a refresh gets the newest version, and fall back to the saved copy when offline or slow.
// Everything else: serve the saved copy right away and refresh it in the background.
self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const ok = url.origin === location.origin || url.hostname === "fonts.googleapis.com" || url.hostname === "fonts.gstatic.com";
  if (!ok) return;
  const isPage = url.origin === location.origin && (req.mode === "navigate" || url.pathname.endsWith("/") || url.pathname.endsWith("/index.html"));
  if (isPage) {
    e.respondWith(caches.open(CACHE).then(async (c) => {
      const saved = await c.match(req, { ignoreSearch: true });
      // "reload" asks for the whole page again. "no-cache" let the browser reuse a copy an ad blocker had rewritten.
      const net = fetch(req, { cache: "reload" }).then((res) => { if (res && res.ok) c.put(req, res.clone()); return res; });
      if (!saved) return net;
      const slow = new Promise((resolve) => setTimeout(() => resolve(null), 3000));
      const first = await Promise.race([net.catch(() => null), slow]);
      return first && first.ok ? first : saved;
    }));
    return;
  }
  e.respondWith(caches.open(CACHE).then((c) => c.match(req).then((hit) => {
    const net = fetch(req).then((res) => { if (res && (res.ok || res.type === "opaque")) c.put(req, res.clone()); return res; }).catch(() => hit);
    return hit || net;
  })));
});
