/* Kingdom Ready: expiration reminders, family plan, recommended gear.
   Everything is saved on this device only (localStorage). Nothing is sent anywhere.

   In the Android app (a Capacitor shell that opens this site), reminders also
   become phone notifications through the LocalNotifications plugin: 30 days
   before, 7 days before and on the day, at 9 in the morning. */
(() => {
'use strict';

const $ = id => document.getElementById(id);
const load = (k, d) => { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch(e){ return d; } };
const keep = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch(e){} };
const el = (tag, cls, txt) => { const n = document.createElement(tag); if (cls) n.className = cls; if (txt != null) n.textContent = txt; return n; };

/* ── are we inside the Android app? ─────────────────────────────────── */
function native(){
  const C = window.Capacitor;
  return !!(C && C.isNativePlatform && C.isNativePlatform());
}
function notifier(){
  if (!native()) return null;
  const C = window.Capacitor;
  return (C.Plugins && C.Plugins.LocalNotifications) || (C.registerPlugin ? C.registerPlugin('LocalNotifications') : null);
}

/* ── expiration reminders ─────────────────────────────────────────────── */
const EXP_KEY = 'krExp';
let exp = load(EXP_KEY, []);
const DAY = 86400000;
const today0 = () => { const d = new Date(); d.setHours(0,0,0,0); return d; };
const parseDate = s => { const [y,m,d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
const iso = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
const nice = s => parseDate(s).toLocaleDateString(undefined, {month:'short', day:'numeric', year:'numeric'});

function daysLeft(s){ return Math.round((parseDate(s) - today0()) / DAY); }

function renderExp(){
  const ul = $('expList'); if (!ul) return;
  ul.innerHTML = '';
  exp.sort((a, b) => a.date < b.date ? -1 : a.date > b.date ? 1 : 0);
  if (!exp.length){ ul.append(el('li', 'note', 'Nothing added yet. Start with your stored water and your go-bag food.')); }
  exp.forEach(item => {
    const n = daysLeft(item.date);
    const li = el('li', 'exp ' + (n < 0 ? 'late' : n <= 30 ? 'soon' : 'ok'));
    const txt = el('div');
    txt.append(el('b', null, item.name));
    const meta = el('span', 'note', nice(item.date) + (item.where ? ' · ' + item.where : ''));
    meta.style.display = 'block'; meta.style.margin = '0';
    txt.append(meta);
    const pill = el('span', 'pill', n < 0 ? 'Expired' : n === 0 ? 'Today' : n === 1 ? 'Tomorrow' : n <= 60 ? n + ' days' : Math.round(n / 30) + ' months');
    const acts = el('div', 'exp-acts');
    const renew = el('button', 'small-btn', 'Replaced');
    renew.type = 'button';
    renew.title = 'Restocked it: move the date ahead by the same amount of time';
    renew.onclick = () => {
      const span = item.span || 0;
      if (span > 0){ item.date = iso(new Date(today0().getTime() + span * DAY)); }
      else { const d = prompt('New "good until" date (YYYY-MM-DD)', item.date); if (!d || !/^\d{4}-\d{2}-\d{2}$/.test(d)) return; item.date = d; }
      saveExp();
    };
    const del = el('button', 'small-btn', 'Remove');
    del.type = 'button';
    del.onclick = () => { if (confirm('Remove "' + item.name + '"?')){ exp = exp.filter(x => x !== item); saveExp(); } };
    acts.append(renew, del);
    li.append(txt, pill, acts);
    ul.append(li);
  });
}

function saveExp(){ keep(EXP_KEY, exp); renderExp(); scheduleExp(); }

function addExp(name, date, where){
  name = (name || '').trim();
  if (!name || !date){ alert('Add a name and a "good until" date.'); return; }
  const span = Math.max(0, Math.round((parseDate(date) - today0()) / DAY));
  exp.push({id: Date.now(), name, date, where: (where || '').trim(), span});
  saveExp();
}

function wireExp(){
  if (!$('expAdd')) return;
  $('expAdd').onclick = () => {
    addExp($('expName').value, $('expDate').value, $('expWhere').value);
    $('expName').value = ''; $('expDate').value = ''; $('expWhere').value = '';
  };
  document.querySelectorAll('.exp-quick').forEach(b => b.onclick = () => {
    const d = new Date(today0()); d.setMonth(d.getMonth() + (+b.dataset.months));
    $('expName').value = b.dataset.name; $('expDate').value = iso(d); $('expName').focus();
  });
  const n = $('expNative');
  if (n) n.textContent = native()
    ? 'Phone reminders are on for this list. If they never show up, allow notifications for Kingdom Ready in your phone settings.'
    : 'Phone reminders come with the Kingdom Ready app on Google Play. Here, check this list now and then.';
  renderExp();
}

/* Notifications: one id range per reminder, rebuilt every time the list
   changes or the app opens, so edits and removals never leave stale alarms. */
const NOTE_BASE = 50000;
async function scheduleExp(){
  const ln = notifier(); if (!ln) return;
  try {
    const pend = await ln.getPending();
    const ours = (pend.notifications || []).filter(x => x.id >= NOTE_BASE);
    if (ours.length) await ln.cancel({notifications: ours.map(x => ({id: x.id}))});
    if (!exp.length) return;
    let perm = await ln.checkPermissions();
    if (perm.display !== 'granted') perm = await ln.requestPermissions();
    if (perm.display !== 'granted') return;
    const now = Date.now(), list = [];
    exp.forEach((item, i) => {
      [[30, 'in 30 days'], [7, 'in 7 days'], [0, 'today']].forEach(([before, words], j) => {
        const at = parseDate(item.date); at.setDate(at.getDate() - before); at.setHours(9, 0, 0, 0);
        if (at.getTime() <= now) return;
        list.push({id: NOTE_BASE + i * 3 + j, title: 'Kingdom Ready: time to restock',
                   body: item.name + ' expires ' + words + (item.where ? ' (' + item.where + ')' : '') + '.',
                   schedule: {at, allowWhileIdle: true}});
      });
    });
    if (list.length) await ln.schedule({notifications: list.slice(0, 60)});
  } catch(e){ console.warn('reminders not scheduled', e); }
}

/* ── family plan ──────────────────────────────────────────────────────── */
const FAM_KEY = 'krFamily';
let fam = load(FAM_KEY, {});
const FAM = [
  {h: 'Meeting places', f: [
    ['meetNear', 'Near home (if there\'s a fire, where do we meet outside?)', 'The big oak tree at the end of the driveway'],
    ['meetHood', 'Outside our neighborhood (if we can\'t get home)', 'The church parking lot on Main St.'],
    ['meetTown', 'Out of town (if we have to evacuate)', 'Grandma\'s house in ...'],
    ['shelter', 'Where we shelter in a tornado', 'Basement, under the stairs']]},
  {h: 'Contacts', f: [
    ['outOfArea', 'Out-of-area contact everyone checks in with (name and phone)', 'Long-distance calls and texts often get through when local ones don\'t'],
    ['doctor', 'Doctors and pharmacy (names and phones)'],
    ['school', 'Schools, daycare and workplaces (phones and pickup plans)'],
    ['insurance', 'Insurance (company and policy numbers)'],
    ['utilities', 'Power, gas and water companies (phones)']]},
  {h: 'Our people', list: 'people', cols: [['name', 'Name'], ['phone', 'Phone'], ['needs', 'Medicines, allergies, medical needs']]},
  {h: 'Who grabs what', list: 'jobs', cols: [['who', 'Who'], ['what', 'Grabs or does what']]},
  {h: 'Around the house', f: [
    ['shutWater', 'Water shut-off is at'],
    ['shutGas', 'Gas shut-off is at (only shut it off if you smell gas or officials tell you to; a professional must turn it back on)'],
    ['shutPower', 'Breaker box is at'],
    ['kits', 'Our go-bags and supplies are kept at'],
    ['pets', 'Pets (names, vet, food, carrier)'],
    ['notes', 'Anything else']]}
];

function renderFam(){
  const host = $('famForm'); if (!host) return;
  host.innerHTML = '';
  FAM.forEach(block => {
    host.append(el('div', 'cat', block.h));
    const card = el('div', 'card');
    if (block.f){
      block.f.forEach(([key, label, hint]) => {
        const f = el('div', 'field');
        const id = 'fam-' + key;
        const lab = el('label', null, label); lab.htmlFor = id;
        const inp = document.createElement('textarea');
        inp.id = id; inp.rows = 2; inp.value = fam[key] || ''; inp.placeholder = hint || '';
        inp.oninput = () => { fam[key] = inp.value; keep(FAM_KEY, fam); };
        f.append(lab, inp); card.append(f);
      });
    } else {
      const rows = fam[block.list] = fam[block.list] || [];
      const tbl = el('div', 'famrows');
      const draw = () => {
        tbl.innerHTML = '';
        rows.forEach((r, i) => {
          const row = el('div', 'famrow');
          block.cols.forEach(([k, label]) => {
            const inp = document.createElement('input');
            inp.type = k === 'phone' ? 'tel' : 'text'; inp.placeholder = label; inp.value = r[k] || '';
            inp.setAttribute('aria-label', label);
            inp.oninput = () => { r[k] = inp.value; keep(FAM_KEY, fam); };
            row.append(inp);
          });
          const x = el('button', 'small-btn', 'Remove'); x.type = 'button';
          x.onclick = () => { rows.splice(i, 1); keep(FAM_KEY, fam); draw(); };
          row.append(x);
          tbl.append(row);
        });
        const add = el('button', 'small-btn', '+ Add'); add.type = 'button';
        add.onclick = () => { rows.push({}); keep(FAM_KEY, fam); draw(); tbl.querySelector('.famrow:last-of-type input').focus(); };
        tbl.append(add);
      };
      if (!rows.length) rows.push({});
      draw();
      card.append(tbl);
    }
    host.append(card);
  });
  const clr = $('famClear');
  if (clr) clr.onclick = () => { if (confirm('Clear the whole family plan on this device?')){ fam = {}; keep(FAM_KEY, fam); renderFam(); } };
}

/* ── recommended gear (affiliate links) ───────────────────────────────── */
/* HOW TO TURN ON LINKS (see KINGDOM-READY-NOTES.md):
   - amazonTag: your Amazon Associates tracking id, like "kingdomready-20".
     Amazon links only show on the website, never inside the Play app:
     Amazon's rules for apps don't allow its pages inside an app like this one.
   - For a brand program (ReadyWise, EcoFlow, LifeStraw...), paste your
     affiliate link into that item's "link". Those show everywhere.
   - webOnly: true keeps a brand link on the website and out of the Play app.
     Remove it once that brand confirms links are allowed inside an app.
   - code and deal: a coupon code and what it saves. Only use codes from your
     Awin offers list; other codes can cost you the commission. To take one
     down, delete both from the item.
   - cat: which category the item goes in (the ids in SHOP.cats).
   - asin: Amazon's product number, to open that exact product. amazon: opens a search.
   - go: replaces the "Check price at..." line, for links that open a store page
     with several products instead of this one.
   - own: true means the picture is a photo we took ourselves.
   - note: on a category, a caution shown above its products.
   - img: its picture, in img/gear/. To use a real photo, add the photo to that
     folder and change the file name here.
   - photo: the web address of the store's own photo, shown unchanged. The img
     drawing takes its place when there is no signal.
   An item with nothing to link to stays hidden, a category with no items stays
   hidden, and the whole section stays hidden until at least one item has a link. */
/* Shown on the supplement pages. */
const WELL = 'These are foods and supplements, not medicine. The FDA has not evaluated them, and they are not meant to diagnose, treat, cure or prevent any disease. Talk to your doctor or pharmacist first if you take medicine, are pregnant or nursing, have a health condition, or are buying for a child. Never use them in place of emergency care or prescriptions.';
// Josh Truex (owner) said yes by email on December 26, 2026: their photos are fine as long as they
// promote his products and nothing else, and the links are allowed inside the Android app.
const MRL_PIC = 'https://cdn.shopify.com/s/files/1/0072/8167/2237/files/';
const MRL = 'Modern Roots Life', MRL_URL = 'https://www.modernrootslife.com/products/', MRL_REF = '?bg_ref=yrBqBUq2J8';
// My Patriot Supply (affiliate 1418). Sean Montana sent these product links by email on December 29, 2026.
// Each one is the page address plus MPS_REF. The blank _ef_transaction_id is how he sent them.
const MPS = 'My Patriot Supply', MPS_URL = 'https://www.rzmaf8trk.com/39CJBZ7/2CTPL/', MPS_P = 'https://www.mypatriotsupply.com/products/', MPS_REF = '?_ef_transaction_id=&utm_source=everflow&utm_medium=aff&utm_campaign=&utm_term=1418&utm_content=&oid=1&affid=1418';
// BTECH (formerly BaoFeng Tech). Michael's affiliate id is michael777, added to the end of any product address.
// Katy at BTECH sales said yes by email on December 24, 2026: their product photos are fine
// next to these links, on the site and in the app, and the links are allowed inside the Android app.
const BT = 'BTECH', BT_URL = 'https://baofengtech.com/product/', BT_REF = '/ref/michael777/';
const SHOP = {
  // Wide tiles at the bottom of the Gear page that open a whole store.
  stores: [
    {brand: BT, name: 'Shop the Full BTECH Radio Store', sub: 'Radios, antennas, batteries and cables →', img: 'bt-store.webp', link: 'https://baofengtech.com/ref/michael777/'},
    {brand: MPS, name: 'Shop the Full My Patriot Supply Store', sub: 'Food, water, power and survival gear →', img: 'mps-store.webp', link: MPS_URL},
    {brand: MRL, name: 'Shop the Full Modern Roots Life Store', sub: 'Everything they carry, beyond what we list here →', img: 'cat-store.svg', photo: MRL_PIC + 'deluxe-capsules-ocean-blue_cfbacba2-9818-4ada-a5d9-675af081f64b.png?v=1794698538&width=640', link: 'https://www.modernrootslife.com/kingdomready'}
  ],
  amazonTag: 'kingdomready-20',
  cats: [
    {id: 'power', name: 'Backup Power', sub: 'Power stations and solar', img: 'cat-power.svg', wide: true},
    {id: 'water', name: 'Clean Water', sub: 'Filters for home and go-bag', img: 'cat-water.svg'},
    {id: 'food', name: 'Food Storage', sub: 'Long shelf life meals', img: 'cat-food.svg'},
    {id: 'light', name: 'Light and Radio', sub: 'See and hear in the dark', img: 'cat-light.svg'},
    {id: 'aid', name: 'First Aid and Safety', sub: 'Trauma kit and CO alarm', img: 'cat-aid.svg'},
    {id: 'nutri', name: 'Nutrition Backup', sub: 'Salt, vitamin C and protein', img: 'cat-nutri.svg', wide: true, note: WELL},
    {id: 'vits', name: 'Vitamins and Minerals', sub: 'Magnesium, B vitamins, cod liver oil', img: 'cat-vits.svg', note: WELL},
    {id: 'gut', name: 'Digestion and Daily Care', sub: 'Fiber, probiotics, oral care', img: 'cat-gut.svg', note: WELL},
    {id: 'lotion', name: 'Magnesium Lotions', sub: 'Small jars for home or bag', img: 'cat-lotion.svg', note: 'For external use only. Keep away from eyes and broken skin, and test a small spot first. Ask your doctor before using these if you are pregnant or for a young child.'},
    {id: 'packs', name: 'Wellness Packages', sub: 'Bundles to start with', img: 'cat-packs.svg', note: WELL}
  ],
  items: [
    {cat: 'power', brand: 'BLUETTI', name: 'BLUETTI Elite 30 V2', spec: 'Small: 288Wh, 600W', why: 'Phones, lights, radios and small electronics. A good first step for a 30-day kit. Shown in pink. It also comes in gray.', img: 'power-small.svg', photo: 'https://cdn.shopify.com/s/files/1/0536/3390/8911/files/Elite30v2_3x_b7ef9c6f-e533-4aa1-b094-81a506edb66d.webp?v=1761033159&width=640', link: 'https://tidd.ly/4AF8e4N', code: 'AFF5OFF', deal: '5% off'},
    {cat: 'power', brand: 'BLUETTI', name: 'BLUETTI Elite 100 V2 + 200W Solar', spec: 'Medium: 1,024Wh, 1,800W', why: 'Comes with a solar panel, so it can recharge in a long outage. Check shipping dates.', img: 'power-solar.svg', photo: 'https://cdn.shopify.com/s/files/1/0536/3390/8911/files/Elite_100_V2_SP200L_1x_db5dde36-2ffb-4239-ad88-cf64d79bc907.png?v=1750823601&width=640', link: 'https://tidd.ly/4Ddpil4', code: 'ELITE5OFF', deal: '5% off'},
    {cat: 'power', brand: 'BLUETTI', name: 'BLUETTI Pioneer Na', spec: 'For the cold: 900Wh, 1,500W', why: 'A sodium battery made for winter outages. It charges down to 5°F and runs down to -13°F. Store it indoors between uses. Solar panels sold separately. Weighs about 35 pounds.', img: 'power-any.svg', photo: 'https://cdn.shopify.com/s/files/1/0536/3390/8911/files/Pioneer_Na.webp?v=1788919881&width=640', link: 'https://www.awin1.com/cread.php?awinmid=59271&awinaffid=3187933&ued=https%3A%2F%2Fwww.bluettipower.com%2Fproducts%2Fsodium-ion-battery-pioneer-na&platform=ma', code: 'NaAFF6', deal: '5% off'},
    {cat: 'power', brand: 'BLUETTI', name: 'BLUETTI Elite 200 V2', spec: 'Large: 2,080Wh, 2,600W', why: 'A refrigerator and other larger loads. Solar panels sold separately. Check shipping dates.', img: 'power-large.svg', photo: 'https://cdn.shopify.com/s/files/1/0536/3390/8911/files/Elite_200_1x_e7cbf175-d668-442f-bd90-0b237d8138b0.webp?v=1794387212&width=640', link: 'https://tidd.ly/4li99nX', code: 'AFF5OFF', deal: '5% off'},
    {cat: 'power', brand: MPS, name: 'Grid Doctor 65W Power Bank + 15W Solar', spec: 'Pocket size: 20,000mAh', why: 'Keeps phones and small USB devices going from a go-bag. The panel recharges it in the sun.', img: 'mps-powerbank.webp', link: MPS_P + '65w-power-bank-w-15w-solar-panel' + MPS_REF, go: 'See it at My Patriot Supply →'},
    {cat: 'power', brand: MPS, name: 'Grid Doctor 300 + 100W Solar', spec: 'Small: 320Wh, 300W', why: 'Comes with a solar panel. For phones, lights, radios and a laptop. Not for anything over 300 watts.', img: 'mps-gd300.webp', link: MPS_P + 'solar-generator-300w-by-grid-doctor' + MPS_REF, go: 'See it at My Patriot Supply →'},
    {cat: 'power', brand: MPS, name: 'Grid Doctor 3300', spec: 'Large: 2,048Wh battery', why: 'The store lists 3,300W, but the unit in the photo is marked 2200W. Check the label before you plug in big loads. Solar panels sold separately. Weighs about 57 pounds.', img: 'mps-gd3300.webp', link: MPS_P + '3300-solar-generator-system-w-emp-intercept-technology-by-grid-doctor' + MPS_REF, go: 'See it at My Patriot Supply →'},
    {cat: 'power', name: 'More solar generators', why: 'Compare other portable power stations. They run indoors with no fumes.', img: 'power-any.svg', amazon: 'portable power station solar generator', link: ''},
    // Michael owns this one. The link searches Amazon for this exact model.
    {cat: 'water', name: 'Purewell Gravity Water Filter', spec: 'What we use at home: 2.25 gallons', why: 'We use ours every day, and it works really well. It comes with black carbon filters. We swapped ours for the Purewell ceramic ones, sold separately. If water may have germs in it, boil or disinfect it first.', img: 'purewell.webp', own: true, amazon: 'Purewell gravity water filter system 2.25G PW-OB', link: ''},
    {cat: 'water', name: 'Purewell Ceramic Filters', spec: 'The filters we use in ours', why: 'They fit the Purewell system, and you can wash and reuse them. Check the pack size and that they fit your system before you order.', img: 'purewell-ceramic.webp', own: true, amazon: 'Purewell PF-4 ceramic 3-stage purification elements', link: ''},
    {cat: 'water', brand: MPS, name: 'Emergency Drinking Water Pouches', spec: '64 pouches, about 2 gallons', why: 'Sealed 4-ounce pouches for a car or go-bag, with a shelf life of up to 5 years. Store more water than this at home.', img: 'mps-water-pouch.webp', link: MPS_P + 'ready-hour-emergency-water-pouch-case-64-pouches' + MPS_REF, go: 'See it at My Patriot Supply →'},
    {cat: 'water', brand: MPS, name: 'Aquamira Water Treatment Drops', spec: '2 oz, treats up to 60 gallons', why: 'Helps keep stored drinking water fresh. Not a way to make unsafe water safe. Follow the label.', img: 'mps-drops.webp', link: MPS_P + 'water-treatment-drops-2oz-with-droppers-by-aquamira' + MPS_REF, go: 'See it at My Patriot Supply →'},
    {cat: 'water', brand: MPS, name: 'Alexapure Pitcher Filter', spec: '10 cups, filter lasts up to 100 gallons', why: 'For drinking water at home. If water may have germs in it, boil or disinfect it first.', img: 'mps-pitcher.webp', link: MPS_P + 'alexapure-pitcher-water-filter' + MPS_REF, go: 'See it at My Patriot Supply →'},
    {cat: 'water', name: 'Other gravity water filters', why: 'Compare other sizes and brands. They work without power.', img: 'water-filter.svg', amazon: 'gravity water filter system', link: ''},
    {cat: 'water', name: 'Personal water filter straw', why: 'For every go-bag.', img: 'water-straw.svg', amazon: 'personal water filter straw', link: ''},
    {cat: 'food', brand: MPS, name: '72-Hour Food Kit', spec: '1 person, 3 days', why: 'About 2,000 calories a day. You need water and a way to boil it. A low-cost way to taste it before you buy more. Sold out as of December 29. They hope to have it back by mid-January.', img: 'mps-72hour.webp', link: MPS_P + '72-hour-kit-sample-pack' + MPS_REF, go: 'See it at My Patriot Supply →'},
    {cat: 'food', brand: MPS, name: '4-Week Emergency Food Supply', spec: '1 person, 4 weeks', why: '16 kinds of food at about 2,000 calories a day, with a shelf life of up to 25 years. Fits the 30-day list. Check shipping dates.', img: 'mps-4week.webp', link: MPS_P + '4-week-emergency-food-supply-2-000-calories-day' + MPS_REF, go: 'See it at My Patriot Supply →'},
    {cat: 'food', brand: MPS, name: 'MRE Case with Heaters', spec: '12 meals, 1,100 to 1,300 calories each', why: 'Heats with a little water and no stove. Shelf life is up to 3 years, so rotate these.', img: 'mps-mre.webp', link: MPS_P + '12-mre-case-pack-with-heaters' + MPS_REF, go: 'See it at My Patriot Supply →'},
    {cat: 'food', name: 'Emergency food supply', why: 'Long shelf life meals for the 30 and 90-day lists.', img: 'food-bucket.svg', amazon: 'emergency food supply bucket 25 year', link: ''},
    // Michael owns these. The link searches Amazon for this model with the long antenna.
    {cat: 'light', name: 'Baofeng UV-5R Radios with Long Antenna', spec: 'What we use: a budget 2-pack', why: 'I highly recommend these on a budget. Get the long antenna. They pick up National Weather Service radio, and anyone can listen. Talking takes a ham license, except in a life-threatening emergency. No automatic storm alerts, so keep a weather radio too.', img: 'baofeng.webp', own: true, amazon: 'Baofeng UV-5R 2 pack long antenna', link: ''},
    {cat: 'light', brand: BT, name: 'BTECH FRS-B1 Radios', spec: '2-pack, no license needed', why: 'The easy choice for a family: charge them and start talking. They also pick up NOAA weather radio. Expect about half a mile in town and more in open country.', img: 'bt-frs.webp', link: BT_URL + 'frs-b1' + BT_REF},
    {cat: 'light', brand: BT, name: 'BTECH GMRS-V2 Radio', spec: 'One radio, 5 watts', why: 'More power, and it can use repeaters to reach farther. Needs an FCC license, but there is no test: $35 for 10 years, and it covers your family. Picks up NOAA weather radio.', img: 'bt-gmrs.webp', link: BT_URL + 'gmrs-v2' + BT_REF},
    {cat: 'light', brand: BT, name: 'BaoFeng BF-F8HP Ham Radio', spec: 'One radio, up to 8 watts', why: 'A step up from the UV-5R, with more power and a bigger battery. UV-5R accessories fit it. You need a ham license to talk on it.', img: 'bt-ham.webp', link: BT_URL + 'bf-f8hp' + BT_REF},
    {cat: 'light', brand: BT, name: 'BaoFeng BF-F8HP PRO Ham Radio', spec: 'One radio, up to 10 watts, GPS', why: 'The most features of the ham radios here: built-in GPS, three ham bands, 1,000 channels and USB-C charging. Picks up NOAA weather radio. You need a ham license to talk on it.', img: 'bt-pro.webp', link: BT_URL + 'bf-f8hp-pro' + BT_REF},
    {cat: 'light', brand: BT, name: 'BaoFeng UV-82HP Ham Radio', spec: 'One radio, up to 8 watts', why: 'Two talk buttons, so you can switch between two channels without looking down. Comes with an earpiece and charger. You need a ham license to talk on it.', img: 'bt-82.webp', link: BT_URL + 'uv-82hp' + BT_REF},
    {cat: 'light', brand: BT, name: 'Nagoya NA-771 Long Antenna', spec: '15.6 inches', why: 'A longer antenna for BaoFeng ham radios like the UV-5R. Check that it fits your model before you order.', img: 'bt-antenna.webp', link: BT_URL + 'nagoya-na-771' + BT_REF},
    {cat: 'light', brand: BT, name: 'Nagoya NA-F30G Foldable Antenna', spec: '30 inches, for GMRS and MURS', why: 'Folds down to pack in a bag. Tuned for GMRS and MURS, not the ham bands, so for a UV-5R get the NA-771 instead. Needs a radio with a removable antenna and a matching SMA-Female fit.', img: 'bt-fold.webp', link: BT_URL + 'na-f30g' + BT_REF},
    {cat: 'light', name: 'Midland WR120B Weather Alert Radio', spec: 'For home: wakes you for your county', why: 'Sits by the bed and sounds a loud alarm for National Weather Service warnings. Set it for your county, so other counties do not wake you. Plugs into the wall, with 3 AA batteries (not included) for backup. No crank or AM/FM.', img: 'light-radio.svg', asin: 'B00176T9OY', link: ''},
    {cat: 'light', name: 'Midland ER310PRO Crank Radio', spec: 'For a go-bag or long outage', why: 'NOAA weather alerts plus AM/FM, a flashlight and a 10,000 mAh battery that can charge a phone. Recharges by USB-C, sun or hand crank. It does not take AA batteries, so keep it charged.', img: 'light-radio.svg', amazon: 'Midland ER310PRO emergency crank weather radio', link: ''},
    {cat: 'light', name: 'Other NOAA weather radios', spec: 'Hand-crank or battery', why: 'Compare other brands and prices. Alerts for tornado and flood warnings can still come through when cell service is down.', img: 'light-radio.svg', amazon: 'NOAA weather radio hand crank', link: ''},
    {cat: 'light', name: 'Headlamps', why: 'Hands-free light, one per person.', img: 'light-headlamp.svg', amazon: 'LED headlamp rechargeable', link: ''},
    {cat: 'aid', name: 'First aid kit with trauma supplies', why: 'Bleeding control, burns and everyday cuts.', img: 'aid-kit.svg', amazon: 'first aid kit trauma', link: ''},
    {cat: 'aid', name: 'Carbon monoxide detector', spec: 'With battery backup', why: 'One near every bedroom, especially if you run a generator or wood stove.', img: 'aid-co.svg', amazon: 'carbon monoxide detector battery', link: ''},
    // Modern Roots Life (approved December 2026, 20%).
    {cat: 'nutri', brand: MRL, name: 'Salt of Life Sea Salt', spec: 'High mineral sea salt', why: 'Salt keeps for years when it stays dry. For cooking and seasoning stored food.', img: 'mrl-salt.svg', photo: MRL_PIC + 'salt-of-life-high-mineral-sea-salt-v4.jpg?v=1789254675&width=640', link: MRL_URL + 'saltoflife' + MRL_REF},
    {cat: 'nutri', brand: MRL, name: 'Adrenal Cocktail', spec: 'Powder or capsules', why: 'Camu camu, sea salt and potassium bicarbonate, about 330 mg sodium per serving. Not a substitute for oral rehydration salts.', img: 'mrl-adrenal.svg', photo: MRL_PIC + 'Adrenal-Cocktail-150-Capsules.jpg?v=1794675587&width=640', link: MRL_URL + 'adrenalcocktail' + MRL_REF},
    {cat: 'nutri', brand: MRL, name: 'Camu Camu Vitamin C Powder', why: 'Vitamin C from fruit, for when fresh produce runs short.', img: 'mrl-camu.svg', photo: MRL_PIC + 'Camu-Camu-100-Capsules.jpg?v=1794677087&width=640', link: MRL_URL + 'camucamupowder' + MRL_REF},
    {cat: 'nutri', brand: MRL, name: 'Grass Fed Collagen Peptides', spec: 'Protein powder', why: 'Protein that mixes into drinks or food without cooking.', img: 'mrl-collagen.svg', photo: MRL_PIC + 'Grass-Fed-Collagen-Powder-1lb.png?v=1794695734&width=640', link: MRL_URL + '100percentgrassfedcollagenproteinpowder' + MRL_REF},
    {cat: 'vits', brand: MRL, name: 'Magnesium Bis-Glycinate', spec: 'Capsules', why: 'The magnesium the store suggests for evenings.', img: 'mrl-mag-night.svg', photo: MRL_PIC + 'Modern_Roots_Magnersium_Bisglyinate_bottle_Mocku_-_front_f9e0947e-ec06-4769-92bb-64e3cb244511.png?v=1776626168&width=640', link: MRL_URL + 'magnesiumbis-glycinatecapsules' + MRL_REF},
    {cat: 'vits', brand: MRL, name: 'Magnesium Malate', spec: 'Capsules', why: 'The magnesium the store suggests for daytime.', img: 'mrl-mag-day.svg', photo: MRL_PIC + 'Modern_Roots_Magnersium_Malate_bottle_Mockup_-_front.png?v=1774979210&width=640', link: MRL_URL + 'magnesiummalatecapsules' + MRL_REF},
    {cat: 'vits', brand: MRL, name: 'Bi-Carbonate Electrolytes Powder', spec: '75 servings', why: 'Mostly magnesium, with very little sodium. Do not use it to treat dehydration. Use oral rehydration salts for that.', img: 'mrl-electro.svg', photo: MRL_PIC + 'Ezzies-Electrolytes.png?v=1794695738&width=640', link: MRL_URL + 'electrolytepowder' + MRL_REF},
    {cat: 'vits', brand: MRL, name: 'Potassium Bi-Carbonate Powder', spec: 'USP grade', why: 'Measure carefully: too much potassium is dangerous. Do not use it with kidney disease, heart or blood pressure medicine unless your doctor says so.', img: 'mrl-potassium.svg', photo: MRL_PIC + 'Potassium-Bicarbonate-4oz.png?v=1794695731&width=640', link: MRL_URL + 'mrl-potassium-bi-carbonate-powder-adrenal-cocktails-and-more' + MRL_REF},
    {cat: 'vits', brand: MRL, name: 'B-Vitamin Complex', spec: 'From whole foods', why: 'B vitamins to back up a stored-food diet.', img: 'mrl-b.svg', photo: MRL_PIC + 'B-Vitamin-Complex-100-Capsules.jpg?v=1794676959&width=640', link: MRL_URL + 'bvitamincomplex' + MRL_REF},
    {cat: 'vits', brand: MRL, name: 'FIQ Cod Liver Oil', spec: 'Capsules', why: 'Vitamins A and D. Vitamin A adds up, so count it with liver products and stay within the label.', img: 'mrl-cod.svg', photo: MRL_PIC + 'Fiq_products_0002_Cod-Liver_Jpg_image-Photoroom_3.jpg?v=1765211029&width=640', link: MRL_URL + 'morleys-cod-liver-iq-capsules-real-vitamin-a-d' + MRL_REF},
    {cat: 'vits', brand: MRL, name: 'FIQ Recuperate', spec: '60 capsules', why: 'Copper (2 mg) and boron (3 mg) with beef liver, spirulina and turmeric.', img: 'mrl-copper.svg', photo: MRL_PIC + 'recuperate_iq_on_lb_collagen_background.png?v=1765130551&width=640', link: MRL_URL + 'morleys-recuperate-iq-copper-and-boron' + MRL_REF},
    {cat: 'vits', brand: MRL, name: 'FIQ Wheat Germ Oil', spec: 'Capsules', why: 'Whole food vitamin E.', img: 'mrl-wheat.svg', photo: MRL_PIC + 'Fiq_products_0000_WheatGermjpgimage-Photoroom_2.jpg?v=1765210183&width=640', link: MRL_URL + 'wheat-germ-oil-iq-whole-food-vitamin-e-and-selenium' + MRL_REF},
    {cat: 'gut', brand: MRL, name: 'Daily Biotic', spec: 'Pre and probiotic', why: 'Needs no refrigeration, so it works without power. Use within 6 months of opening.', img: 'mrl-biotic.svg', photo: MRL_PIC + 'Daily-Biotic-30-Capsules.png?v=1794695738&width=640', link: MRL_URL + 'probiotic-prebioticcapsules' + MRL_REF},
    {cat: 'gut', brand: MRL, name: 'FIQ Digestive Enzymes', spec: 'Capsules', why: 'Full spectrum digestive enzymes.', img: 'mrl-digest.svg', photo: MRL_PIC + 'Fiq_products_0001_Digestjpgimage-Photoroom.jpg?v=1765210407&width=640', link: MRL_URL + 'digest-iq-full-spectrum-digestive-enzyme-capsules' + MRL_REF},
    {cat: 'gut', brand: MRL, name: 'Micro-Fiber', spec: 'Capsules or powder', why: 'Psyllium, chia and flax. Stored food is often low in fiber. Always take it with plenty of water, and skip it if water is short.', img: 'mrl-fiber.svg', photo: MRL_PIC + 'Micro-Fiber-100-Capsules.png?v=1794695733&width=640', link: MRL_URL + 'microfibergutcolonsupport' + MRL_REF},
    {cat: 'gut', brand: MRL, name: 'Oral Hydrate', spec: 'Xylitol capsules', why: 'A mouth rinse you open, swish and spit. Xylitol can kill dogs, so keep it sealed and out of reach.', img: 'mrl-oral.svg', photo: MRL_PIC + 'Oral-Hydrate-200-Capsules.png?v=1794695734&width=640', link: MRL_URL + 'oralhydratexylitol' + MRL_REF},
    {cat: 'gut', brand: MRL, name: 'Detox BOMB', spec: 'Powder', why: 'Activated charcoal and food-grade diatomaceous earth. Charcoal can block medicine, so keep them at least 2 hours apart. Avoid breathing the dust. Not for poisoning: call Poison Control at 1-800-222-1222.', img: 'mrl-detox.svg', photo: MRL_PIC + 'Detox-Bomb-150g.png?v=1794695733&width=640', link: MRL_URL + 'detoxbombpowder' + MRL_REF},
    {cat: 'gut', brand: MRL, name: 'Empty Capsules', spec: 'Pork free, bovine', why: 'For filling your own herbs and powders.', img: 'mrl-caps.svg', photo: MRL_PIC + 'Empty-Capsules-100.png?v=1794695733&width=640', link: MRL_URL + 'emptycapsules' + MRL_REF},
    {cat: 'lotion', brand: MRL, name: 'Deep Tissue Lotion', spec: 'Winter mint', why: 'Magnesium and MSM lotion for after hard work.', img: 'mrl-mint.svg', photo: MRL_PIC + 'Deep_Tissue_Lotion_Final.png?v=1779821372&width=640', link: MRL_URL + 'that-all-day-deep-tissue' + MRL_REF},
    {cat: 'lotion', brand: MRL, name: 'Way Walker Lotion', spec: 'Sweet Spanish rosemary', why: 'Magnesium and MSM lotion.', img: 'mrl-rosemary.svg', photo: MRL_PIC + 'Way_Walker_Lotion_Final.png?v=1779822115&width=640', link: MRL_URL + 'that-all-day-way-walker' + MRL_REF},
    {cat: 'lotion', brand: MRL, name: 'Bring Me To Life Lotion', spec: 'Lemon and juniper', why: 'Magnesium and MSM lotion.', img: 'mrl-lemon.svg', photo: MRL_PIC + 'Life_Lotion_Final.png?v=1779823913&width=640', link: MRL_URL + 'that-all-day-bring-me-to-life' + MRL_REF},
    {cat: 'lotion', brand: MRL, name: 'Peaceful Prayer Lotion', spec: 'Frankincense', why: 'Magnesium and MSM lotion.', img: 'mrl-frank.svg', photo: MRL_PIC + 'Peaceful_Prayer_Lotion_Final.png?v=1779744568&width=640', link: MRL_URL + 'that-all-day-peaceful-prayer' + MRL_REF},
    {cat: 'lotion', brand: MRL, name: 'Mix and Match 3 Pack', spec: 'Choose any 3', why: 'Pick three lotions in one order.', img: 'mrl-mix3.svg', photo: MRL_PIC + 'Mix_and_Match_3_Pack.png?v=1779734659&width=640', link: MRL_URL + 'magnesiumlotions-alldaymixmatch3pack' + MRL_REF},
    {cat: 'packs', brand: MRL, name: 'Simple Start Package', spec: '4 products', why: 'Sea salt, beef liver, magnesium and Adrenal Cocktail.', img: 'mrl-pack4.svg', photo: MRL_PIC + 'simple-start-ocean-blue_229e018e-3fec-45e4-99b7-1b97b5965577.png?v=1794698537&width=640', link: MRL_URL + 'protocol-essentials-basics-package-copy' + MRL_REF},
    {cat: 'packs', brand: MRL, name: 'Essentials Basics Package', spec: '6 products', why: 'Adds cod liver oil and a probiotic to the salt, liver and magnesium.', img: 'mrl-pack6.svg', photo: MRL_PIC + 'basics-capsules-ocean-blue_479f8cfe-ea74-4e92-93e9-e29b76483ff9.png?v=1794698537&width=640', link: MRL_URL + 'protocol-essentials-basics-package' + MRL_REF},
    {cat: 'packs', brand: MRL, name: 'Essentials Optimal Package', spec: '12 products', why: 'The Basics plus collagen, fiber, digestive enzymes and more.', img: 'mrl-pack8.svg', photo: MRL_PIC + 'optimal-capsules-ocean-blue_e0f44e85-94f4-4b90-afef-4662a6ebe4a9.png?v=1794698538&width=640', link: MRL_URL + 'protocol-essentials-optimal-package' + MRL_REF},
    {cat: 'packs', brand: MRL, name: 'Essentials Deluxe Package', spec: '15 products', why: 'The Optimal plus B vitamins, wheat germ oil and tallow lotion.', img: 'mrl-pack9.svg', photo: MRL_PIC + 'deluxe-capsules-ocean-blue_cfbacba2-9818-4ada-a5d9-675af081f64b.png?v=1794698538&width=640', link: MRL_URL + 'protocol-essentials-deluxe-package' + MRL_REF},
    {cat: 'packs', brand: MRL, name: 'Food Log and Nutrition Analysis', spec: 'A service, not a product', why: 'Send in a food log and get a written review from the store.', img: 'mrl-log.svg', photo: MRL_PIC + '7Day.png?v=1787274781&width=640', link: MRL_URL + '7-day-food-log-two-week-nutrition-analysis' + MRL_REF}
  ]
};

function gearUrl(it){
  if (it.link) return it.webOnly && native() ? '' : it.link;
  if (SHOP.amazonTag && !native() && it.asin)
    return 'https://www.amazon.com/dp/' + it.asin + '?tag=' + encodeURIComponent(SHOP.amazonTag);
  if (SHOP.amazonTag && !native() && it.amazon)
    return 'https://www.amazon.com/s?k=' + encodeURIComponent(it.amazon) + '&tag=' + encodeURIComponent(SHOP.amazonTag);
  return '';
}
function gearPic(file, photo){
  const p = el('img', 'gpic');
  p.alt = '';
  if (photo){
    // The store's own photo, unchanged. With no signal, our drawing shows instead.
    p.classList.add('gphoto');
    p.loading = 'lazy';
    p.onerror = () => { p.onerror = null; p.classList.remove('gphoto'); p.src = 'img/gear/' + file; };
    p.src = photo;
  } else p.src = 'img/gear/' + file;
  return p;
}
/* Drawings are .svg files. Anything else is a real product photo. */
function gearPicNote(items){
  const photos = [...new Set(items.filter(it => !it.own && (it.photo || !/\.svg$/.test(it.img))).map(it => it.brand))];
  const mine = items.filter(it => it.own).map(it => it.name);
  const own = mine.length ? 'We took the ' + mine.join(' and ') + (mine.length > 1 ? ' photos' : ' photo') + ' ourselves.' : '';
  if (!photos.length && !own) return 'Pictures are drawings, not photos of the exact product.';
  return [own, photos.length ? (own ? 'Other product' : 'Product') + ' photos are from ' + photos.join(' and ') + '.' : ''].filter(Boolean).join(' ') + (items.some(it => !it.photo && /\.svg$/.test(it.img)) ? ' The other pictures are drawings, not photos of the exact product.' : '');
}
/* The disclosure names every company whose links are showing. */
function gearDisclosure(items){
  const out = [];
  // Amazon requires this exact sentence wherever its links appear.
  if (items.some(it => !it.link)) out.push('As an Amazon Associate I earn from qualifying purchases.');
  const brands = [...new Set(items.filter(it => it.link).map(it => it.brand || 'some other'))];
  if (brands.length){
    const list = brands.length > 1 ? brands.slice(0, -1).join(', ') + ' and ' + brands[brands.length - 1] : brands[0];
    out.push('Kingdom Ready ' + (out.length ? 'also ' : '') + 'earns a commission when you buy through ' + list + ' links.');
  }
  out.push('This is at no extra cost to you, and it helps keep the app free.');
  return out.join(' ');
}

/* Copy text to the clipboard. The second way is for older browsers. */
async function copyText(text){
  try { await navigator.clipboard.writeText(text); return true; } catch (e) {}
  const t = el('textarea'); t.value = text; t.readOnly = true;
  t.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
  document.body.append(t); t.select(); t.setSelectionRange(0, text.length);
  let ok = false;
  try { ok = document.execCommand('copy'); } catch (e) {}
  t.remove();
  return ok;
}
/* The coupon box on a product card: tap it to copy the code. */
function codeButton(it){
  const b = el('button', 'gcode'), say = el('span', 'gcopy', 'Tap to copy');
  b.type = 'button';
  say.setAttribute('aria-live', 'polite');
  b.append('Code ', el('b', null, it.code), el('i', null, it.deal), say);
  let timer;
  b.onclick = async () => {
    const ok = await copyText(it.code);
    b.classList.toggle('done', ok);
    say.textContent = ok ? 'Copied ✓' : 'Press and hold the code to copy';
    clearTimeout(timer);
    timer = setTimeout(() => { b.classList.remove('done'); say.textContent = 'Tap to copy'; }, 2500);
    b.focus({preventScroll: true});
  };
  return b;
}

/* #gear is a grid of categories. Each one opens its own page (#gear-power...). */
function renderGear(){
  const host = $('gearList'), sec = $('gear');
  if (!host || !sec) return;
  host.innerHTML = '';
  const live = SHOP.items.filter(gearUrl);
  let after = sec;
  SHOP.cats.forEach(c => {
    const items = live.filter(it => it.cat === c.id);
    if (!items.length) return;
    const t = el('a', 'tile gcat' + (c.wide ? ' wide' : ''));
    t.href = '#gear-' + c.id;
    t.append(gearPic(c.img), el('b', null, c.name), el('i', null, c.sub));
    host.append(t);

    const page = el('section', 'page gearpage'), wrap = el('div', 'wrap'), grid = el('div', 'gprods');
    page.id = 'gear-' + c.id;
    page.dataset.back = 'gear';
    items.forEach(it => {
      // The link in the name stretches over the whole card (see .glink::after),
      // so the copy button can sit on top of it and be tapped on its own.
      const card = el('div', 'gprod'), h = el('h3'), a = el('a', 'glink', it.name);
      a.href = gearUrl(it); a.target = '_blank'; a.rel = 'sponsored noopener';
      h.append(a);
      card.append(gearPic(it.img, it.photo), h);
      if (it.spec) card.append(el('span', 'gspec', it.spec));
      card.append(el('p', null, it.why));
      if (it.code) card.append(codeButton(it));
      card.append(el('span', 'go', it.go ? it.go : it.link ? 'Check price at ' + (it.brand || 'store') + ' →' : 'See on Amazon →'));
      grid.append(card);
    });
    wrap.append(el('h2', null, c.name), el('p', 'note gdisc', gearDisclosure(live)));
    if (c.note) wrap.append(el('p', 'note', c.note));
    wrap.append(grid);
    if (items.some(it => it.code)) wrap.append(el('p', 'note', 'Tap a code to copy it, then paste it in at checkout. One code per order. Stores can change or end a code at any time.'));
    wrap.append(
      el('p', 'note', gearPicNote(items)));
    page.append(wrap);
    after.after(page); after = page;
  });
  SHOP.stores.filter(gearUrl).forEach(st => {
    const t = el('a', 'tile gcat wide');
    t.href = gearUrl(st); t.target = '_blank'; t.rel = 'sponsored noopener';
    t.append(gearPic(st.img, st.photo), el('b', null, st.name), el('i', null, st.sub));
    host.append(t);
  });
  sec.hidden = !live.length;
  const disc = $('gearDisclosure');
  if (disc && live.length) disc.textContent = gearDisclosure(live);
}

/* ── start ────────────────────────────────────────────────────────────── */
/* ── one page at a time ───────────────────────────────────────────────
   The home screen is a grid of tiles. Each tile opens its section as its
   own page (#checklist, #family...). The phone's back button returns home,
   because each page is a step in the browser history. */
function route(){
  const id = decodeURIComponent(location.hash.slice(1));
  const sec = id && document.getElementById(id);
  const page = sec && sec.classList.contains('page') && !sec.hidden ? sec : null;
  document.querySelectorAll('section.page.active').forEach(s => s.classList.remove('active'));
  document.body.classList.toggle('paged', !!page);
  const bar = $('pagebar');
  if (bar) bar.hidden = !page;
  // Ad blockers (like Brave Shields) hide shopping links, which would leave the
  // Gear page blank. When that happens, say why instead of showing nothing.
  const note = $('krHiddenNote');
  if (note) note.hidden = true;
  if (page && page.classList.contains('gearpage') && note){
    setTimeout(() => {
      if (!page.classList.contains('active')) return; // already on another page
      const links = [...page.querySelectorAll('a.glink')];
      const seen = links.some(x => x.offsetParent !== null && x.getBoundingClientRect().height > 0);
      const blocked = page.offsetParent === null || page.getBoundingClientRect().height === 0 || (links.length && !seen);
      note.hidden = !blocked;
    }, 400);
  }
  if (page){
    page.classList.add('active');
    const h = page.querySelector('h2');
    $('pageTitle').textContent = h ? h.textContent : '';
    // A gear category goes back to the gear grid; everything else goes home.
    const back = $('pageBack');
    if (back){ back.href = '#' + (page.dataset.back || 'home'); back.textContent = page.dataset.back ? '← Gear' : '← Home'; }
  }
  window.scrollTo(0, 0);
}
window.addEventListener('hashchange', route);
document.addEventListener('click', e => {
  const a = e.target.closest && e.target.closest('#pageBack');
  if (!a) return;
  if (history.state && history.state.krFromHome){ e.preventDefault(); history.back(); }
});
document.addEventListener('click', e => {
  const t = e.target.closest && e.target.closest('a.tile[href^="#"]');
  if (!t || t.getAttribute('href')[0] !== '#') return;
  e.preventDefault();
  history.pushState({krFromHome: true}, '', t.getAttribute('href'));
  route();
});
window.addEventListener('popstate', route);

// Coming back to the app: make the phone draw the page again, in case it lost the picture.
function repaint(){
  const b = document.body;
  b.style.opacity = '.999';
  setTimeout(() => { b.style.opacity = ''; }, 120);
}

function start(){
  // Inside the app there's nothing to install and no app to wait for.
  if (native()){
    const g = $('get-app'); if (g) g.hidden = true;
    // The app can't open PDFs, and everything on those pages is already in here.
    document.querySelectorAll('.pdfonly, .webonly').forEach(x => { x.hidden = true; });
    document.querySelectorAll('.badge').forEach(b => { if (/home screen/i.test(b.textContent)) b.hidden = true; });
  }
  wireExp();
  renderFam();
  renderGear();
  scheduleExp();
  const tg = $('tileGear'); if (tg) tg.hidden = $('gear').hidden;
  route();
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible'){ renderExp(); scheduleExp(); repaint(); } });
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
