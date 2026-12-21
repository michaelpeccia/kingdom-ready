// Kingdom Ready offline support. Bump VERSION whenever you upload a new index.html.
const VERSION = "kr-v33";
const CORE = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png", "./features.js?v=32", "./privacy.html", /*PAGES*/"./pages.css", "./about/", "./survival-pdfs/", "./72-hour-kit-checklist/", "./30-day-emergency-supply-list/", "./90-day-emergency-supply-list/", "./bug-out-bag-checklist/", "./get-home-bag-checklist/", "./car-emergency-kit-checklist/", "./first-aid-kit-checklist/", "./family-emergency-plan-template/", "./emergency-water-storage/", "./power-outage-checklist/", "./tornado-safety-checklist/", "./winter-storm-checklist/", "./flood-safety-checklist/", "./medical-survival-guide/", "./off-grid-survival-guide/", "./desert-survival-guide/", "./nuclear-fallout-guide/", "./natural-medicine-guide/"/*END*/,
  "./img/gobag/bag.webp", "./img/gobag/clothes.webp", "./img/gobag/firstaid.webp", "./img/gobag/crank.webp", "./img/gobag/lights.webp", "./img/gobag/powerback.webp", "./img/gobag/food.webp", "./img/gobag/gear.webp", "./img/gobag/radio.webp", "./img/gobag/respirator.webp",
  "./img/gear/aid-co.svg", "./img/gear/aid-kit.svg", "./img/gear/cat-aid.svg", "./img/gear/cat-food.svg", "./img/gear/cat-light.svg", "./img/gear/cat-power.svg", "./img/gear/cat-water.svg", "./img/gear/food-bucket.svg", "./img/gear/light-headlamp.svg", "./img/gear/light-radio.svg", "./img/gear/power-any.svg", "./img/gear/power-large.svg", "./img/gear/power-small.svg", "./img/gear/power-solar.svg", "./img/gear/water-filter.svg", "./img/gear/water-straw.svg"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(CORE.map(u => new Request(u, {cache: "reload"})))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  // The page itself: try the network first so updates show up, fall back to the saved copy offline.
  if (req.mode === "navigate") {
    e.respondWith(fetch(req).then(res => {
      // Save each page under its own address, so one page never replaces another offline.
      if (res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(url.origin + url.pathname, copy)); }
      return res;
    }).catch(() => caches.match(req, {ignoreSearch: true}).then(hit => hit || caches.match("./index.html"))));
    return;
  }
  // Our own code and styles: newest first, so one refresh shows an update. Saved copy when offline.
  if (url.origin === location.origin && /\.(js|css)$/.test(url.pathname)) {
    e.respondWith(fetch(req, {cache: "no-cache"}).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)); }
      return res;
    }).catch(() => caches.match(req, {ignoreSearch: true}).then(hit => hit || Response.error())));
    return;
  }
  // Pictures and Google Fonts: use the saved copy, refresh it in the background.
  if (url.origin === location.origin || url.hostname.endsWith("googleapis.com") || url.hostname.endsWith("gstatic.com")) {
    e.respondWith(caches.match(req).then(hit => {
      const net = fetch(req).then(res => { if (res && (res.ok || res.type === "opaque")) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)); } return res; }).catch(() => hit);
      return hit || net;
    }));
  }
});
