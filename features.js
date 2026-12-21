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
   - img: its picture, in img/gear/. To use a real photo, add the photo to that
     folder and change the file name here.
   An item with nothing to link to stays hidden, a category with no items stays
   hidden, and the whole section stays hidden until at least one item has a link. */
const SHOP = {
  amazonTag: 'kingdomready-20',
  cats: [
    {id: 'power', name: 'Backup Power', sub: 'Power stations and solar', img: 'cat-power.svg', wide: true},
    {id: 'water', name: 'Clean Water', sub: 'Filters for home and go-bag', img: 'cat-water.svg'},
    {id: 'food', name: 'Food Storage', sub: 'Long shelf life meals', img: 'cat-food.svg'},
    {id: 'light', name: 'Light and Radio', sub: 'See and hear in the dark', img: 'cat-light.svg'},
    {id: 'aid', name: 'First Aid and Safety', sub: 'Trauma kit and CO alarm', img: 'cat-aid.svg'}
  ],
  items: [
    {cat: 'power', brand: 'BLUETTI', name: 'BLUETTI Elite 30 V2', spec: 'Small: 288Wh, 600W', why: 'Phones, lights, radios and small electronics. A good first step for a 30-day kit.', img: 'power-small.svg', link: 'https://tidd.ly/4AF8e4N', code: 'AFFSALE', deal: '$8 off orders under $1,000', webOnly: true},
    {cat: 'power', brand: 'BLUETTI', name: 'BLUETTI Elite 100 V2 + 200W Solar', spec: 'Medium: 1,024Wh, 1,800W', why: 'Comes with a solar panel, so it can recharge in a long outage. Check shipping dates.', img: 'power-solar.svg', link: 'https://tidd.ly/4Ddpil4', code: 'ELITE5OFF', deal: '5% off', webOnly: true},
    {cat: 'power', brand: 'BLUETTI', name: 'BLUETTI Elite 200 V2', spec: 'Large: 2,080Wh, 2,600W', why: 'A refrigerator and other larger loads. Solar panels sold separately. Check shipping dates.', img: 'power-large.svg', link: 'https://tidd.ly/4li99nX', code: 'AFFSALE', deal: '$8 off orders under $1,000', webOnly: true},
    {cat: 'power', name: 'More solar generators', why: 'Compare other portable power stations. They run indoors with no fumes.', img: 'power-any.svg', amazon: 'portable power station solar generator', link: ''},
    {cat: 'water', name: 'Gravity water filter', why: 'Clean drinking water for the whole family without power.', img: 'water-filter.svg', amazon: 'gravity water filter system', link: ''},
    {cat: 'water', name: 'Personal water filter straw', why: 'For every go-bag.', img: 'water-straw.svg', amazon: 'personal water filter straw', link: ''},
    {cat: 'food', name: 'Emergency food supply', why: 'Long shelf life meals for the 30 and 90-day lists.', img: 'food-bucket.svg', amazon: 'emergency food supply bucket 25 year', link: ''},
    {cat: 'light', name: 'NOAA Weather Radio', spec: 'Hand-crank or battery', why: 'Alerts for tornado and flood warnings even when the power and cell towers are down.', img: 'light-radio.svg', amazon: 'NOAA weather radio hand crank', link: ''},
    {cat: 'light', name: 'Headlamps', why: 'Hands-free light, one per person.', img: 'light-headlamp.svg', amazon: 'LED headlamp rechargeable', link: ''},
    {cat: 'aid', name: 'First aid kit with trauma supplies', why: 'Bleeding control, burns and everyday cuts.', img: 'aid-kit.svg', amazon: 'first aid kit trauma', link: ''},
    {cat: 'aid', name: 'Carbon monoxide detector', spec: 'With battery backup', why: 'One near every bedroom, especially if you run a generator or wood stove.', img: 'aid-co.svg', amazon: 'carbon monoxide detector battery', link: ''}
  ]
};

function gearUrl(it){
  if (it.link) return it.webOnly && native() ? '' : it.link;
  if (SHOP.amazonTag && !native() && it.amazon)
    return 'https://www.amazon.com/s?k=' + encodeURIComponent(it.amazon) + '&tag=' + encodeURIComponent(SHOP.amazonTag);
  return '';
}
function gearPic(file){
  const p = el('img', 'gpic');
  p.src = 'img/gear/' + file; p.alt = '';
  return p;
}
/* The disclosure names every company whose links are showing. */
function gearDisclosure(items){
  const out = [];
  // Amazon requires this exact sentence wherever its links appear.
  if (items.some(it => !it.link)) out.push('As an Amazon Associate I earn from qualifying purchases.');
  const brands = [...new Set(items.filter(it => it.link).map(it => it.brand || 'some other'))];
  if (brands.length){
    const list = brands.length > 1 ? brands.slice(0, -1).join(', ') + ' and ' + brands[brands.length - 1] : brands[0];
    out.push('Kingdom Ready also earns a commission when you buy through ' + list + ' links.');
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
      card.append(gearPic(it.img), h);
      if (it.spec) card.append(el('span', 'gspec', it.spec));
      card.append(el('p', null, it.why));
      if (it.code) card.append(codeButton(it));
      card.append(el('span', 'go', it.link ? 'Check price at ' + (it.brand || 'store') + ' →' : 'See on Amazon →'));
      grid.append(card);
    });
    wrap.append(el('h2', null, c.name), el('p', 'note gdisc', gearDisclosure(live)), grid);
    if (items.some(it => it.code)) wrap.append(el('p', 'note', 'Tap a code to copy it, then paste it in at checkout. One code per order. Stores can change or end a code at any time.'));
    wrap.append(
      el('p', 'note', 'Pictures are drawings, not photos of the exact product.'));
    page.append(wrap);
    after.after(page); after = page;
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
  const t = e.target.closest && e.target.closest('a.tile');
  if (!t || t.getAttribute('href')[0] !== '#') return;
  e.preventDefault();
  history.pushState({krFromHome: true}, '', t.getAttribute('href'));
  route();
});
window.addEventListener('popstate', route);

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
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible'){ renderExp(); scheduleExp(); } });
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
