#!/usr/bin/env python3
"""Builds the search pages, printable PDFs, sitemap and offline list from index.html.

Run from the repo folder after changing a checklist or guide in index.html:
    python3 tools/build_pages.py
Needs: pip install playwright beautifulsoup4 pypdf   (and Google Chrome or Chromium)

Everything it writes is replaced each run, so edit the words here or in
index.html, never in the page folders themselves.
"""
import base64, datetime, html, json, re, sys
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://ready.kingdomlifeworks.com'
TODAY = datetime.date.today()
esc = html.escape
src = (ROOT / 'index.html').read_text(encoding='utf-8')
soup = BeautifulSoup(src, 'html.parser')

# ── words for lists that are not in the app ────────────────────────────
BOB = {
 'The bag': ['Sturdy backpack that fits you, with a hip belt', 'Rain cover or heavy trash bag liner', 'Tag with your name and an out-of-area phone number'],
 'Water': ['Water bottles, at least 2 liters per person', 'Portable water filter', 'Water treatment tablets (most filters do not remove viruses)', 'Metal cup or bottle you can boil water in'],
 'Food': ['3 days of food that needs no cooking: bars, nuts, jerky, peanut butter', 'Spoon and small can opener', 'Baby formula or special-diet food, if needed'],
 'Shelter and warmth': ['Tarp or compact tent', 'Sleeping bag or wool blanket', 'Emergency (Mylar) blankets', '50 feet of cord', 'Lighter, waterproof matches and dry tinder'],
 'Clothing': ['Rain jacket or poncho', 'Warm layer, hat and gloves', 'Change of clothes and 2 pairs of wool socks', 'Broken-in walking shoes or boots'],
 'Light and communication': ['Headlamp with spare batteries', 'Battery or hand-crank radio with NOAA alerts', 'Power bank and charging cable', 'Whistle and signal mirror', 'Written phone numbers'],
 'First aid and health': ['First aid kit', '7-day supply of prescription medicine', 'Tourniquet and pressure bandage, if you know how to use them', 'Spare glasses', 'Soap, toothbrush, toilet paper, feminine products', 'Sunscreen and insect repellent'],
 'Tools and papers': ['Multi-tool or knife', 'Duct tape and work gloves', 'Dust masks', 'Local paper map and compass', 'Copies of IDs and insurance in a waterproof bag', 'Cash in small bills', 'Spare house and car keys', 'Pocket Bible'],
}
CAR = {
 'Getting the car going': ['Jumper cables or a charged jump starter', 'Spare tire, jack and lug wrench (check the spare\u2019s air)', 'Tire gauge and sealant or small air pump', 'Tow strap', 'Basic tools, duct tape and work gloves', 'Owner\u2019s manual and roadside assistance number'],
 'Being seen': ['Reflective triangles or flares', 'Flashlight with spare batteries', 'Reflective vest', 'Whistle'],
 'Staying alive in the car': ['Drinking water (replace it often, and leave room for it to freeze)', 'Snacks that handle heat, like nuts or bars', 'Blanket or sleeping bag', 'First aid kit', 'Any medicine you can\u2019t miss, carried with you and not left in a hot car', 'Phone charger for the car and a power bank', 'Paper map', 'Cash in small bills', 'Toilet paper, wipes and trash bags'],
 'Winter additions': ['Ice scraper and snow brush', 'Small shovel', 'Sand or cat litter for traction', 'Hats, gloves, warm socks and boots', 'Keep the gas tank near full'],
 'With kids or pets': ['Diapers, wipes and formula', 'Small games or books', 'Leash, bowl and pet food'],
}

# ── pull content out of the app ────────────────────────────────────────
LINKS = {'#guides': '/survival-pdfs/', '#medical': '/medical-survival-guide/', '#water-safety': '/emergency-water-storage/',
         '#water': '/emergency-water-storage/', '#family': '/family-emergency-plan-template/', '#natural': '/natural-medicine-guide/', '#offgrid': '/off-grid-survival-guide/'}
def clean(node):
    n = BeautifulSoup(str(node), 'html.parser')
    for a in n.find_all('a', href=True):
        if a['href'].startswith('#'):
            a['href'] = '/medical-survival-guide/#g-firstaid' if 'First Aid' in a.get_text() else LINKS.get(a['href'], '/')
    return n
def guide(gid, heading=True, down=0):
    d = clean(soup.find('details', id=gid)).find('details')
    for x in d.find_all(class_='nobuild'): x.decompose()  # links that only belong in the app
    title = d.summary.get_text(' ', strip=True)
    ic = d.summary.find('svg'); d.summary.decompose()
    for h in d.find_all('h4'): h.name = 'h3'
    body = d.decode_contents()
    head = f'<h2>{esc(title)}</h2>' if heading else ''
    return f'<section class="g" id="{gid}">{head}{body}</section>'
def section_guides(sid):
    s = soup.find('section', id=sid)
    return [d['id'] for d in s.find_all('details', class_='guide')]
def section_top(sid):
    """Warnings, quote and key that sit above the first guide."""
    out = []
    for c in clean(soup.find('section', id=sid)).find(class_='wrap').find_all(recursive=False):
        if c.name == 'details': break
        if c.name in ('h2', 'p') and 'keyrow' not in c.get('class', []) or 'print-title' in c.get('class', []): continue
        if c.name == 'button': continue
        out.append(str(c))
    return ''.join(out)

def checks(groups, note=None):
    out = []
    for cat, items in groups.items():
        lis = ''
        for it in items:
            t, q, n90 = (it, '', False) if isinstance(it, str) else (it['t'], it.get('q', ''), it.get('n90', False))
            lis += f'<li><i class="bx"></i><span>{esc(t)}' + (' <em>90-day</em>' if n90 else '') + (f'<b>{esc(q)}</b>' if q else '') + '</span></li>'
        out.append(f'<div class="cg"><h3>{esc(cat)}</h3><ul class="ck">{lis}</ul></div>')
    return '<div class="cks">' + ''.join(out) + '</div>'
def table(head, rows):
    return '<div class="tbl"><table><thead><tr>' + ''.join(f'<th>{esc(h)}</th>' for h in head) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{esc(str(c))}</td>' for c in r) + '</tr>' for r in rows) + '</tbody></table></div>'
def qa(pairs):
    return '<section class="g"><h2>Common questions</h2>' + ''.join(f'<h3>{esc(q)}</h3><p>{a}</p>' for q, a in pairs) + '</section>'

