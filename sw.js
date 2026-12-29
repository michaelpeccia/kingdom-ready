// Kingdom Ready offline support. Bump VERSION whenever you upload a new index.html.
const VERSION = "kr-v66";
const CORE = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png", "./features.js?v=48", "./privacy.html", /*PAGES*/"./pages.css", "./about/", "./survival-pdfs/", "./offline-library/", "./offline-maps/", "./72-hour-kit-checklist/", "./30-day-emergency-supply-list/", "./90-day-emergency-supply-list/", "./bug-out-bag-checklist/", "./get-home-bag-checklist/", "./car-emergency-kit-checklist/", "./first-aid-kit-checklist/", "./family-emergency-plan-template/", "./emergency-water-storage/", "./power-outage-checklist/", "./tornado-safety-checklist/", "./winter-storm-checklist/", "./flood-safety-checklist/", "./medical-survival-guide/", "./off-grid-survival-guide/", "./desert-survival-guide/", "./nuclear-fallout-guide/", "./natural-medicine-guide/"/*END*/,
  "./img/gobag/noaa-poster.webp", "./img/gobag/bag.webp", "./img/gobag/clothes.webp", "./img/gobag/firstaid.webp", "./img/gobag/crank.webp", "./img/gobag/lights.webp", "./img/gobag/powerback.webp", "./img/gobag/food.webp", "./img/gobag/gear.webp", "./img/gobag/radio.webp", "./img/gobag/respirator.webp",
  "./img/power/fireplace.webp", "./img/power/generator.webp", "./img/power/generator-propane.webp", "./img/power/heater.webp", "./img/power/solar-both.webp", "./img/power/solar-ecoflow.webp", "./img/power/solar-jackery.webp",
  "./img/library/disaster.svg", "./img/library/ency-full.svg", "./img/library/ency-simple.svg", "./img/library/ency-text.svg", "./img/library/homestead.svg", "./img/library/knots.svg", "./img/library/repair.svg", "./img/library/wikimed.svg",
  "./img/gear/aid-co.svg", "./img/gear/aid-kit.svg", "./img/gear/cat-aid.svg", "./img/gear/cat-food.svg", "./img/gear/cat-light.svg", "./img/gear/cat-power.svg", "./img/gear/cat-water.svg", "./img/gear/food-bucket.svg", "./img/gear/light-headlamp.svg", "./img/gear/light-radio.svg", "./img/gear/power-any.svg", "./img/gear/power-large.svg", "./img/gear/power-small.svg", "./img/gear/power-solar.svg", "./img/gear/water-filter.svg", "./img/gear/water-straw.svg", "./img/gear/cat-gut.svg", "./img/gear/cat-lotion.svg", "./img/gear/cat-nutri.svg", "./img/gear/cat-packs.svg", "./img/gear/cat-store.svg", "./img/gear/cat-vits.svg", "./img/gear/mrl-adrenal.svg", "./img/gear/mrl-b.svg", "./img/gear/mrl-biotic.svg", "./img/gear/mrl-camu.svg", "./img/gear/mrl-caps.svg", "./img/gear/mrl-cod.svg", "./img/gear/mrl-collagen.svg", "./img/gear/mrl-copper.svg", "./img/gear/mrl-detox.svg", "./img/gear/mrl-digest.svg", "./img/gear/mrl-electro.svg", "./img/gear/mrl-fiber.svg", "./img/gear/mrl-frank.svg", "./img/gear/mrl-lemon.svg", "./img/gear/mrl-log.svg", "./img/gear/mrl-mag-day.svg", "./img/gear/mrl-mag-night.svg", "./img/gear/mrl-mint.svg", "./img/gear/mrl-mix3.svg", "./img/gear/mrl-oral.svg", "./img/gear/mrl-pack4.svg", "./img/gear/mrl-pack6.svg", "./img/gear/mrl-pack8.svg", "./img/gear/mrl-pack9.svg", "./img/gear/mrl-potassium.svg", "./img/gear/mrl-rosemary.svg", "./img/gear/mrl-salt.svg", "./img/gear/mrl-wheat.svg", "./img/gear/mps-72hour.webp", "./img/gear/mps-4week.webp", "./img/gear/mps-mre.webp", "./img/gear/mps-water-pouch.webp", "./img/gear/mps-drops.webp", "./img/gear/mps-pitcher.webp", "./img/gear/mps-powerbank.webp", "./img/gear/mps-gd3300.webp", "./img/gear/mps-gd300.webp", "./img/gear/mps-store.webp", "./img/gear/bt-frs.webp", "./img/gear/bt-gmrs.webp", "./img/gear/bt-ham.webp", "./img/gear/bt-pro.webp", "./img/gear/bt-82.webp", "./img/gear/bt-fold.webp", "./img/gear/bt-antenna.webp", "./img/gear/bt-store.webp", "./img/gear/baofeng.webp", "./img/gear/purewell.webp", "./img/gear/purewell-ceramic.webp"];

// Never wait forever on the network. After the app sits in the background, the phone's old
// connection can be dead, and waiting on it left a blank screen. After WAIT, show the saved
// copy. The network answer still updates the saved copy when it arrives.
const WAIT = 2500;
function netFirst(e, net, saved) {
  const live = net.catch(() => null);
  e.waitUntil(live);
  const late = new Promise(r => setTimeout(r, WAIT));
  return Promise.race([live, late]).then(res => res || saved().then(hit => hit || live).then(r => r || Response.error()));
}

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
  if (url.pathname.endsWith(".mp4")) return;  // video streams straight from the site
  // The page itself: try the network first so updates show up, fall back to the saved copy offline.
  if (req.mode === "navigate") {
    e.respondWith(netFirst(e, fetch(req).then(res => {
      // Save each page under its own address, so one page never replaces another offline.
      if (res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(url.origin + url.pathname, copy)); }
      return res;
    }), () => caches.match(req, {ignoreSearch: true}).then(hit => hit || caches.match("./index.html"))));
    return;
  }
  // Our own code and styles: newest first, so one refresh shows an update. Saved copy when offline.
  if (url.origin === location.origin && /\.(js|css)$/.test(url.pathname)) {
    e.respondWith(netFirst(e, fetch(req, {cache: "no-cache"}).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)); }
      return res;
    }), () => caches.match(req, {ignoreSearch: true})));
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
