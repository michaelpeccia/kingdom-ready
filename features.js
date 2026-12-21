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
   An item with nothing to link to stays hidden, and the whole section stays
   hidden until at least one item has a link. */
const SHOP = {
  amazonTag: 'kingdomready-20',
  items: [
    {name: 'NOAA Weather Radio (hand-crank or battery)', why: 'Alerts for tornado and flood warnings even when the power and cell towers are down.', amazon: 'NOAA weather radio hand crank', link: ''},
    {name: 'Gravity water filter', why: 'Clean drinking water for the whole family without power.', amazon: 'gravity water filter system', link: ''},
    {name: 'Personal water filter straw', why: 'For every go-bag.', amazon: 'personal water filter straw', link: ''},
    {name: 'Emergency food supply', why: 'Long shelf life meals for the 30 and 90-day lists.', amazon: 'emergency food supply bucket 25 year', link: ''},
    {name: 'BLUETTI Elite 30 V2 (small power station)', why: '288Wh, 600W output. For phones, lights, radios and small electronics. A good first step for a 30-day kit.', link: 'https://tidd.ly/4AF8e4N', webOnly: true},
    {name: 'BLUETTI Elite 100 V2 + 200W Solar (medium)', why: '1,024Wh, 1,800W output, with a 200W solar panel so it can recharge from the sun in a long outage. Check shipping dates before you order.', link: 'https://tidd.ly/4Ddpil4', webOnly: true},
    {name: 'BLUETTI Elite 200 V2 (large)', why: '2,080Wh, 2,600W output. For a refrigerator and other larger loads. Solar panels sold separately. Check shipping dates before you order.', link: 'https://tidd.ly/4li99nX', webOnly: true},
    {name: 'Solar generator (portable power station)', why: 'Runs lights, phones, a fan or a CPAP indoors with no fumes.', amazon: 'portable power station solar generator', link: ''},
    {name: 'Battery-backup carbon monoxide detector', why: 'One near every bedroom, especially if you run a generator or wood stove.', amazon: 'carbon monoxide detector battery', link: ''},
    {name: 'First aid kit with trauma supplies', why: 'Bleeding control, burns and everyday cuts.', amazon: 'first aid kit trauma', link: ''},
    {name: 'Headlamps', why: 'Hands-free light, one per person.', amazon: 'LED headlamp rechargeable', link: ''}
  ]
};

function renderGear(){
  const host = $('gearList'), sec = $('gear');
  if (!host || !sec) return;
  host.innerHTML = '';
  let shown = 0;
  SHOP.items.forEach(it => {
    let url = it.webOnly && native() ? '' : it.link;
    if (!url && SHOP.amazonTag && !native() && it.amazon)
      url = 'https://www.amazon.com/s?k=' + encodeURIComponent(it.amazon) + '&tag=' + encodeURIComponent(SHOP.amazonTag);
    if (!url) return;
    const a = el('a', 'card');
    a.href = url; a.target = '_blank'; a.rel = 'sponsored noopener';
    a.append(el('h3', null, it.name), el('p', null, it.why), el('span', 'go', it.link ? 'Check current price →' : 'See options →'));
    host.append(a); shown++;
  });
  sec.hidden = !shown;
  // Amazon requires this exact sentence wherever its links appear.
  const disc = $('gearDisclosure');
  if (disc && SHOP.amazonTag && !native())
    disc.textContent = 'As an Amazon Associate I earn from qualifying purchases. Kingdom Ready also earns a small commission from some other links here, at no extra cost to you. It helps keep the app free.';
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
  if (page && page.id === 'gear' && note){
    setTimeout(() => {
      const links = [...page.querySelectorAll('#gearList a')];
      const seen = links.some(x => x.offsetParent !== null && x.getBoundingClientRect().height > 0);
      const blocked = page.offsetParent === null || page.getBoundingClientRect().height === 0 || (links.length && !seen);
      note.hidden = !blocked;
    }, 400);
  }
  if (page){
    page.classList.add('active');
    const h = page.querySelector('h2');
    $('pageTitle').textContent = h ? h.textContent : '';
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
  if (!t) return;
  e.preventDefault();
  history.pushState({krFromHome: true}, '', t.getAttribute('href'));
  route();
});
window.addEventListener('popstate', route);

function start(){
  // Inside the app there's nothing to install and no app to wait for.
  if (native()){
    const g = $('get-app'); if (g) g.hidden = true;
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