def amounts(days):
    up = lambda x: -(-x // 1)
    rows = []
    for p in (1, 2, 4, 6):
        rows.append([p, f'{p*days:,} gal', f'{p*days*2000:,}', int(up(p*days/7*3)), int(up(days/7*2))])
    return table(['People', 'Water', 'Calories', 'TP rolls', 'Paper towels'], rows)
WATER_T = table(['People', '3 days', '2 weeks', '30 days', '90 days'], [[p] + [f'{p*d:,} gal' for d in (3, 14, 30, 90)] for p in (1, 2, 3, 4, 5, 6, 8)])
BLEACH_T = table(['Water', 'Clear water', 'Cloudy, colored or very cold'], [['1 quart', '2 drops', '4 drops'], ['1 gallon', '8 drops', '16 drops'], ['5 gallons', '40 drops (about 1/2 teaspoon)', '80 drops (about 1 teaspoon)']])
WSAFE = ''.join(str(x) for x in clean(soup.find('section', id='water-safety')).find(class_='wrap').find_all(recursive=False) if x.name == 'div').replace('<h3>', '<h3>')
WATER_BODY = f'<section class="g"><h2>How much water to store</h2><p>Plan on 1 gallon per person per day, for drinking and basic washing. Add about half a gallon a day for each pet, and store extra for hot weather, illness or pregnancy.</p>{WATER_T}</section><section class="g"><h2>How to make water safe to drink</h2><p>If you have no safe bottled water, boiling is the best way to kill germs.</p>{WSAFE}<h3>Bleach amounts</h3><p>Use plain, unscented bleach with 5% to 9% sodium hypochlorite. Stir, then wait at least 30 minutes before drinking.</p>{BLEACH_T}</section>'

S = {  # sources, by short name
 'ready': ('Ready.gov: Build a Kit', 'https://www.ready.gov/kit'), 'car': ('Ready.gov: Car Safety', 'https://www.ready.gov/car'), 'plan': ('Ready.gov: Make a Plan', 'https://www.ready.gov/plan'),
 'cdcw': ('CDC: Water Emergencies', 'https://www.cdc.gov/water-emergency/about/index.html'), 'epa': ('EPA: Emergency Disinfection of Drinking Water', 'https://www.epa.gov/ground-water-and-drinking-water/emergency-disinfection-drinking-water'),
 'food': ('FoodSafety.gov: Power Outages', 'https://www.foodsafety.gov/food-safety-charts/food-safety-during-power-outage'), 'pow': ('Ready.gov: Power Outages', 'https://www.ready.gov/power-outages'), 'co': ('CDC: Carbon Monoxide', 'https://www.cdc.gov/carbon-monoxide/about/index.html'),
 'nws': ('National Weather Service: Tornado Safety', 'https://www.weather.gov/safety/tornado'), 'cold': ('CDC: Winter Weather', 'https://www.cdc.gov/winter-weather/'), 'fl': ('Ready.gov: Floods', 'https://www.ready.gov/floods'), 'nwf': ('National Weather Service: Turn Around Don\u2019t Drown', 'https://www.weather.gov/safety/flood-turn-around-dont-drown'),
 'deva': ('National Park Service: Death Valley Safety', 'https://www.nps.gov/deva/planyourvisit/safety.htm'), 'moja': ('National Park Service: Mojave Safety', 'https://www.nps.gov/moja/planyourvisit/safety.htm'), 'tuma': ('National Park Service: Survive the Sun', 'https://www.nps.gov/tuma/planyourvisit/survive-the-sun.htm'), 'cdch': ('CDC: Heat Health', 'https://www.cdc.gov/heat-health/index.html'),
 'rad': ('Ready.gov: Radiation Emergencies', 'https://www.ready.gov/radiation'), 'cdcr': ('CDC: Get Inside', 'https://www.cdc.gov/radiation-emergencies/response/get-inside.html'), 'cdcc': ('CDC: Shelter in Place for a Chemical Emergency', 'https://www.cdc.gov/chemical-emergencies/response/shelter-in-place.html'), 'fsip': ('FEMA: Shelter-in-Place, Nuclear', 'https://www.fema.gov/sites/default/files/documents/fema_shelter-in-place_guidance-nuclear.pdf'),
 'pa3': ('Parcil Safety: P-A-3 cartridge', 'https://parcilsafety.com/products/pa3-filter-set'),
 'saw': ('Sawyer: filter care', 'https://sawyer.com/water-filtration/faqs'),
 'cpsc': ('CPSC: Portable Generator Safety', 'https://www.cpsc.gov/s3fs-public/5123_SafetyAlert_PortableGenerators_102021.pdf'),
 'rc': ('Red Cross first aid classes', 'https://www.redcross.org/take-a-class/first-aid'), 'stb': ('Stop the Bleed', 'https://www.stopthebleed.org/'), 'pc': ('Poison Control', 'https://www.poison.org/'),
}
OFFICIAL = [
 ('Family preparedness', [
  ('Are You Ready? In-Depth Guide to Citizen Preparedness', 'https://www.ready.gov/sites/default/files/2021-03/are-you-ready-guide.pdf', 'FEMA\u2019s big guide to every kind of disaster. PDF, 2020 edition.'),
  ('Department of Defense Emergency Preparedness Guide', 'https://www.militaryonesource.mil/products/department-of-defense-emergency-preparedness-guide-708/', 'A short 20-page guide written for military families, useful for any family.'),
  ('Family Emergency Communication Plan', 'https://www.ready.gov/sites/default/files/2021-02/family-emergency-communication-plan.pdf', 'FEMA\u2019s own version of a family plan. PDF.'),
  ('Ready.gov hazard sheets and publications', 'https://www.ready.gov/be-informed', 'One-page sheets by hazard, plus booklets FEMA will mail you free.'),
  ('National Risk Index', 'https://hazards.fema.gov/nri', 'See which natural disasters your county is most at risk for. FEMA has moved the map into its Resilience Analysis and Planning Tool.')]),
 ('Nuclear and radiation', [
  ('Planning Guidance for Response to a Nuclear Detonation', 'https://www.fema.gov/sites/default/files/documents/fema_nuc-detonation-planning-guide.pdf', 'FEMA, Third Edition, May 2022. Written for emergency planners, and very detailed. PDF.'),
  ('Nuclear Detonation Response: The First 72 Hours', 'https://remm.hhs.gov/fema_oet-72-hour-nuclear-detonation-response-guidance.pdf', 'FEMA\u2019s follow-up to the guide above, 2023. PDF.'),
  ('Communicating in the Immediate Aftermath', 'https://www.fema.gov/sites/default/files/documents/fema_oet_nuclear-detonation-preparedness-communicating-aftermath_052024.pdf', 'FEMA, 2024. Answers the public\u2019s questions about food, water, shelter and health after a detonation. PDF.'),
  ('Shelter-in-Place: Nuclear and Radiological', 'https://www.fema.gov/sites/default/files/documents/fema_shelter-in-place_guidance-nuclear.pdf', 'FEMA picture guide showing where to shelter in each kind of building. PDF.'),
  ('Nuclear War Survival Skills', 'https://apps.dtic.mil/sti/pdfs/ADA328301.pdf', 'The classic Oak Ridge National Laboratory book, 1979. Strong on shelters. Follow the newer FEMA guides where they differ. PDF.')]),
 ('First aid and survival', [
  ('Army Casualty Response, Tactical Combat Casualty Care, and First Aid', 'https://www.army.mil/article/291504/medcoe_publishes_atp_4_02_11_casualty_response_tactical_combat_casualty_care_and_first_aid', 'ATP 4-02.11, March 2026. The Army\u2019s newest first aid manual, replacing the older ones. The download link is in the article.'),
  ('Army Survival Manual', 'https://irp.fas.org/doddir/army/atp3-50-21.pdf', 'ATP 3-50.21, 2018. Shelter, water, fire, food and navigation. PDF.'),
  ('Where There Is No Doctor', 'https://hesperian.org/', 'The village health care handbook, free to read from Hesperian Health Guides.'),
  ('USDA Complete Guide to Home Canning', 'https://nchfp.uga.edu/publications/usda-publications', 'The tested, safe canning manual, from the National Center for Home Food Preservation.')]),
]

def sec(i, h, b): return f'<section class="g" id="{i}"><h2>{h}</h2>{b}</section>'
def ul(*x): return '<ul>' + ''.join(f'<li>{i}</li>' for i in x) + '</ul>'
MYBAG = {
 'The bag': ['Tactical backpack (mine is from Tacticon Armament)', 'Built-in water bladder with a drinking tube'],
 'Water': ['Large metal water bottle', 'Sawyer water filter kit with carry bags'],
 'Food, about 3 days': ['Dried beef', 'Canned tuna and fish fillets', 'Nuts and trail mix', 'Protein bars and fruit bars', 'Can opener', 'Coffee packets', 'MRE food warmers', 'Sterno canned heat'],
 'Clothing': ['3 pairs of underwear', '3 pairs of socks', '2 pairs of pants', '1 pair of shorts', 'Foldable rain jacket', '2 ponchos', 'Beanie and baseball cap', '2 bandanas', 'Hand warmers'],
 'Shelter': ['Tarp, 8 by 10 feet', '2 bundles of paracord, about 50 feet each', 'Reflective emergency sleeping bag', 'Mylar rescue blanket'],
 'Fire': ['2 flint strikers', 'Waterproof matches', 'Bic lighter', 'Butane torch', 'Dryer lint', 'Cotton balls coated in petroleum jelly'],
 'Tools': ['Glock field knife', 'Survival knife', 'Folding buck-style knife', 'Knife sharpener', 'Folding shovel', 'Rechargeable flashlight, aluminum body', 'Headlamp', 'Power bank with solar panel, hand crank, two lights and built-in cables'],
 'Finding my way and being found': ['Road atlas, kept in the trunk', 'Map compass with a magnifier and ruler', 'Emergency mirror', 'Whistle', 'Handheld Baofeng ham radio'],
 'Air': ['Full-face mask from Parcil Safety, with P-A-3 filters (organic vapor and dust)'],
 'Medical pack, on the back of my driver\u2019s seat': ['Tourniquet, from Refuge Medical', 'Nitrile gloves, in a zip bag', 'Wound packing kit', 'Large emergency bandage', 'Trauma shears, for cutting clothing away from a wound', '3 rolls of gauze in different sizes', 'Square gauze and compress pads', 'Medical tape', 'ACE bandage', 'Curad bleeding control spray', 'Band-Aids in different sizes', 'Liquid bandage', 'Decolorized iodine', 'Alcohol', 'Antibiotic cream', 'Ibuprofen and Tylenol', 'Athlete\u2019s foot cream', 'Small suture kit', 'Pocket first aid handbook'],
 'Staying clean': ['Antibacterial wipes and moist towelettes', 'Bar of soap', 'Deodorant', 'Body powder', 'Toilet paper', 'Gallon and quart zip bags', 'Earplugs'],
 'For the spirit': ['Bible', 'Shofar'],
}
# My next store trip. When something is in the bag, move it up into MYBAG.
# (what it is, Amazon search words or '')
BAG_NEXT = [('Hemostatic (clotting) gauze', 'QuikClot hemostatic gauze'), ('Chest seals, twin pack', 'chest seal twin pack'), ('Single-wall metal cup, for boiling water', 'single wall stainless steel camping cup'), ('Fresh trail mix, because mine was out of date', 'trail mix individual packs'), ('Cash in small bills', ''), ('Copies of IDs in a waterproof bag', '')]
# Links to things like what is in the bag: (name, Amazon search words)
BAG_SHOP = [('Tactical backpack', 'tactical backpack MOLLE 3 day'), ('Sawyer Squeeze water filter', 'Sawyer Squeeze water filter system'), ('2-liter water bladder', 'hydration bladder 2 liter'), ('Emergency pressure bandage', 'Israeli emergency pressure bandage'), ('Trauma shears', 'trauma shears'), ('Mylar rescue blankets', 'mylar emergency blankets'), ('Tarp and paracord', 'survival tarp and paracord'), ('Waterproof matches and fire starter', 'waterproof matches ferro rod fire starter'), ('Folding shovel', 'folding survival shovel'), ('Multi-tool', 'multi-tool pliers'), ('Map compass', 'baseplate map compass'), ('Rechargeable flashlight', 'tactical flashlight rechargeable'), ('Headlamp', 'LED headlamp'), ('Power bank with solar and hand crank', 'solar hand crank power bank built-in cables'), ('Nitrile gloves', 'nitrile gloves'), ('Baofeng UV-5R radio', 'Baofeng UV-5R radio'), ('Vacuum sealer bags for clothes', 'vacuum sealer bags')]
# Photos of the real bag, in img/gobag/ (location data removed)
BAG_PICS = [('gear', 1500, 1125, 'Water, shelter, fire, tools, a Bible and a shofar.', 'Survival gear laid out: water bladder, tarp, water filter, knives, compass, folding shovel, Bible and shofar'),
 ('bag', 882, 1000, 'Packed and ready. The water bottle, field knife and a paracord bracelet ride outside.', 'Black tactical backpack with a water bottle and field knife attached'),
 ('firstaid', 1000, 689, 'The medical pack, emptied out.', 'First aid pouch with gauze, tourniquet, pressure bandage, tape and handbook'),
 ('clothes', 1000, 750, 'Clothes, vacuum sealed to stay dry.', 'Vacuum-sealed clothes, jacket, cap, beanie, bandanas and rain poncho'),
 ('food', 471, 1000, 'Some of the food.', 'Tuna pouches, canned chicken and dried beef'),
 ('radio', 954, 1000, 'The Baofeng radio with a longer antenna and earpiece.', 'Handheld radio with a long antenna, earpiece and manual, next to a water bottle'),
 ('respirator', 1000, 750, 'The full-face mask and filters.', 'Full-face respirator with head straps and two filters'),
 ('lights', 1000, 973, 'Power bank, headlamp and gloves.', 'Solar power bank, headlamp and a zip bag of black disposable gloves'),
 ('powerback', 984, 1000, 'The back has a wireless charger and built-in cables.', 'Back of the power bank with a wireless charging pad and four built-in cables'),
 ('crank', 1000, 900, 'The front has a solar panel, and the crank folds out of the end.', 'Power bank with a solar panel and an orange hand crank folded out')]
def bag_pics():
    return sec('b-pics', 'See it laid out', '<div class="bagpics">' + ''.join(f'<figure class="p-{n}"><img src="/img/gobag/{n}.webp" width="{w}" height="{h}" alt="{esc(alt)}" loading="lazy"><figcaption>{esc(c)}</figcaption></figure>' for n, w, h, c, alt in BAG_PICS) + '</div>')
def bag_next(web):
    li = lambda t, q: f'<li data-amz="{esc(q)}">{esc(t)}</li>' if web and q else f'<li>{esc(t)}</li>'
    return sec('b-next', 'What I\u2019m adding on my next store trip', '<p>No bag is ever finished. Going back through mine turned up these gaps.</p><ul' + (' class="shop"' if web else '') + '>' + ''.join(li(t, q) for t, q in BAG_NEXT) + '</ul>')
def bag_shop():
    # Amazon links are added by this script, and only on the website. Amazon does not allow them inside the Android app.
    return '<section class="g" id="b-shop" hidden><h2>Find gear like mine</h2><p class="sm">As an Amazon Associate I earn from qualifying purchases. This is at no extra cost to you. The Amazon links on this page open searches for similar items, not always the exact one I carry.</p><ul class="shop">' + ''.join(f'<li data-amz="{esc(q)}">{esc(t)}</li>' for t, q in BAG_SHOP) + '</ul></section>' + '''<script>addEventListener("DOMContentLoaded",()=>{if(!(window.Capacitor&&Capacitor.isNativePlatform&&Capacitor.isNativePlatform())){document.getElementById("b-shop").hidden=false;document.querySelectorAll("li[data-amz]").forEach(l=>{const a=document.createElement("a");a.href="https://www.amazon.com/s?k="+encodeURIComponent(l.dataset.amz)+"&tag=kingdomready-20";a.target="_blank";a.rel="sponsored noopener";a.setAttribute("aria-label",l.textContent+" on Amazon");a.textContent="Amazon \u2192";l.append(a)})}})</script>'''
MYBAG_BODY = '<section class="g"><h2>What\u2019s in my bag</h2><p>I pulled it out of the trunk and went through it pocket by pocket. This is what I carry.</p>' + checks(MYBAG) + '</section>'
def bag_clip():
    # Web page only: a video can't go in the PDF.
    return sec('b-noaa', 'Hear mine pick up the weather', '<p>This is one of my Baofeng UV-5R radios with the long antenna, tuned to 162.550 MHz. It is playing the National Weather Service forecast for the Tulsa area. There are seven weather channels, so find the one for your county at <a href="https://www.weather.gov/nwr/">weather.gov/nwr</a> and save it in your radio before you need it.</p><div class="bagpics genpics"><figure class="p-tall"><video controls playsinline preload="none" poster="/img/gobag/noaa-poster.webp" width="540" height="960" src="/img/gobag/noaa.mp4" aria-label="Baofeng radio playing the National Weather Service forecast"></video><figcaption>6 seconds, with sound. Needs a connection to play.</figcaption></figure></div>')
def bag_notes():
    return ''.join([
 sec('b-rule', 'The rule I was taught', '<p>Three days of dry clothing, water and food, a way to filter water, shelter, a compass, and two maps: a topographical map and a street map. Everything else in the bag is there to back that up. Mark your maps with home, work and two ways to walk between them.</p>'),
 sec('b-dry', 'Vacuum seal your clothes', '<p>My clothes are packed in vacuum bags, with the underwear and socks sealed one pair at a time. They stay dry if the bag gets soaked, they take up less room, and I can open one pair without exposing the rest. Zip bags with the air pressed out are the cheap way to do it.</p>'),
 sec('b-seat', 'Keep the medical pack out of the trunk', '<p>My bag rides in the trunk, but my medical pack is strapped to the back of the driver\u2019s seat. After a wreck the trunk may be crushed or jammed, and with bad bleeding you don\u2019t have time to dig. Strap it down so it can\u2019t fly around, and make sure your family knows where it is.</p>'),
 sec('b-up', 'What I\u2019d add to the medical pack', '<p>My pack covers the basics, and chest seals and clotting gauze are going in next. If you\u2019re building one from scratch, these are worth having too:</p>' + ul('A second tourniquet', 'A SAM splint and triangular bandages', 'A CPR face shield', 'Chewable aspirin and an antihistamine', 'Electrolyte packets', 'Saline or a syringe for rinsing wounds', 'Tweezers and a permanent marker') + '<p>The full list is on the <a href="/first-aid-kit-checklist/">first aid kit checklist</a>.</p>'),
 sec('b-tq', 'The most important thing: a tourniquet', '<p>A person can bleed to death in minutes, long before an ambulance finds a back road, so this is the item I won\u2019t drive without. Mine came from <a href="https://refugemedical.com/">Refuge Medical</a>, here in Oklahoma.</p>' + ul('Look for a genuine CAT (Combat Application Tourniquet) or SOF-T from a seller you trust. Counterfeits have snapped in use.', 'Keep it dry and out of the sun, somewhere you can reach with your seat belt still on. Buckle up and try it.', 'It goes on an arm or leg, 2 to 3 inches above the wound and never on a joint. Write down the time, and don\u2019t take it off.', 'Practice before you need it. A free <a href="https://www.stopthebleed.org/">Stop the Bleed</a> class covers tourniquets and wound packing. The steps are in <a href="/medical-survival-guide/#m-bleed">severe bleeding</a>.')),
 sec('b-water', 'Two ways to make water safe', ul('<b>Boil it.</b> A single-wall metal bottle can go right on a fire with the cap off. Never heat a sealed bottle, or an insulated one.', '<b>Filter it.</b> Once a Sawyer filter has been used, don\u2019t let it freeze. The company says to replace one that may have frozen, because you can\u2019t see the damage. Bring it inside in winter.', 'Keep drinking water in the vehicle too. Dried beef and canned fish are salty and will make you thirsty.', 'More on this in the <a href="/emergency-water-storage/">water guide</a>.')),
 sec('b-tent', 'How to make an A-shaped tent from a tarp and rope', '<ol><li>Pick level ground away from dead limbs, dry creek beds and low spots.</li><li>Tie the rope tight between two trees, about waist high. Lower holds heat better.</li><li>Drape the tarp over the rope so both sides hang evenly, like the letter A.</li><li>Pull the corners out and stake them down. Rocks or logs work if you have no stakes.</li><li>Point the open ends away from the wind.</li><li>Pile leaves, pine boughs or your floor mats inside. Cold ground steals heat fast.</li></ol><p>No trees? Tie one end to the vehicle. Never burn anything inside the tent, and that includes canned heat.</p>'),
 sec('b-fire', 'Fire starters that cost almost nothing', ul('<b>Cotton balls and petroleum jelly.</b> Work the jelly into a cotton ball and store them in a small tin or bag. Pull one apart to fluff it before you light it.', '<b>Dryer lint.</b> Use lint from cotton loads. Lint from synthetic fabric melts more than it burns. Keep it dry.', '<b>A striker still works wet,</b> and it never runs out of fuel. Practice at home, because it takes a little skill.') + '<p class="care"><b>Watch the heat in a parked car.</b> BIC says never to expose its lighters to heat above 122\u00b0F. Take the lighter, butane torch and anything with a battery inside in the hot months, and leave the strikers in the bag.</p>'),
 sec('b-heat', 'Hot food without a stove', '<p>MREs are worth having if you can find them, often at a military surplus store. Their food warmers work with a little water. They give off hydrogen gas, so use them in open air, away from any flame. Use canned heat outside as well.</p>'),
 sec('b-radio', 'A note on the radio', '<p>You need an amateur license to transmit on a ham radio like the Baofeng. Listening doesn\u2019t take one, and most of these radios pick up NOAA weather. Get licensed and practice, so you know who you can reach before you need them.</p>'),
 sec('b-power', 'The power bank: solar and crank are backups', '<p>Mine charges from the wall, a small solar panel or a hand crank. The last two are for when nothing else works. Going by the numbers on its label:</p>' + ul('<b>Solar:</b> about 1 watt in strong sun. Filling it that way would take around 150 hours of good sun.', '<b>Hand crank:</b> about 2 watts at two turns a second. That can wake up a dead phone for a short call or a text.', '<b>So charge it at home,</b> and top it off every few months.', '<b>Don\u2019t leave it in a hot car.</b> Bring it inside in the hot months.')),
 sec('b-mask', 'The mask, and what it won\u2019t do', '<p>Mine is a full-face mask from Parcil Safety with P-A-3 filters. The label says A1, which means organic vapors like paint and solvent fumes. With its P2 dust insert in place, it also filters dust and smoke particles.</p>' + ul('<b>It is not rated for</b> chlorine, ammonia, acid gases or carbon monoxide. Those need other cartridges, and no filter like this stops carbon monoxide.', '<b>Never wear a filter mask into a fire or a sealed space.</b> It cleans the air. It doesn\u2019t supply any.', '<b>Mind the heat.</b> The maker says to store these filters between 14 and 104\u00b0F. A parked car gets hotter than that in summer, and then the printed expiration date may not hold. Keep the filters inside in hot months.', '<b>Keep filters sealed</b> until you need them, and write down the expiration date.', '<b>Test the fit now.</b> Cover the filters, breathe in gently, and the mask should pull against your face. A beard breaks the seal.') + '<p>More in the <a href="/nuclear-fallout-guide/#r-mask">fallout guide</a>.</p>'),
 sec('b-med', 'Using the medical supplies', ul('<b>Splints:</b> I was taught to make these from what\u2019s on hand. Splint the limb the way you found it, with padding, long enough to reach the joints above and below. Tie it snug, not tight, and check the fingers or toes every 15 minutes. See <a href="/medical-survival-guide/#m-fracture">broken bones and sprains</a>.', '<b>Alcohol and iodine</b> are for your hands, your tools and the skin around a wound. Rinse the inside of a wound with plenty of clean water.', '<b>Bleeding control spray</b> is for smaller cuts. Bad bleeding needs hard pressure, packing or a tourniquet.', '<b>Sutures</b> are only for people trained to use them. Closing a dirty wound traps the germs inside. Most people should pack closure strips instead.')),
 sec('b-care', 'Taking care of a bag that lives in a car', ul('Empty it out every spring and fall. Swap the clothes for the season, check dates and recharge the flashlight and radio.', 'Heat ruins medicine and shortens the life of food and water, so rotate them often. In winter, leave room in water bottles for freezing.', 'Add what your family needs: prescriptions, glasses, baby supplies, a warm jacket.', 'Weigh it, then walk a mile with it. If it\u2019s too heavy, leave the extras in the trunk.')),
 ])

# Michael's own generator, on the power outage page. Photos in img/power/ (location data removed)
GEN_PICS = [('generator', 'My old Champion, hooked up to a propane cylinder.', 'Yellow Champion portable generator with new solid wheels, connected by a red hose to a white propane cylinder'),
 ('generator-propane', 'The propane side: the regulator that came with the conversion kit.', 'Round silver propane regulator mounted beside the generator engine, with a red gas hose')]
def my_generator():
    return sec('p-mine', 'My generator runs on gas or propane', '<p>This is an old 3,000-watt Champion gas generator that was given to me. I fixed it up and put a propane conversion kit on it, so now it runs on either fuel. The old wheels had rotted, so it has new solid ones that can\u2019t go flat. It still needs some cleanup, but it runs my heaters well.</p><div class="bagpics genpics">' + ''.join(f'<figure><img src="/img/power/{n}.webp" width="1200" height="900" alt="{esc(alt)}" loading="lazy"><figcaption>{esc(c)}</figcaption></figure>' for n, c, alt in GEN_PICS) + '</div><h3>Why propane is worth having</h3>' + ul('<b>It stores for years.</b> Propane doesn\u2019t go stale, so you can keep more of it on hand for a lot longer. Gasoline goes bad in months, and old gas gums up a carburetor.', '<b>It burns cleaner.</b> That means less carbon buildup in the engine and on the spark plug. It still makes deadly carbon monoxide.', '<b>It starts way easier after sitting.</b> There is no old gas in the carburetor to fight with.', '<b>Mine runs quieter on it</b> than it does on gas.', 'If the gas stations are out or have no power, you still have a second fuel to run on.', 'The trade-off is a little less power on propane than on gas.') + '<p class="care"><b>Give it room.</b> When it\u2019s running, a generator belongs outside and at least 20 feet from the house, farther than mine is sitting in this picture, with the exhaust pointed away from doors and windows. Store propane cylinders upright and outdoors, never in the house or garage. Use a kit made for your engine, and check every propane connection for leaks with soapy water before you start it.</p>')

# Michael's solar generators, on the power outage page. The numbers come from the labels on the units.
SOLAR_PICS = [('both', 1200, 603, 'My EcoFlow River and my Jackery Explorer 880, with their folding panels.', 'EcoFlow and Jackery portable power stations on a garage floor in front of two folding solar panels'),
 ('ecoflow', 1200, 900, 'The EcoFlow River. This is the small one.', 'EcoFlow River power station with its screen lit, in front of a three-section folding solar panel'),
 ('jackery', 1200, 900, 'The Jackery Explorer 880, charged to 100%.', 'Jackery Explorer 880 power station showing 100 percent, in front of a three-section folding solar panel')]
def my_solar():
    return sec('p-solar', 'My solar generators', '<p>A solar generator is a big battery with outlets on it. It makes no fumes and hardly any noise, so unlike the Champion it can run inside the house. I have two, and folding panels to recharge them when the power is out.</p><div class="bagpics genpics">' + ''.join(f'<figure class="p-{n}"><img src="/img/power/solar-{n}.webp" width="{w}" height="{h}" alt="{esc(alt)}" loading="lazy"><figcaption>{esc(c)}</figcaption></figure>' for n, w, h, c, alt in SOLAR_PICS) + '</div><h3>What the labels say</h3>' + table(['', 'EcoFlow River', 'Jackery 880'], [['Battery', '288 Wh', '880 Wh'], ['Steady output', '600 W', '1,000 W'], ['Short surge', '1,200 W', '2,000 W'], ['Wall outlets', '3', '3'], ['Charge it at', '32 to 113\u00b0F', '32 to 104\u00b0F']]) + '<h3>What that means in an outage</h3>' + ul('<b>Phones and lights:</b> roughly 15 phone charges from the River and 45 or more from the Jackery.', '<b>A refrigerator:</b> figure about 4 hours on the River and 12 on the Jackery, if yours averages 60 watts and its startup surge is within the limit. Try it before you need it.', '<b>Space heaters:</b> no. Most pull 1,500 watts, more than either one can put out. That is a job for the gas or propane generator, outside.') + '<p class="care"><b>Match the panel to the battery.</b> The River takes 10 to 25 volts from solar and the Jackery takes 12 to 30. Check the open-circuit voltage (Voc) on the back of a panel before you plug it in, because too much can ruin the unit. Keep both of them dry, and top them off every few months so they are ready.</p>')

# Michael's backup heat, on the power outage page. Heater rules come from the Mr. Heater manual and spec sheet.
def my_heat():
    return sec('p-heat', 'How we stay warm without power', '<p>We have a wood-burning fireplace, and that is our heat when the power goes out. If things get really bad, I also have a Mr. Heater Portable Buddy propane heater. It runs on the small green 1-pound bottles, and I have a hose that connects it to a big tank like the one I use on the generator.</p><div class="bagpics genpics"><figure class="p-both"><img src="/img/power/fireplace.webp" width="1200" height="740" alt="Wood fire burning in a black fireplace behind closed mesh screen doors" loading="lazy"><figcaption>Our fireplace with a fire going and the screen closed.</figcaption></figure><figure class="p-tall"><img src="/img/power/heater.webp" width="927" height="1100" alt="Red and black Mr. Heater Portable Buddy propane heater with a 1-pound propane bottle and a black hose for a larger tank" loading="lazy"><figcaption>The Portable Buddy, a 1-pound bottle, and the hose for the big tank.</figcaption></figure></div><h3>How long the propane lasts</h3>' + ul('<b>1-pound bottle:</b> about 3 to 6 hours.', '<b>20-pound tank:</b> about 48 to 110 hours, depending on high or low.', 'Those are the maker\u2019s numbers. It heats around 200 square feet, so pick one room and bring everybody into it.') + '<p class="see"><b>Use the heater safely, or don\u2019t use it.</b> It burns up oxygen and can make carbon monoxide.</p>' + ul('<b>The big tank stays outside.</b> Never bring a 20-pound tank indoors. Run the hose in to the heater.', '<b>Give it fresh air.</b> The maker calls for a 9-square-inch opening (3 by 3 inches) up high and another one down low.', '<b>Never run it while you sleep,</b> and never leave it by itself.', '<b>Keep a working battery carbon monoxide alarm in the room.</b> The heater has a low-oxygen shutoff, but don\u2019t bet your family on it.', '<b>Don\u2019t run it in the same space as a burning fireplace</b> or anything else that burns fuel.', 'Keep it level and at least 3 feet from bedding, curtains and furniture. Check the hose connections with soapy water, outdoors, before you light it.', 'Use a hose made for this heater. Some need a fuel filter so oil from the hose doesn\u2019t clog it.', 'Only a heater rated for indoor use belongs inside. Some places, including Massachusetts and Canada, don\u2019t allow this kind indoors at all.') + '<h3>If you heat with a fireplace</h3>' + ul('Have the chimney inspected and cleaned every year.', 'Burn only dry, seasoned wood. Wet wood builds up creosote, and that is what starts chimney fires.', 'Use a screen, and keep anything that can burn 3 feet back.', 'Put the fire out before you go to bed or leave the house.', 'Put cooled ashes in a metal can with a lid, outside, at least 10 feet from the house.'))

DESERT_KIT = {
 'Water first': ['At least 1 gallon per person per day, 2 if you\u2019ll be hiking', 'A 5-gallon container of backup water in the vehicle', 'Electrolyte packets and salty snacks'],
 'Shade and clothing': ['Tarp or reflective sunshade, with cord', 'Wide-brimmed hat and sunglasses', 'Loose, light-colored long sleeves and pants', 'Sturdy shoes', 'Sunscreen', 'Warm layer and blanket for the night'],
 'Getting found': ['Satellite messenger or locator beacon', 'Signal mirror and whistle', 'Flashlight with spare batteries', 'Reflective triangles or flares', 'Charged phone and power bank'],
 'The vehicle': ['Full tank of gas', 'Good spare tire, jack and lug wrench', 'Jumper cables or jump starter', 'Shovel and traction boards or floor mats', 'Extra water for the radiator', 'Paper map'],
 'Health': ['First aid kit with tweezers', 'Prescription medicine, kept cool', 'Food that won\u2019t melt'],
}
DESERT = '<div class="warn"><strong>Call or text 911 as soon as you know you\u2019re in trouble.</strong> Don\u2019t wait until the water is gone. Many desert areas have no cell service, so bring a satellite messenger.</div>' + ''.join([
 sec('d-core', 'The two things I was taught first', '<p>I learned these as a kid in Nevada, in the U.S. Naval Sea Cadet Corps and in local survival training for youth. If you forget the rest of this page, remember these.</p><ol><li><b>When you\u2019re lost, stay put.</b> Searchers start where you were last known to be. Every mile you wander makes their search bigger and uses up your water. Find shade, make yourself easy to see, and signal in threes: three whistle blasts, three flashes, three fires.</li><li><b>Shelter, water, food. In that order.</b> In the desert, shelter means shade, and the heat can kill you in hours. Water comes next, because you have days at most. Food comes last, because most healthy adults can go weeks without it.</li></ol><p>The one time to move is when staying is the danger, like a wash that could flood.</p>'),
 sec('d-stuck', 'If your car breaks down', ul('<b>Stay with the vehicle.</b> It gives you shelter, and it\u2019s much easier to find than a person on foot. Walking out in the heat is how people die.', 'Raise the hood, set out triangles or flares, and lay something bright on the roof.', 'Hang a tarp or blanket off the side for shade. A closed car gets hotter than the air outside, so don\u2019t sit in it with the windows up.', 'Sit on a seat cushion or mat instead of the bare ground, which can be far hotter than the air.', 'At night, use flashlights or headlights in short bursts when you see a car or aircraft.')),
 sec('d-water', 'Water: ration sweat, not water', '<p>Drink when you\u2019re thirsty. Saving water in your bottle while your body runs dry doesn\u2019t help you. What you can save is sweat.</p>' + ul('Rest in the shade through the heat of the day. Do any work in the early morning or after dark.', 'Keep your clothes on. Loose, light-colored long sleeves slow the loss of water and stop sunburn.', 'If you have little or no water, don\u2019t eat. Digestion uses water.', 'Skip alcohol.', 'If you\u2019ve been drinking a lot of water for hours, eat something salty or use electrolytes. Too much plain water can also make you sick.') + '<h3>Finding water</h3>' + ul('Look for a line of green trees or brush, damp sand at the outside bend of a dry wash, and rock pools in shaded canyons.', 'Dig only if the sand is already damp, and only when it\u2019s cool.', 'Springs on a map may be dry or contaminated. <a href="/emergency-water-storage/">Treat any water you find</a> if you can.') + '<h3>Two myths to skip</h3>' + ul('<b>Drinking from a cactus.</b> The juice of most kinds can make you vomit or give you diarrhea, and you lose more water than you gained.', '<b>Digging a solar still.</b> You can sweat out more digging the hole than it gives back.')),
 sec('d-heat', 'Heat exhaustion and heat stroke', '<h3>Heat exhaustion</h3><p>Heavy sweating, cool clammy skin, weakness, cramps, headache, nausea. Stop, get into shade, loosen clothes, wet the skin, fan and sip water. Get help if it lasts over an hour or they vomit.</p><p class="see"><b>Heat stroke is an emergency:</b> confusion, slurred speech, passing out, or a temperature of 103\u00b0F or more. Call 911. Cool them right away with whatever water you have: soak the skin and clothes, and fan hard. Give nothing to drink if they\u2019re confused or sleepy.</p><p>See the steps with pictures in the <a href="/medical-survival-guide/#m-heat">medical survival guide</a>.</p>'),
 sec('d-flood', 'Flash floods', ul('Rain miles away can send a wall of water down a dry wash under a clear sky.', 'Never camp or park in a wash. Stay out of canyons when rain is possible.', 'If water is coming, climb to higher ground right away and leave your gear.', 'Never drive through moving water. See <a href="/flood-safety-checklist/">flood safety</a>.')),
 sec('d-night', 'Cold nights', '<p>Desert ground gives up its heat fast after sunset, and some deserts drop below freezing in the cool months. Pack a warm layer and a blanket even in a warm forecast.</p>'),
 sec('d-animals', 'Snakes, scorpions and old mines', ul('Look before you put your hands or feet anywhere: under rocks, in brush, on ledges.', 'Shake out shoes, bedding and clothes before you use them. Use a flashlight at night.', 'Give a rattlesnake plenty of room and walk away. For a bite, call 911. Don\u2019t cut it, suck it, ice it or put on a tourniquet. See <a href="/medical-survival-guide/#m-bites">snakebite, ticks and stings</a>.', 'Stay out of mine tunnels and shafts. They can hold bad air and hidden drops.')),
 sec('d-before', 'Before you go', ul('Tell someone your route and when you\u2019ll be back, and what to do if you\u2019re not.', 'Stay on paved roads in summer. GPS sometimes sends people down roads that aren\u2019t safe, so carry a paper map.', 'Drink water before you start, and turn around when half of it is gone.')),
])
NUKE = '<div class="warn"><strong>Get inside. Stay inside. Stay tuned.</strong> If you remember nothing else, remember that. Fallout is most dangerous in the first hours, and it loses strength fast.</div>' + ''.join([
 sec('r-10', 'The first 10 minutes', ul('<b>If you\u2019re warned or see a flash,</b> don\u2019t look at it. Drop, get behind something solid and cover your head until the blast wave passes.', '<b>Then get indoors.</b> You usually have 10 minutes or more before fallout starts to land. Use it to reach the best building close by.', '<b>Best:</b> a basement, or the middle of a large brick or concrete building. A house is much better than being outside. A car or mobile home gives very little protection, so go to a sturdier building if one is minutes away.', '<b>Stay away from</b> outside walls, windows and the roof, because that\u2019s where fallout settles.')),
 sec('r-24', 'The first 24 hours', ul('Stay inside at least 24 hours unless officials say otherwise, or the building is on fire or unsafe.', 'Close windows, doors and the fireplace damper. Turn off fans, air conditioning and forced-air heat that pull in outside air.', 'Don\u2019t go out to get family. Children at school are safer staying in that building than riding through fallout.', 'Listen on a battery or hand-crank radio. Phones and internet may be down.')),
 sec('r-clean', 'If you were outside after fallout started', '<ol><li>Take off your outer layer of clothing before you come in, if you can. That can remove up to 90% of the radioactive dust.</li><li>Seal the clothes in a bag and put it far from people and pets.</li><li>Shower with soap and water, gently. Wash your hair with shampoo and skip conditioner, which holds the dust. No shower? Wipe skin with a clean wet cloth.</li><li>Blow your nose and wipe your eyelids, lashes and ears.</li><li>Put on clean clothes. Brush off and wash pets too.</li></ol>'),
 sec('r-food', 'Food, water and pills', ul('Food and drinks that were sealed or indoors are safe. Wipe off cans and packages before you open them.', 'Bottled water is safe. Boiling does not remove radiation.', 'Potassium iodide (KI) protects only the thyroid, and only from one kind of radiation. Take it only when health officials or a doctor tell you to.')),
 sec('r-plastic', 'What plastic sheeting and duct tape are for', '<p>I keep rolls of both at home, and they\u2019re worth having. It helps to know what they can do.</p>' + ul('<b>Fallout:</b> plastic can help keep dust out, but it does not stop radiation. Thick walls, dirt and distance do. Get to the basement or the middle of the building first. Don\u2019t stand at a window taping it while fallout is coming down.', '<b>Chemical release:</b> this is what plastic is best at. Pick an inside room with few windows, as high in the building as you can, because many chemicals sink. Cover windows and vents, and tape around the door.', '<b>Cut and label the pieces ahead of time,</b> with plastic 2 to 4 mils thick or more.', '<b>Never stay sealed up for long.</b> A sealed room runs out of good air. Follow officials, and open it up as soon as they say it\u2019s clear. Never burn anything in a sealed room.') + '<p class="care"><b>Basement or upstairs?</b> Fallout: go low or to the middle. Chemicals: go high. Your radio or phone alert will say which one it is.</p>'),
 sec('r-mask', 'A note on masks', ul('A good filter mask helps keep fallout dust out of your lungs. It doesn\u2019t block radiation, so shelter still comes first.', 'For chemicals, the cartridge has to match the hazard. Check the label and the expiration date, and keep it sealed until you need it.', 'A filter mask does not supply oxygen. Never use one to enter smoke or a sealed space.', 'Try it on now. It has to seal against your skin, and a beard breaks the seal.')),
])
NUKE_KIT = {
 'Shelter for at least 3 days': ['Water, 1 gallon per person per day', 'Food that needs no cooking', 'Battery or hand-crank radio', 'Flashlight and batteries', 'Medicine and first aid kit', 'Bucket, bags and toilet paper', 'Pet food and supplies'],
 'Staying clean and sealed': ['Plastic sheeting, cut and labeled', 'Duct tape and scissors', 'Soap, shampoo and wet wipes', 'Heavy trash bags for clothing', 'Change of clothes for everyone', 'Dust masks, N95 or better'],
}
NUKE_LIST = '<section class="g"><h2>Shelter supplies</h2>' + checks(NUKE_KIT) + '</section>'
DESERT_LIST = '<section class="g"><h2>Desert travel checklist</h2>' + checks(DESERT_KIT) + '</section>'

# ── the family plan as a write-on form ─────────────────────────────────
def fam_form():
    m = re.search(r'const FAM = (\[.*?\n\]);', (ROOT / 'features.js').read_text(encoding='utf-8'), re.S)
    return m.group(1)

# Power outage page: supply list, first steps and food chart. Food times are from FoodSafety.gov.
OUTAGE = {
 'Light': ['Flashlight for each person', 'Battery lantern for the main room', 'Extra batteries in the right sizes'],
 'Water and food': [{'t': 'Drinking water', 'q': '1 gallon per person per day, at least 3 days'}, {'t': 'Food that needs no cooking', 'q': '3 days or more'}, 'Manual can opener', 'Cooler and ice packs or frozen water bottles', 'Thermometers for the fridge and freezer'],
 'Phones and news': ['Charged power banks and cables', 'Car charger', 'Battery or hand-crank weather radio', 'Power company\u2019s outage number, written down'],
 'Heat and safety': ['Battery-powered carbon monoxide alarm', 'Smoke alarms with fresh batteries', 'Warm blankets, hats and socks', 'Fire extinguisher', 'First aid kit'],
 'Medicine': ['Prescriptions for at least a week', 'Backup plan for oxygen, CPAP or other powered devices', 'Plan for medicine that has to stay cold'],
 'Home and car': ['Cash in small bills', 'Gas tank at least half full', 'Know how to open the garage door by hand', 'Diapers, formula and pet food, if needed'],
}
OUT_LIST = '<section class="g" id="p-list"><h2>Power outage supply checklist</h2><p>Keep these together in one bin so you can find them in the dark.</p>' + checks(OUTAGE) + '</section>'
OUT_FIRST = sec('p-first', 'What to do first when the power goes out', '<ol><li><b>See if it\u2019s only your house.</b> Look for lights at the neighbors\u2019, then check your breaker box.</li><li><b>Report it.</b> Call or text your power company. Don\u2019t assume somebody else did.</li><li><b>Stay away from downed lines.</b> Treat every one as live. Keep far back and call 911.</li><li><b>Keep the fridge and freezer shut,</b> and write down the time the power went out.</li><li><b>Turn off the stove, oven and space heaters,</b> and unplug electronics. Leave one light switched on so you\u2019ll know when it\u2019s back.</li><li><b>Check on anyone who depends on power</b> for oxygen or other medical equipment. If they\u2019re in trouble, call 911.</li></ol>')
OUT_FOOD = sec('p-food', 'How long is food good without power?', table(['Where it is', 'Safe with the door shut'], [['Refrigerator', 'Up to 4 hours'], ['Full freezer', 'About 48 hours'], ['Half-full freezer', 'About 24 hours']]) + '<h3>Throw out if it was above 40\u00b0F for more than 2 hours</h3><p>Meat, poultry, fish, eggs, leftovers, milk and soft cheese.</p><h3>Usually fine to keep</h3><p>Butter, hard cheese, whole fresh fruit, bread, peanut butter, jelly, ketchup and mustard.</p><p><b>Frozen food</b> can go back in the freezer if it still has ice crystals or is at 40\u00b0F or below. Never taste food to see if it\u2019s safe.</p>')
OUT_QA = qa([
 ('What should I have ready for a power outage?', 'Start with a flashlight for each person, a gallon of water per person per day, food that needs no cooking, charged power banks, a battery radio and a battery carbon monoxide alarm. The <a href="#p-list">full list is above</a>.'),
 ('Can I run a generator in the garage with the door open?', 'No. Carbon monoxide builds up even with the door open, and it can kill in minutes. Run it outside, at least 20 feet from the house, with the exhaust pointed away.'),
 ('Can I plug a generator into a wall outlet?', 'Never. That\u2019s called backfeeding. It sends power back into the lines and can electrocute utility workers and neighbors. Plug things straight into the generator with heavy outdoor cords, or have an electrician install a transfer switch.'),
 ('Will the water still run?', 'City water often does, at least for a while. If you\u2019re on a well, the pump stops with the power, so store extra. See <a href="/emergency-water-storage/">how much water to store</a>.'),
 ('What should I do if it lasts for days?', 'Move everyone into one room, eat fridge food in the first few hours and freezer food after that, and save phone battery. If the house gets too cold or too hot to be safe, go to family or a public shelter. The <a href="/30-day-emergency-supply-list/">30-day list</a> covers longer outages, and the <a href="/winter-storm-checklist/">winter storm page</a> covers staying warm.')])

def pages(kit, sp30, sp90, fam):
    aid = {k: v for k, v in sp90.items() if k in ('First aid and medicine', 'Bleeding, wounds and breaks')}
    aid = {k: [i['t'] for i in v if not i['t'].startswith(('Take a free', 'Antibiotics'))] for k, v in aid.items()}
    ff = ''
    for g in fam:
        ff += f'<div class="ff"><h3>{esc(g["h"])}</h3>'
        if 'f' in g: ff += ''.join(f'<p class="ln"><span>{esc(f[1])}</span></p>' for f in g['f'])
        else: ff += table([c[1] for c in g['cols']], [['\u00a0'] * len(g['cols'])] * 6)
        ff += '</div>'
    P = []
    def add(slug, title, h1, desc, lead, body, sources, pdf=None, app='', short='', wide=False, pdfbody=None):
        P.append(dict(slug=slug, title=title, h1=h1, desc=desc, lead=lead, body=body, sources=sources, pdf=pdf, app=app, short=short or h1, pdfbody=pdfbody or body))
    add('72-hour-kit-checklist', '72-Hour Kit Checklist (Free Printable PDF)', '72-Hour Kit Checklist',
        'Free printable 72-hour emergency kit checklist for your family. Water, food, light, first aid, tools and papers, based on the Ready.gov supply list. No sign-up.',
        'A 72-hour kit holds what each person needs to get through three days without power, stores or running water. This list follows the Ready.gov basic supply list. Print it, walk the house, and check off what you already own first.',
        checks(kit) + qa([
          ('How much water goes in a 72-hour kit?', 'One gallon per person per day, so 3 gallons per person. A family of four needs 12 gallons. See the <a href="/emergency-water-storage/">water storage chart</a> for longer.'),
          ('Where should I keep it?', 'In one or two easy-to-carry bins or a duffel, near the door you\u2019d leave by. Put the items in airtight bags so they stay dry.'),
          ('How often should I check it?', 'Twice a year is easy to remember if you do it when the clocks change. Swap out food, water, medicine and batteries, and make sure the clothes still fit the kids.'),
          ('What comes after 72 hours?', 'Build your home supply next with the <a href="/30-day-emergency-supply-list/">30-day list</a>, or pack a <a href="/bug-out-bag-checklist/">bug out bag</a> in case you have to leave on foot.')]),
        ['ready'], '72-hour-kit-checklist', '#checklist', '72-Hour Kit', pdfbody=checks(kit))
    for d, spx, slug, other in ((30, sp30, '30-day-emergency-supply-list', 90), (90, sp90, '90-day-emergency-supply-list', 30)):
        add(slug, f'{d}-Day Emergency Supply List (Free Printable PDF)', f'{d}-Day Emergency Supply List',
            f'Free printable {d}-day emergency supply list with amounts by family size: water, food, toilet paper, batteries, power, first aid and more. No sign-up.',
            ('A 30-day supply carries your home through an ice storm, a job loss or empty shelves. Start here once your 72-hour kit is packed, and buy a little extra of what you already use each week.' if d == 30 else
             'Ninety days covers a whole season. Finish the 30-day list first, then add the bulk food, spare parts and tools marked 90-day below. Go slowly and stay out of debt to do it.'),
            f'<section class="g"><h2>How much you need for {d} days</h2>{amounts(d)}<p class="sm">Water is 1 gallon per person per day. Calories are figured at 2,000 per person per day, so teens and hard workers need more. TP is toilet paper. Paper goods are averages, in rolls.</p></section><section class="g"><h2>The {d}-day checklist</h2><p>Amounts beside items are for a family of four. The <a href="/#stockpile">free online version</a> refigures them for your household and saves your checkmarks.</p>' + checks(spx) + '</section>' + qa([
              (f'How much food is a {d}-day supply?', f'About {d*2000:,} calories per person. Rice, beans, oats and pasta are the cheapest way to get there. Add canned meat, vegetables, fruit and oil so people will actually eat it.'),
              ('Where do I put it all?', 'Under beds, in closets, on the floor of the pantry. Keep food cool, dry and dark, and off a garage floor that gets hot.'),
              ('How do I keep it from going bad?', 'Date everything, eat the oldest first and replace what you use. The <a href="/#reminders">expiration reminders</a> keep track for you.'),
              (f'What about {other} days?', f'See the <a href="/{other}-day-emergency-supply-list/">{other}-day list</a>.')]),
            ['ready', 'cdcw', 'co'], slug, '#stockpile', f'{d}-Day Supply List',
            pdfbody=amounts(d) + '<p class="sm">Water: 1 gallon per person per day. Calories: 2,000 per person per day. TP is toilet paper; paper goods are in rolls. Amounts beside items below are for a family of four.</p>' + checks(spx))
    add('bug-out-bag-checklist', 'Bug Out Bag Checklist (Free Printable PDF)', 'Bug Out Bag Checklist',
        'Free printable bug out bag checklist: water, food, shelter, clothing, first aid, tools and papers for three days on the move. Simple, light and realistic.',
        'A bug out bag is the one you grab when you have minutes to leave: a wildfire, a flood, a gas leak. Pack for three days and for walking. Every person who can carry a bag gets one.',
        checks(BOB) + qa([
          ('How heavy should it be?', 'Light enough that you can walk a couple of miles with it. Load it, take a walk around the neighborhood, then take out what you didn\u2019t need. Water is the heaviest part, about 8 pounds a gallon.'),
          ('What\u2019s the difference from a 72-hour kit?', 'A <a href="/72-hour-kit-checklist/">72-hour kit</a> can live in a bin and ride in the car. A bug out bag has to ride on your back.'),
          ('Where would we go?', 'Decide that before you need the bag. Write three meeting places in your <a href="/family-emergency-plan-template/">family emergency plan</a>: near home, outside the neighborhood and out of town. Then use <a href="/offline-maps/">offline maps</a> to plan two ways to each one.')]),
        ['ready', 'plan'], 'bug-out-bag-checklist', '', 'Bug Out Bag', pdfbody=checks(BOB))
    add('car-emergency-kit-checklist', 'Car Emergency Kit Checklist (Free Printable PDF)', 'Car Emergency Kit Checklist',
        'Free printable car emergency kit checklist, with winter additions and items for kids and pets. Keep it in the trunk for breakdowns, storms and long delays.',
        'Most emergencies you\u2019ll ever have in a car are small ones: a dead battery, a flat, three hours stuck on an icy highway. This kit fits in one bin in the trunk.',
        checks(CAR) + '<section class="g"><h2>If you\u2019re stuck</h2><ul><li>Stuck in snow: stay with the car, where searchers can find you. Clear snow away from the tailpipe before you run the engine, run it only in short stretches, and crack a window. A blocked tailpipe fills the car with <a href="/power-outage-checklist/#g-co">carbon monoxide</a>.</li><li>Never drive through flood water or around barricades. See <a href="/flood-safety-checklist/">flood safety</a>.</li><li>If a power line falls on the car, stay inside until a trained person removes it.</li></ul></section>',
        ['car', 'cold'], 'car-emergency-kit-checklist', '', 'Car Emergency Kit')
    bn = bag_notes()
    add('get-home-bag-checklist', 'Get Home Bag Checklist: What I Keep in My Vehicle', 'Get Home Bag: What I Keep in My Vehicle',
        'Everything an Army veteran keeps in the bag in his trunk: food, water filter, tarp, fire starters, tourniquet and more. Free printable get home bag checklist.',
        'I was taught to always keep a preparedness bag in the vehicle with 3 days of supplies. If the roads close or the car quits, it gets you home. This is what I carry in mine.',
        bag_pics() + bag_shop() + MYBAG_BODY + bag_next(True) + bn + bag_clip() + qa([
          ('How is this different from a car emergency kit?', 'A <a href="/car-emergency-kit-checklist/">car emergency kit</a> fixes the car: jumper cables, tire tools, a shovel. This bag takes care of you if the car can\u2019t be fixed. Keep both.'),
          ('How is it different from a bug out bag?', 'A <a href="/bug-out-bag-checklist/">bug out bag</a> stays at home for when you have to leave. This one stays in the vehicle for when you have to get back.'),
          ('Should I walk or stay put?', 'If you\u2019re lost or stuck somewhere remote, stay with the vehicle, because that\u2019s where searchers look. Walk only when you know the way and it\u2019s safe.')]),
        ['stb', 'saw', 'pa3', 'ready'], 'get-home-bag-checklist', '', 'Get Home Bag', pdfbody=MYBAG_BODY + bag_next(False) + bn)
    add('first-aid-kit-checklist', 'Survival First Aid Kit Checklist (Free PDF)', 'Survival First Aid Kit Checklist',
        'Free printable first aid kit checklist for home and survival: medicines, wound care, bleeding control, splints and tools, with notes on what to skip.',
        'A store-bought kit is mostly small bandages. This list builds one that can handle a deep cut, a broken wrist or a week of stomach flu when the roads are closed.',
        checks(aid) + qa([
          ('Do I need a tourniquet?', 'If you\u2019ll learn to use it, yes. Buy a genuine CAT or SOF-T from a trusted seller, because fakes break. A free <a href="https://www.stopthebleed.org/">Stop the Bleed</a> class teaches you how.'),
          ('What about antibiotics?', 'Ask your doctor about a prescribed emergency supply. Never use fish or pet antibiotics.'),
          ('How do I use all this?', 'Read the <a href="/medical-survival-guide/">medical survival guide</a>, and take a first aid and CPR class.')]),
        ['stb', 'rc', 'pc'], 'first-aid-kit-checklist', '', 'First Aid Kit', pdfbody=checks(aid) + '<p class="sm">Check dates twice a year. Keep medicine locked away from children. Poison Control: 1-800-222-1222.</p>')
    add('family-emergency-plan-template', 'Family Emergency Plan Template (Free Printable PDF)', 'Family Emergency Plan Template',
        'Free printable family emergency plan template: meeting places, contacts, medical needs, who grabs what and shut-off locations. Fill it in by hand or online.',
        'If the phones are down and your family is in four different places, where does everyone go? Fill this in together at the table. Put one copy on the fridge and one in every bag.',
        '<section class="g"><h2>What goes in the plan</h2>' + ''.join(f'<h3>{esc(g["h"])}</h3><ul>' + ''.join(f'<li>{esc(x[1])}</li>' for x in (g.get('f') or g['cols'])) + '</ul>' for g in fam) + '</section>' + qa([
          ('Why an out-of-area contact?', 'Long-distance calls and texts often get through when local ones don\u2019t. Everyone checks in with the same person, and that person passes the word along.'),
          ('How often should we practice?', 'Walk through it twice a year. Have the kids say the meeting places out loud and point to them.'),
          ('Can I fill it in online?', 'Yes. The <a href="/#family">online version</a> saves only on your own device and prints when you\u2019re done.')]),
        ['plan'], 'family-emergency-plan', '#family', 'Family Emergency Plan', pdfbody=ff)
    add('emergency-water-storage', 'Emergency Water Storage Chart and Safe Water Guide', 'How Much Water to Store, and How to Make It Safe',
        'How much emergency water to store per person, from 3 to 90 days, plus how to boil, bleach or filter water. Free printable chart from CDC and EPA guidance.',
        'Water comes first. You can get by a long time without food, but only about three days without water. Here is how much to store for your household and what to do when it runs out.',
        WATER_BODY + qa([
          ('How long does stored water keep?', 'Rotate tap water you bottled yourself every 6 months. For store-bought water, go by the date on the label.'),
          ('Can I use any bleach?', 'No. Skip scented, color-safe or bleach with added cleaners. Bleach loses strength, so replace it every year.'),
          ('Will a filter do it all?', 'Most portable filters don\u2019t remove viruses. Filter first, then boil or disinfect.')]),
        ['cdcw', 'epa', 'ready'], 'water-storage-chart', '#water', 'Water Storage Chart', pdfbody=WATER_BODY)
    pw = OUT_LIST + OUT_FIRST + guide('g-power').replace('<h2>Power Outage</h2>', '<h2>Before, during and after an outage</h2>') + OUT_FOOD + guide('g-co').replace('<h2>Carbon Monoxide</h2>', '<h2>Carbon monoxide: signs and safety</h2>')
    assert 'Before, during and after an outage' in pw and 'signs and safety' in pw
    add('power-outage-checklist', 'Power Outage Checklist (Free Printable PDF)', 'Power Outage Checklist',
        'Free printable power outage checklist: supplies to have ready, what to do first, how long food stays safe, and generator and heater safety. No sign-up.',
        'Here is what to have ready, what to do first when the lights go out, and how long your food will last. It also shows the generators, solar and heater I use at my own house.',
        pw + my_generator() + my_solar() + my_heat() + OUT_QA, ['pow', 'food', 'co', 'cpsc'], 'power-outage-checklist', '#guides', 'Power Outage', pdfbody=pw)
    add('tornado-safety-checklist', 'Tornado Safety: Watch vs. Warning and Where to Shelter', 'Tornado Safety Checklist',
        'Tornado watch vs. warning, and where to shelter in a house, mobile home, car or outdoors. Clear steps from the National Weather Service. Free printable PDF.',
        'We live in tornado country, and this is the page to read before the sirens. A watch means be ready. A warning means take shelter now.',
        guide('g-tornado'), ['nws'], 'tornado-safety', '#guides', 'Tornado Safety')
    add('winter-storm-checklist', 'Winter Storm Checklist: Home, Car and Frostbite Signs', 'Winter Storm and Extreme Cold Checklist',
        'Winter storm checklist for home and car, plus the signs of hypothermia and frostbite and what to do. Free printable PDF.',
        'Ice takes the power, the roads and the heat all at once. Get the house and car ready before the forecast turns, and know what cold does to a body.',
        guide('g-winter'), ['cold', 'pow'], 'winter-storm-checklist', '#guides', 'Winter Storm')
    add('flood-safety-checklist', 'Flood Safety Checklist: Before, During and After', 'Flood Safety Checklist',
        'Flood safety checklist: what to do before, during and after, and what to do if you\u2019re trapped in a car or building. Free printable PDF.',
        'Flash floods come faster than people expect, and most of the danger is on the road. Know when to leave and where the high ground is.',
        guide('g-flood'), ['fl', 'nwf'], 'flood-safety-checklist', '#guides', 'Flood Safety')
    med = section_guides('medical')
    add('medical-survival-guide', 'Medical Survival Guide: First Aid When Help Is Far Away', 'Medical Survival: First Aid When Help Is Far Away',
        'Illustrated first aid for when help is delayed: CPR, severe bleeding, shock, wounds, broken bones, heat stroke, snakebite and more. Free, works offline.',
        'What to do when the ambulance is delayed, the roads are out or you\u2019re miles from anyone.',
        section_top('medical') + guide('g-firstaid') + ''.join(guide(i) for i in med), ['rc', 'stb', 'pc'], None, '#medical', 'Medical Survival')
    nat = section_top('natural') + ''.join(guide(i) for i in section_guides('natural'))
    add('natural-medicine-guide', 'Natural Medicine Guide: Home Remedies, Honestly Rated', 'Natural Medicine Guide',
        'Home remedies by symptom, each rated by how well studies support it, with who should avoid it. Honey, ginger, peppermint, aloe and more. Free printable PDF.',
        'Home remedies from the kitchen and garden for everyday aches, with an honest word on how well each one works and who should leave it alone.',
        nat, ['pc'], 'natural-medicine-guide', '#natural', 'Natural Medicine')
    off = ''.join(guide(i) for i in section_guides('offgrid'))
    add('off-grid-survival-guide', 'Off-Grid Survival Basics: Shelter, Fire, Water, Waste', 'Off-Grid Survival Basics',
        'Illustrated off-grid survival basics: getting found, building shelter and fire, finding water, toilets, food without a fridge, power and radio. Free PDF.',
        'For when the grid is down or you\u2019re stuck outdoors. Practice these on a good day in the backyard.',
        off, ['cdcw', 'epa', 'co'], 'off-grid-survival-guide', '#offgrid', 'Off-Grid Basics')
    add('desert-survival-guide', 'Desert Survival Guide: Heat, Water and Breakdowns', 'Desert Survival Guide',
        'Desert survival basics: what to do if your car breaks down, how to make water last, heat stroke, flash floods, snakes and a packing list. Free printable PDF.',
        'The desert is a place where small mistakes get big fast: a flat tire, one bottle of water, a short hike at noon. I grew up and trained in the Nevada desert, and these are the basics to know before you go.',
        DESERT + DESERT_LIST, ['deva', 'moja', 'tuma', 'cdch'], 'desert-survival-guide', '', 'Desert Survival')
    add('nuclear-fallout-guide', 'Nuclear Fallout: What to Do in the First 24 Hours', 'Nuclear Fallout Guide: The First 24 Hours',
        'What to do after a nuclear blast: where to shelter, how long to stay, how to clean off fallout, and what plastic sheeting really does. Free printable PDF.',
        'Nobody likes to think about this one, but the steps are simple, and they save lives. Away from the blast itself, most harm from fallout can be prevented by getting indoors in time and staying there.',
        NUKE + NUKE_LIST + '<p>For the full government guides, see the <a href="/survival-pdfs/#official">official manuals</a>.</p>', ['rad', 'cdcr', 'cdcc', 'fsip'], 'nuclear-fallout-guide', '', 'Nuclear Fallout', pdfbody=NUKE + NUKE_LIST)
    return P

GROUPS = [('Checklists', ['72-hour-kit-checklist', '30-day-emergency-supply-list', '90-day-emergency-supply-list', 'bug-out-bag-checklist', 'get-home-bag-checklist', 'car-emergency-kit-checklist', 'first-aid-kit-checklist']),
          ('Plans and charts', ['family-emergency-plan-template', 'emergency-water-storage']),
          ('Storm guides', ['power-outage-checklist', 'tornado-safety-checklist', 'winter-storm-checklist', 'flood-safety-checklist']),
          ('Survival guides', ['medical-survival-guide', 'off-grid-survival-guide', 'desert-survival-guide', 'nuclear-fallout-guide', 'natural-medicine-guide'])]

ORG = {'@type': 'Organization', '@id': SITE + '/#org', 'name': 'Kingdom Life Works LLC', 'url': SITE + '/', 'logo': SITE + '/icon-512.png', 'email': 'michael@kingdomlifeworks.com'}
ME = {'@type': 'Person', '@id': SITE + '/about/#michael', 'name': 'Michael Ben Yah', 'alternateName': 'Michael Peccia', 'url': SITE + '/about/', 'jobTitle': 'Founder of Kingdom Ready', 'description': 'U.S. Army veteran in the Tulsa, Oklahoma area', 'worksFor': {'@id': SITE + '/#org'}}
TOP = ('survival-pdfs', 'about', 'offline-library', 'offline-maps')
ABOUT = '''<section class="g"><h2>Who I am</h2>
<p>I\u2019m Michael Peccia, and I also go by Michael Ben Yah. I served in the U.S. Army, and I live in the Tulsa, Oklahoma area, where tornado warnings and ice storms are part of the calendar.</p>
<p>I grew up in the Nevada desert, and that\u2019s where I got most of my survival and preparedness training. I was in the U.S. Naval Sea Cadet Corps, and I took local survival training for youth. The Army added basic survival training on top of it.</p>
<p>I\u2019ll be straight with you: I\u2019ve trained for this, but I\u2019ve never had to survive for real. I hope I never do, and I hope you never do either. That\u2019s the point of training. You learn it on a good day so it\u2019s there on a bad one.</p>
<p>I made Kingdom Ready so a regular family can get prepared without fear, without a big budget and without sorting through a hundred websites. You can start tonight with what\u2019s already in your pantry.</p></section>
<section class="g"><h2>Why \u201cprepared, not afraid\u201d</h2>
<p>My faith is the reason I prepare. In Genesis 41, Joseph stored grain in the good years, and it fed Egypt and the lands around it when the famine came. He wasn\u2019t hiding from the world. He had enough to share.</p>
<p>That\u2019s why the lists here have a line for extra to give a neighbor or a widow who isn\u2019t ready. You don\u2019t have to share my faith to use any of this. Everyone is welcome.</p></section>
<section class="g"><h2>Where the information comes from</h2>
<p>The storm, water and first aid guides are drawn from sources like Ready.gov, the National Weather Service, the CDC, the EPA and the Red Cross, and the pages link to them so you can check for yourself. The natural medicine guide says plainly which remedies have good support, which don\u2019t, and which ones to skip.</p>
<p>This is general information. It doesn\u2019t replace a doctor, hands-on training or your local officials. If you find a mistake, please <a href="mailto:michael@kingdomlifeworks.com">email me</a> so I can fix it.</p></section>
<section class="g"><h2>How it stays free</h2>
<p>The checklists, guides and PDFs cost nothing and ask for no email. Kingdom Ready is made by my company, Kingdom Life Works LLC. Some links on the gear page earn a small commission when you buy, at no extra cost to you.</p></section>
<section class="g"><h2>Start here</h2><div class="cards"><a class="card" href="/72-hour-kit-checklist/"><b>72-Hour Kit</b><span>The first thing to put together</span></a><a class="card" href="/family-emergency-plan-template/"><b>Family Emergency Plan</b><span>Fill it in at the kitchen table</span></a><a class="card" href="/tornado-safety-checklist/"><b>Tornado Safety</b><span>Watch, warning and where to shelter</span></a><a class="card" href="/survival-pdfs/"><b>Free PDFs</b><span>Print the whole binder</span></a></div></section>'''
# Offline Library page: free Kiwix files. (picture, name, size, search words for Kiwix's library, description)
KIWIX = [
 ('l-small', 'Start with these four', 'They fit on any phone. All four together are about 200 MB.', [
  ('gear/cat-water', 'Water Treatment Library', '20 MB', 'water treatment', 'Finding, collecting and purifying water.'),
  ('gear/cat-aid', 'Medical Library', '67 MB', 'medical library', 'Books on field and emergency medicine.'),
  ('library/knots', 'A Library of Knots', '27 MB', 'knots', 'How to tie the right knot for the job.'),
  ('gear/cat-food', 'Food for Preppers', '93 MB', 'food for preppers', 'Recipes and ways to prepare and store food.')]),
 ('l-more', 'Add these if you have room', 'Good on a newer phone, a tablet or a laptop.', [
  ('library/homestead', 'Appropedia', '555 MB', 'appropedia', 'Build-it-yourself water, solar, sanitation and growing projects.'),
  ('library/disaster', 'Post Disaster Resource Library', '615 MB', 'post disaster', 'Shelter, sanitation and rebuilding after a disaster.'),
  ('library/wikimed', 'WikiMed Medical Encyclopedia', '1.7 GB', 'wikimed', 'Wikipedia\u2019s medical articles. Some photos are graphic.'),
  ('library/repair', 'iFixit Repair Guides', '4 GB', 'ifixit', 'Step-by-step repairs for phones, appliances, tools and more.')]),
 ('l-wiki', 'A whole encyclopedia', 'Pick one. The two big ones belong on a laptop or an external drive.', [
  ('library/ency-simple', 'Simple English Wikipedia', '3 GB', 'wikipedia in simple english', 'Shorter articles in plain words. Good for kids, and the best fit for a phone.'),
  ('library/ency-text', 'Full Wikipedia, no pictures', '53 GB', 'name=wikipedia_en_all', 'Every English article, words only. Pick the one near 49 GiB.'),
  ('library/ency-full', 'Full Wikipedia, with pictures', '127 GB', 'name=wikipedia_en_all', 'Every English article with its pictures. Pick the biggest, near 119 GiB.')]),
]
KAPP = [('Android', 'https://play.google.com/store/apps/details?id=org.kiwix.kiwixmobile'), ('iPhone and iPad', 'https://apps.apple.com/us/app/kiwix/id997079563'), ('Windows, Mac and Linux', 'https://get.kiwix.org/applications/download-options/')]
def library():
    from urllib.parse import quote
    out = '<section class="g" id="l-how"><h2>How it works</h2><ol><li><b>Get the free Kiwix reader.</b> It opens every file on this page. It\u2019s made by a nonprofit project, not by us.</li><li><b>Download inside Kiwix.</b> Open its library and search for a name from this page. Use Wi-Fi, because some files are big.</li><li><b>Test it.</b> Turn on airplane mode and open what you saved. If it opens now, it will open when the power is out.</li></ol><div class="acts">' + ''.join(f'<a class="btn {"primary" if i == 0 else "ghost"}" href="{u}" rel="noopener">{esc(n)}</a>' for i, (n, u) in enumerate(KAPP)) + '</div></section>'
    for i, h, p, items in KIWIX:
        out += f'<section class="g" id="{i}"><h2>{esc(h)}</h2><p>{esc(p)}</p><div class="lib">' + ''.join(f'<article><img src="/img/{pic}.svg" alt="" width="320" height="220" loading="lazy"><div><h3>{esc(n)}</h3><p class="sz">About {z}</p><p>{esc(d)}</p><a class="btn ghost" href="https://library.kiwix.org/#lang=eng&amp;{q if q.startswith("name=") else "q=" + quote(q)}" rel="noopener" aria-label="Find {esc(n)} in the Kiwix library">Find it</a></div></article>' for pic, n, z, q, d in items) + '</div></section>'
    out += '<div class="warn"><strong>Medical files are for reference.</strong> They don\u2019t replace a doctor or hands-on training. If you can reach help, call 911 first.</div>'
    return out + qa([
        ('What does the Find it button do?', 'It opens Kiwix\u2019s own library website in your browser and searches for that file. The site may ask you to confirm once that you\u2019re a person. On a phone, downloading inside the Kiwix app is easier.'),
        ('Will it fit on my phone?', 'Check your free storage first, in your phone\u2019s settings. The first four files need about 200 MB in all. Kiwix shows the exact size before you download.'),
        ('Can I use a memory card or USB drive?', 'Yes, on many Android phones and any computer. For a single file over 4 GB, the card or drive must be formatted as exFAT or NTFS, not FAT32.'),
        ('Why does Kiwix show a different size?', 'Kiwix counts in GiB and we list GB, so its number looks a little smaller. If a Wikipedia file is only 1 to 3 GiB, that\u2019s the Simple English edition, not the full one.'),
        ('Do I need to update the files?', 'Once a year is plenty. Download the new one first, check that it opens, then delete the old one.'),
        ('Do you earn anything from this?', 'No. The reader and the files are free, and these are not affiliate links. The files belong to the people who made them.')]) + '<section class="g"><h2>Keep some of it on paper</h2><p>A phone still needs charging. Print the <a href="/survival-pdfs/">free checklists and guides</a> too, and keep a way to charge your phone in your <a href="/72-hour-kit-checklist/">72-hour kit</a>.</p></section>' + f'<p class="sm">Put together by <a href="/about/">Michael Ben Yah</a>. Sizes checked {TODAY:%B %Y}; they change a little with each new edition. Kingdom Ready is not connected with Kiwix, Wikipedia or iFixit.</p>'

# Offline Maps and Bug Out Plan page
MAPILL = '<figure class="ill"><svg viewBox="0 0 340 236" role="img" aria-label="Example plan map. Home is in the middle. Three places to go are in three directions: Aunt Sue to the northwest, a church camp to the northeast and a friend to the south. Solid lines are the main ways and dashed lines are the backup ways. A gas stop and a water stop are marked along the roads.">' \
 '<rect x="2" y="2" width="336" height="232" rx="10" fill="#1d2b2a"/><path d="M2 150C60 138 92 176 150 170S250 196 338 176V200C250 220 210 194 150 194S60 164 2 174Z" fill="#2f6f9e"/>' \
 '<g fill="none" stroke-linecap="round" stroke-linejoin="round"><g stroke="#e3bd62" stroke-width="5"><path d="M170 122L120 96L58 52"/><path d="M170 122L226 88L286 50"/><path d="M170 122L178 164L236 214"/></g><g stroke="#9fdcff" stroke-width="3.5" stroke-dasharray="2 8"><path d="M170 122L60 120L36 84L58 52"/><path d="M170 122L176 60L230 36L286 50"/><path d="M170 122L292 128L300 190L236 214"/></g></g>' \
 '<g stroke="#0f1024" stroke-width="2"><circle cx="58" cy="52" r="10" fill="#7fc8a0"/><circle cx="286" cy="50" r="10" fill="#7fc8a0"/><circle cx="236" cy="214" r="10" fill="#7fc8a0"/><path d="M170 100l20 17v19h-40v-19z" fill="#f0dca5"/></g>' \
 '<g font-family="Arial,sans-serif" font-size="13" font-weight="700" fill="#fff" text-anchor="middle"><text x="58" y="57" style="fill:#0f1024">1</text><text x="286" y="55" style="fill:#0f1024">2</text><text x="236" y="219" style="fill:#0f1024">3</text><text x="62" y="32">Aunt Sue</text><text x="286" y="30">Church camp</text><text x="190" y="224">Friend</text><text x="170" y="152">HOME</text></g>' \
 '<g font-family="Arial,sans-serif" font-size="11" font-weight="700" fill="#0f1024" text-anchor="middle"><rect x="100" y="78" width="32" height="17" rx="4" fill="#fff"/><text x="116" y="91" style="fill:#0f1024">GAS</text><rect x="232" y="62" width="46" height="17" rx="4" fill="#fff"/><text x="255" y="75" style="fill:#0f1024">WATER</text></g></svg>' \
 '<figcaption>An example: three places in three directions. Gold is the main way. Dotted blue is the backup way.</figcaption></figure>'
BUGOUT = [
 ('When we go', [('go', 'We leave when', 'Officials say evacuate, or a flood warning is out for our creek'), ('meet', 'If we\u2019re apart, we meet at', 'School parking lot, by the flagpole'), ('call', 'Everyone checks in with', 'An out-of-town person and their number')]),
 ('Place 1, close by', [('p1', 'Where', 'Name and street address'), ('p1a', 'Main way', 'Road names, in order'), ('p1b', 'Backup way', 'Avoids the freeway and the creek')]),
 ('Place 2, out of town', [('p2', 'Where', 'A different direction from place 1'), ('p2a', 'Main way', ''), ('p2b', 'Backup way', '')]),
 ('Place 3, farther away', [('p3', 'Where', 'A third direction'), ('p3a', 'Main way', ''), ('p3b', 'Backup way', '')]),
 ('On the road', [('stops', 'Stops we marked', 'Gas, water, hospital, rest area'), ('foot', 'If we have to walk', 'Nearest place we can reach on foot, and the way there'), ('who', 'Who drives and who grabs what', '')]),
]
def maps():
    btn = lambda t, u, k='ghost': f'<a class="btn {k}" href="{u}" rel="noopener">{t}</a>'
    form = ''.join(f'<h3>{esc(h)}</h3><div class="card">' + ''.join(f'<div class="field"><label for="bo-{k}">{esc(l)}</label><textarea id="bo-{k}" data-k="{k}" rows="2" placeholder="{esc(x)}"></textarea></div>' for k, l, x in f) + '</div>' for h, f in BUGOUT)
    out = '<div class="warn"><strong>An offline map can\u2019t see today\u2019s dangers.</strong> It won\u2019t know about flooded roads, fires, wrecks or closed bridges. Follow your local officials and road signs over any app, and never drive through flood water.</div>'
    out += sec('m-how', 'Does GPS work with no signal?', '<p>Yes. Your phone finds itself by listening to satellites, and that doesn\u2019t need cell service, Wi-Fi or a data plan. What it does need is a map already saved on the phone. Without one, you\u2019re just a dot on a blank screen.</p><p>With no signal, the first fix can take a few minutes. Stand outside with a clear view of the sky and give it time.</p>')
    out += sec('m-app', 'Get a free map app', '<p>We suggest <b>CoMaps</b>. It\u2019s free, it doesn\u2019t track you, and it does driving and walking directions with no internet. The maps come from OpenStreetMap, which volunteers all over the world keep up.</p><div class="acts">' + btn('CoMaps for Android', 'https://play.google.com/store/apps/details?id=app.comaps.google', 'primary') + btn('CoMaps for iPhone', 'https://apps.apple.com/us/app/comaps/id6747180809') + '</div><h3>Other good choices</h3><ul class="dl">' + ''.join(f'<li><div><a href="{u}" rel="noopener"><b>{t}</b></a><span>{d}</span></div></li>' for t, u, d in [
        ('Organic Maps', 'https://organicmaps.app/', 'Very much like CoMaps, and also free. Most of the steps below are the same.'),
        ('OsmAnd', 'https://osmand.net/', 'More tools for hikers and radio folks, but harder to learn. The free version limits how many maps you can download.'),
        ('Google Maps offline', 'https://support.google.com/maps/answer/6291838', 'Fine as a second map. Offline it only gives driving directions, and saved areas expire if you don\u2019t update them.'),
        ('USGS topographic maps', 'https://topobuilder.nationalmap.gov/', 'Free government maps that show hills, creeks and trails. Build one for your area and print it.')]) + '</ul>')
    out += sec('m-steps', 'How to use CoMaps, step by step', '<p>Do this at home on Wi-Fi. It takes about 20 minutes. Button names can change a little when the app updates.</p><ol>' + ''.join(f'<li><b>{a}</b> {b}</li>' for a, b in [
        ('Open it and allow location.', 'Choose \u201cPrecise\u201d if your phone asks.'),
        ('Save your maps.', 'Tap the menu (three lines), then <b>Download Maps</b>. Get your whole state, plus every state you might drive through. Some states come in several pieces, so get them all.'),
        ('Mark your home.', 'Tap your house on the map, then tap the <b>star</b>. Give it a clear name.'),
        ('Mark the places you\u2019d go.', 'Search for each one, tap it, and tap the star. Put them all in one list called \u201cBug Out\u201d so they\u2019re easy to find.'),
        ('Get directions.', 'Tap a place, then <b>Route to</b>. Pick the car or the walking person at the top, then <b>Start</b>.'),
        ('Find a backup way.', 'While the route is showing, open the routing options and turn on <b>Avoid freeways</b>. Now you have a second way there.'),
        ('Add a stop.', 'With the route showing, tap a gas station or a friend\u2019s house, then <b>Add Stop</b>.'),
        ('Share it with your family.', 'Open <b>Favorites</b>, export your list and send it to them. They open the file in CoMaps, and everyone has the same marks. Keep a copy of that file, because deleting the app deletes your marks.'),
        ('Test it.', 'Turn on airplane mode, go outside and get directions to one of your places. If it works now, it will work when the towers are down.'),
        ('Keep it fresh.', 'Every couple of months, open Download Maps and tap <b>Check for updates</b>.')]) + '</ol>')
    out += sec('m-bug', 'Build your bug out plan with it', '<p>Leaving isn\u2019t always the safe choice. In many emergencies you\u2019re better off at home. Go when officials tell you to, or when staying is clearly more dangerous. Plan it now, so you aren\u2019t deciding in a panic.</p>' + MAPILL + '<ol>' + ''.join(f'<li><b>{a}</b> {b}</li>' for a, b in [
        ('Pick three places in three directions.', 'One close by, one out of town and one farther away. A fire or flood may block one side. Ask those people first, and check that pets are welcome.'),
        ('Find two ways to each.', 'Look at the map for bridges, creeks and low spots on the main way. Choose a backup that doesn\u2019t use them.'),
        ('Mark what you\u2019ll need on the way.', 'Gas, water, a hospital, a safe place to rest.'),
        ('Plan one trip on foot.', 'Use the walking directions to a place you could really reach with your bag and your kids.'),
        ('Choose your signal to leave.', 'Write down exactly what makes you go. Leaving early beats sitting in traffic.'),
        ('Keep at least half a tank.', 'Gas pumps don\u2019t work when the power is out. Fill up when a storm is in the forecast.'),
        ('Drive it.', 'Take each route once with the family, and one of them after dark. You\u2019ll find the problems on a good day.'),
        ('Put it on paper.', 'Phones break and batteries die. Print your plan and keep a road atlas in the car.')]) + '</ol><p>If an official evacuation route is posted, use it. Shortcuts may be blocked, and private land is still private.</p>')
    out += sec('m-paper', 'Carry two kinds of paper maps', '<p><b>A topographical map</b> shows you the terrain. When you plan a route, you can see if you\u2019ll have to cross a hill or a valley, or if there\u2019s a sudden drop. That helps you pick a better route and stay out of a situation you can\u2019t get out of. It\u2019s most useful in unpopulated areas and places with no roads. You can print one free from <a href="https://topobuilder.nationalmap.gov/" rel="noopener">USGS topoBuilder</a>.</p><p><b>A street map</b> shows you streets, roads and landmarks, and usually addresses. It\u2019s most useful in populated areas.</p>')
    out += f'<section class="g" id="m-plan"><h2>Our bug out plan</h2><p>Fill this in together. It saves only on this device, and nothing is sent anywhere.</p>{form}<div class="acts pdfonly" style="margin-top:16px"><button class="btn primary" type="button" style="font:inherit;font-weight:700" onclick="window.print()">Print our plan</button></div></section>'
    out += sec('m-tips', 'Make your battery last', ul('Turn on airplane mode. GPS still works on most phones, and the phone stops hunting for towers.', 'Turn the screen brightness down and use battery saver.', 'Look at the map, memorize the next few turns, then turn the screen off.', 'Carry a power bank and a cable, and keep a charger in the car.', 'Lost or hurt? Tap your dot on the map to see your coordinates. Read those numbers to 911 so they can find you.'))
    out += qa([
        ('Why don\u2019t you put the maps right in Kingdom Ready?', 'State maps are big, and good directions need a real map app. CoMaps does it for free and keeps its maps updated, so we would rather show you how to use it.'),
        ('How much space does it take?', 'It depends on the state. The app shows the size of each map before you download it, so check there and make sure your phone has room.'),
        ('Will an old phone work?', 'Often, yes. A phone with no service can still use GPS and saved maps. Load it on Wi-Fi, test it, and keep it charged in your bag.'),
        ('Do you earn anything from this?', 'No. The apps are free and these are not affiliate links.')])
    out += '<section class="g"><h2>Read next</h2><div class="cards"><a class="card" href="/bug-out-bag-checklist/"><b>Bug Out Bag</b><span>What to carry</span></a><a class="card" href="/family-emergency-plan-template/"><b>Family Plan</b><span>Contacts and meeting places</span></a><a class="card" href="/car-emergency-kit-checklist/"><b>Car Kit</b><span>What to keep in the trunk</span></a><a class="card" href="/offline-library/"><b>Offline Library</b><span>Free books with no internet</span></a></div></section>'
    out += f'<p class="sm">Put together by <a href="/about/">Michael Ben Yah</a>, U.S. Army veteran in the Tulsa, Oklahoma area. Sources: <a href="https://www.ready.gov/evacuation">Ready.gov: Evacuation</a>, <a href="https://www.comaps.app/support/">CoMaps help</a>, <a href="https://www.usgs.gov/programs/national-geospatial-program/us-topo-maps-america">USGS: US Topo</a>. Updated {TODAY:%B} {TODAY.day}, {TODAY.year}. Kingdom Ready is not connected with any of these apps.</p>'
    return out + """<script>(()=>{const K='krBugout';let d={};try{d=JSON.parse(localStorage.getItem(K))||{}}catch(e){}
document.querySelectorAll('#m-plan textarea').forEach(t=>{t.value=d[t.dataset.k]||'';t.addEventListener('input',()=>{d[t.dataset.k]=t.value;try{localStorage.setItem(K,JSON.stringify(d))}catch(e){}})})})()</script>"""

def shell(slug, title, h1, desc, lead, body, extra=''):
    url = f'{SITE}/{slug}/'
    ld = {'@context': 'https://schema.org', '@graph': [ORG, ME,
        {'@type': {'survival-pdfs': 'CollectionPage', 'offline-library': 'CollectionPage', 'about': 'AboutPage'}.get(slug, 'Article'), 'headline': h1, 'name': h1, 'description': desc, 'url': url, 'mainEntityOfPage': url, 'image': SITE + '/share.png', 'dateModified': TODAY.isoformat(), 'author': {'@id': SITE + '/about/#michael'}, 'publisher': {'@id': SITE + '/#org'}},
        {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Kingdom Ready', 'item': SITE + '/'}] + ([{'@type': 'ListItem', 'position': 2, 'name': 'Free Survival PDFs', 'item': SITE + '/survival-pdfs/'}, {'@type': 'ListItem', 'position': 3, 'name': h1, 'item': url}] if slug not in TOP else [{'@type': 'ListItem', 'position': 2, 'name': h1, 'item': url}])}]}
    crumb = '<a href="/">Home</a> / ' + ('<a href="/survival-pdfs/">Free PDFs</a> / ' if slug not in TOP else '') + f'<span>{esc(h1)}</span>'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | Kingdom Ready</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="article">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="Kingdom Ready: Survival Prep">
<meta property="og:image" content="{SITE}/share.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0f1024">
<link rel="icon" href="/icon-192.png">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/pages.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')}</script>
</head>
<body class="doc">
<header class="top"><div class="wrap"><a class="brand" href="/"><img src="/icon-192.png" alt="" width="40" height="40"><span>Kingdom Ready</span></a><nav><a href="/survival-pdfs/">Free PDFs</a><a href="/about/">About</a><a href="/">Open the app</a></nav></div></header>
<main class="wrap">
<p class="crumb">{crumb}</p>
<h1>{esc(h1)}</h1>
<p class="intro">{lead}</p>
{extra}
{body}
</main>
<footer><div class="wrap">
<p>Kingdom Ready: Survival Prep is made by Kingdom Life Works LLC in Oklahoma.</p>
<p>This is general preparedness information, not professional or medical advice. In an emergency call 911, and always follow your local officials.</p>
<p><a href="/">Home</a> <a href="/about/">About</a> <a href="/survival-pdfs/">Free survival PDFs</a> <a href="/privacy.html">Privacy policy</a> <a href="mailto:michael@kingdomlifeworks.com">Email us</a></p>
</div></footer>
<script>if("serviceWorker" in navigator)addEventListener("load",()=>navigator.serviceWorker.register("/sw.js").catch(()=>{{}}));
// The Android app can't open PDFs, so it doesn't show the buttons.
if(window.Capacitor&&Capacitor.isNativePlatform&&Capacitor.isNativePlatform())document.querySelectorAll(".pdfonly").forEach(e=>e.hidden=true);</script>
</body>
</html>
'''

PDFCSS = '''@page{size:Letter;margin:.55in .6in .7in}
*{box-sizing:border-box}body{margin:0;font:10.5pt/1.4 "Source Sans 3","Segoe UI",Arial,sans-serif;color:#15172b}
[hidden]{display:none}a{color:inherit;text-decoration:none}
.hd{display:flex;align-items:center;gap:14px;border-bottom:3px solid #b98f2e;padding-bottom:10px;margin-bottom:10px}.hd img{width:62px;height:62px;border-radius:50%}
.hd h1{font:700 21pt/1.12 Cinzel,Georgia,serif;margin:0;color:#1b1e4b}.hd p{margin:2px 0 0;color:#555;font-size:10pt}
h2{font:700 15pt/1.2 Cinzel,Georgia,serif;color:#1b1e4b;margin:16px 0 5px;break-after:avoid}
h3,.card h3{font-size:10.5pt;text-transform:uppercase;letter-spacing:.05em;color:#7a5c14;margin:10px 0 4px;border-bottom:1px solid #ccc;padding-bottom:2px;break-after:avoid}
p{margin:0 0 6px}ul,ol{margin:0 0 6px;padding-left:18px}li{margin:0 0 3px}li,p,figure,table,.warn,.recipe,blockquote{break-inside:avoid}
.cks{columns:2;column-gap:26px}.cg{margin-bottom:4px}.cg h3{margin-top:6px}ul.ck{list-style:none;padding:0;break-before:avoid}ul.ck li{display:flex;gap:8px;margin:0 0 2.5px;line-height:1.2}
.bx{flex:none;width:12px;height:12px;border:1.4px solid #222;border-radius:2px;margin-top:1px}ul.ck b{display:block;font-size:9.5pt;color:#444;font-weight:600}ul.ck em{font-style:normal;font-size:8pt;font-weight:700;border:1px solid #7a5c14;color:#7a5c14;border-radius:8px;padding:0 5px}
table{width:100%;border-collapse:collapse;margin:6px 0 8px}th,td{border:1px solid #999;padding:4px 8px;text-align:left}th{background:#eceaf6}
.sm{font-size:9.5pt;color:#555}.warn,.care,.see{border:1.5px solid #a33;border-radius:6px;padding:7px 10px;margin:8px 0}.warn.info,.care{border-color:#b98f2e}.recipe{border:1.5px solid #b98f2e;border-radius:6px;padding:7px 10px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.tw{display:grid;grid-template-columns:1fr 1fr;gap:12px}.tw>div,.card{border:1px solid #bbb;border-radius:6px;padding:8px 10px}.tw b,blockquote cite{display:block}
blockquote{margin:8px 0;border-left:3px solid #b98f2e;padding:2px 12px;font-style:italic}cite{font-style:normal;font-weight:700;font-size:9.5pt}
.ev{border:1px solid #333;border-radius:9px;font-size:8pt;padding:0 6px;text-transform:none;letter-spacing:0;color:#333}.keyrow span{margin-right:8px}
.ff h3{margin-top:9px}.ff td{height:24px}.ff .ln{border-bottom:1px solid #888;min-height:38px;margin:0 0 4px}.ff .ln span{font-size:9pt;color:#555}
figure.ill{margin:6px 0 8px;border:1px solid #bbb;border-radius:6px;padding:6px;--s:#000;--a:#7a5600;--bf:#eee;--r:#c00020;--i:#9fdcff;--w:#b98a50;--d:#e6e2d8;--bx:#f6f6f6;--tp:#5f8f6f;--nt:#fff;--in:#ddd}
figure.ill svg{display:block;width:100%;max-width:330px;margin:0 auto}figcaption{font-size:9pt;color:#444;text-align:center;margin-top:3px}
'''
ILL = '\n'.join(l for l in re.search(r'<style>(.*?)</style>', src, re.S).group(1).splitlines() if l.startswith('.ill '))
PDFCSS += ILL + '.ill .gf{fill:#e3bd62}.ill .short{fill:#ccc}.ill .shd{stroke:#777}.ill .night{stroke:#999}'

def main():
    logo = 'data:image/png;base64,' + base64.b64encode((ROOT / 'icon-192.png').read_bytes()).decode()
    with sync_playwright() as pw:
        try: b = pw.chromium.launch()
        except Exception: b = pw.chromium.launch(channel='chrome')
        pg = b.new_page()
        pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        pg.goto((ROOT / 'index.html').as_uri(), wait_until='domcontentloaded')
        kit = pg.evaluate('kit')
        ex = '''d=>Object.fromEntries(Object.entries(sp).map(([c,a])=>[c,a.filter(i=>d>=90||!i.only90).map(i=>({t:i.t,q:i.q?i.q(4,d,0):'',n90:!!i.only90}))]))'''
        sp30, sp90 = pg.evaluate(ex, 30), pg.evaluate(ex, 90)
        fam = pg.evaluate('()=>(' + fam_form() + ')')
        P = pages(kit, sp30, sp90, fam)
        by = {p['slug']: p for p in P}
        (ROOT / 'pdf').mkdir(exist_ok=True)
        from pypdf import PdfReader, PdfWriter
        foot = f'<div style="width:100%;font:8pt Arial;color:#666;padding:0 .6in;display:flex;justify-content:space-between"><span>Free from Kingdom Ready &middot; ready.kingdomlifeworks.com</span><span>General information, not professional or medical advice. Emergency: 911</span><span class="pageNumber"></span></div>'
        def pdf(name, title, sub, body):
            pg.unroute_all(); pg.goto('about:blank')
            pg.set_content(f'<!doctype html><html lang="en"><head><title>{esc(title)} | Kingdom Ready</title><link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@700&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet"><style>{PDFCSS}</style></head><body><div class="hd"><img src="{logo}" alt="Kingdom Ready"><div><h1>{esc(title)}</h1><p>{esc(sub)}</p></div></div>{body}</body></html>', wait_until='load')
            pg.evaluate('document.fonts.ready')
            f = ROOT / 'pdf' / f'{name}.pdf'
            pg.pdf(path=str(f), format='Letter', print_background=True, display_header_footer=True, header_template='<span></span>', footer_template=foot, prefer_css_page_size=True, tagged=True)
            r = PdfReader(str(f)); w = PdfWriter(clone_from=r)
            w.add_metadata({'/Title': title + ' | Kingdom Ready', '/Author': 'Kingdom Life Works LLC', '/Subject': 'Free printable from ' + SITE})
            w.write(str(f)); return len(r.pages)
        made = [p for _, slugs in GROUPS for p in (by[s] for s in slugs) if p['pdf']]
        for p in made: p['n'] = pdf(p['pdf'], p['h1'], f'Updated {TODAY:%B %Y}. Print it, use it, share it.', p['pdfbody'])
        cover = '<h2>What\u2019s inside</h2><ol>' + ''.join(f'<li>{esc(p["h1"])} ({p["n"]} page{"s" if p["n"] > 1 else ""})</li>' for p in made) + '</ol><h2>How to use it</h2><p>Print it double-sided, punch it for a three-ring binder and keep it where the whole family can find it when the power is out. Fill in the family plan first.</p><blockquote>A prudent man foreseeth the evil, and hideth himself: but the simple pass on, and are punished.<cite>Proverbs 22:3 (KJV)</cite></blockquote><p>You may print and share these pages freely. Please keep them whole and don\u2019t sell them.</p>'
        pdf('_cover', 'Kingdom Ready Family Prep Binder', 'All of our printables in one file', cover)
        w = PdfWriter()
        for n in ['_cover'] + [p['pdf'] for p in made]: w.append(str(ROOT / 'pdf' / f'{n}.pdf'), outline_item=None if n == '_cover' else next(p['h1'] for p in made if p['pdf'] == n))
        w.add_metadata({'/Title': 'Kingdom Ready Family Prep Binder', '/Author': 'Kingdom Life Works LLC'})
        w.write(str(ROOT / 'pdf' / 'kingdom-ready-prep-binder.pdf')); nb = len(w.pages); (ROOT / 'pdf' / '_cover.pdf').unlink()
        # share picture
        pg.set_viewport_size({'width': 1200, 'height': 630})
        pg.set_content(f'<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@700&family=Source+Sans+3:wght@600&display=swap" rel="stylesheet"><body style="margin:0;height:630px;background:radial-gradient(ellipse at top,#2a2d6b,#0f1024 75%);display:flex;align-items:center;gap:56px;padding:0 80px;box-sizing:border-box;color:#f0dca5"><img src="data:image/png;base64,{base64.b64encode((ROOT/"icon-512.png").read_bytes()).decode()}" style="width:360px;border-radius:50%"><div><div style="font:700 68px/1.1 Cinzel,serif">Free Survival Checklists</div><div style="font:600 34px/1.35 \'Source Sans 3\',sans-serif;color:#f3f1ea;margin-top:22px">Printable PDFs for your kit, your home and your family</div></div>', wait_until='load')
        pg.evaluate('document.fonts.ready'); pg.screenshot(path=str(ROOT / 'share.png'))
        b.close()

    size = lambda n: f'{max(1, round((ROOT / "pdf" / (n + ".pdf")).stat().st_size / 1024)):,} KB'
    def dl(p): return f'<a class="btn primary pdfonly" href="/pdf/{p["pdf"]}.pdf">Download the PDF</a>' if p['pdf'] else ''
    for p in P:
        appbtn = f'<a class="btn ghost" href="/{p["app"]}">Use it online</a>' if p['app'] else ''
        extra = f'<div class="acts">{dl(p)}{appbtn}</div>' + (f'<p class="sm pdfonly">Free, {p["n"]} page{"s" if p["n"] > 1 else ""}, {size(p["pdf"])}. No email or sign-up.</p>' if p['pdf'] else '')
        ids = re.findall(r'<section class="g" id="([\w-]+)"><h2>(.*?)</h2>', p['body'])
        if len(ids) > 4: extra += '<nav class="toc" aria-label="On this page"><b>On this page</b><ul>' + ''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in ids) + '</ul></nav>'
        grp = next(s for _, s in GROUPS if p['slug'] in s)
        rel = ([s for s in grp if s != p['slug']] + ['72-hour-kit-checklist', 'family-emergency-plan-template', 'emergency-water-storage', '30-day-emergency-supply-list'])
        rel = [s for i, s in enumerate(rel) if s not in rel[:i] and s != p['slug']][:4]
        tail = '<section class="g"><h2>Read next</h2><div class="cards">' + ''.join(f'<a class="card" href="/{s}/"><b>{esc(by[s]["short"])}</b><span>{esc(by[s]["desc"].split(": ")[0] if False else by[s]["h1"])}</span></a>' for s in rel) + '</div></section>'
        tail += '<p class="sm">Put together by <a href="/about/">Michael Ben Yah</a>, U.S. Army veteran in the Tulsa, Oklahoma area. Sources: ' + ', '.join(f'<a href="{S[k][1]}">{esc(S[k][0])}</a>' for k in p['sources']) + f'. Updated {TODAY:%B} {TODAY.day}, {TODAY.year}.</p>'
        d = ROOT / p['slug']; d.mkdir(exist_ok=True)
        (d / 'index.html').write_text(shell(p['slug'], p['title'], p['h1'], p['desc'], esc(p['lead']), p['body'] + tail, extra), encoding='utf-8')
    # hub
    hub = ''
    for name, slugs in GROUPS:
        hub += f'<section class="g"><h2>{name}</h2><ul class="dl">'
        for s in slugs:
            p = by[s]
            hub += f'<li><div><a href="/{s}/"><b>{esc(p["h1"])}</b></a><span>{esc(p["desc"])}</span></div>' + (f'<a class="btn primary pdfonly" href="/pdf/{p["pdf"]}.pdf" aria-label="Download {esc(p["h1"])} PDF">PDF</a>' if p['pdf'] else f'<a class="btn ghost" href="/{s}/">Read</a>') + '</li>'
        hub += '</ul></section>'
    hub += '<section class="g" id="official"><h2>Free manuals from official sources</h2><p>These come from the agencies and groups that wrote them. We link to them there instead of copying them, so you get the current edition.</p>' + ''.join(f'<h3>{esc(g)}</h3><ul class="dl">' + ''.join(f'<li><div><a href="{u}"><b>{esc(t)}</b></a><span>{d}</span></div></li>' for t, u, d in items) + '</ul>' for g, items in OFFICIAL) + '</section>'
    hub += '<section class="g"><h2>Want more on your phone?</h2><p>See <a href="/offline-library/">Build Your Offline Library</a> for free medical, water, repair and encyclopedia downloads that work with no internet, and <a href="/offline-maps/">Offline Maps and Your Bug Out Plan</a> for finding your way with no signal.</p></section>'
    hub += qa([('Are these really free?', 'Yes. No email, no account. Print as many as you like and hand them to your neighbors, your church or your class. Please don\u2019t sell them.'), ('Why print them?', 'A phone runs down and a website needs a signal. Paper still works in the third day of an outage.')])
    ex = f'<div class="acts pdfonly"><a class="btn primary" href="/pdf/kingdom-ready-prep-binder.pdf">Download the whole binder</a></div><p class="sm pdfonly">Every printable below in one file: {nb} pages, {size("kingdom-ready-prep-binder")}.</p>'
    (ROOT / 'survival-pdfs').mkdir(exist_ok=True)
    (ROOT / 'survival-pdfs' / 'index.html').write_text(shell('survival-pdfs', 'Free Survival PDFs: Printable Prepper Checklists', 'Free Survival PDFs and Printable Checklists',
        f'{len(made)} free survival PDFs to print: 72-hour kit, 30 and 90-day supplies, bug out bag, car kit, first aid, water, storms and a family plan. No sign-up.',
        'Print them, put them in a binder and share them with a neighbor. No email and no sign-up.', hub, ex), encoding='utf-8')
    (ROOT / 'about').mkdir(exist_ok=True)
    (ROOT / 'about' / 'index.html').write_text(shell('about', 'About Michael Ben Yah and Why This Is Free', 'About Kingdom Ready',
        'Kingdom Ready was made by Michael Ben Yah, a U.S. Army veteran in the Tulsa, Oklahoma area, to help families prepare for storms and hard times without fear.',
        'Free emergency prep for regular families, made in Oklahoma by an Army veteran.', ABOUT), encoding='utf-8')
    (ROOT / 'offline-library').mkdir(exist_ok=True)
    (ROOT / 'offline-library' / 'index.html').write_text(shell('offline-library', 'Offline Survival Library: Free Downloads', 'Build Your Offline Library',
        'Save survival books, medical references, repair guides and even Wikipedia on your phone or laptop, free, so you can read them with no internet.',
        'When the internet goes down, you can still have a whole library in your pocket. These downloads are free, and they work with no signal at all.', library()), encoding='utf-8')
    (ROOT / 'offline-maps').mkdir(exist_ok=True)
    (ROOT / 'offline-maps' / 'index.html').write_text(shell('offline-maps', 'Offline Maps and Bug Out Plan: Free Guide', 'Offline Maps and Your Bug Out Plan',
        'How to use free offline maps with GPS and no cell signal, step by step, plus how to plan your bug out routes. Includes a plan you can fill in and print.',
        'When the cell towers go down, your phone can still show you the way, if you save the maps first. Here is how to set it up and plan where your family would go.', maps()), encoding='utf-8')
    slugs = ['about', 'survival-pdfs', 'offline-library', 'offline-maps'] + [s for _, g in GROUPS for s in g]
    # styles: the app's own, plus the page layout
    (ROOT / 'pages.css').write_text('/* Built by tools/build_pages.py from the styles in index.html. */\n' + re.search(r'<style>(.*?)</style>', src, re.S).group(1) + (ROOT / 'tools' / 'pages-extra.css').read_text(), encoding='utf-8')
    urls = [('/', None)] + [(f'/{s}/', None) for s in slugs]
    (ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{SITE}{u}</loc><lastmod>{TODAY}</lastmod></url>\n' for u, _ in urls)
        # the printable PDFs, so searches for a printable can land on one
        + ''.join(f'  <url><loc>{SITE}/pdf/{f.name}</loc></url>\n' for f in sorted((ROOT / 'pdf').glob('*.pdf'))) + '</urlset>\n')
    (ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
    # home page link list, and the offline list in sw.js
    ix = (ROOT / 'index.html').read_text(encoding='utf-8')
    links = ''.join(f'<li><a href="/{s}/">{esc(by[s]["h1"]) if s in by else {"about": "About Kingdom Ready", "offline-library": "Build Your Offline Library", "offline-maps": "Offline Maps and Your Bug Out Plan"}.get(s, "Free Survival PDFs")}</a></li>' for s in slugs)
    ix, n = re.subn(r'(<!-- PAGES:START -->).*?(<!-- PAGES:END -->)', lambda m: m.group(1) + f'<ul class="more">{links}</ul>' + m.group(2), ix, flags=re.S); assert n == 1
    (ROOT / 'index.html').write_text(ix, encoding='utf-8')
    sw = (ROOT / 'sw.js').read_text()
    sw, n = re.subn(r'/\*PAGES\*/.*?/\*END\*/', lambda m: '/*PAGES*/"./pages.css", ' + ', '.join(f'"./{s}/"' for s in slugs) + '/*END*/', sw, flags=re.S); assert n == 1
    (ROOT / 'sw.js').write_text(sw)
    for p in P: print(f'{p["slug"]:36} title {len(p["title"])+16:3} desc {len(p["desc"]):3} pdf {p.get("n", "-")}')
    print('binder', nb, 'pages', size('kingdom-ready-prep-binder'))
main()
