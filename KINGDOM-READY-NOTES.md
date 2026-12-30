# Kingdom Ready: getting it on Google Play

Keep this file. Every step for the website, the Android app, Google Play and the
affiliate links is here.

## What's new on the website

- **Expiration reminders**: people add what they've stored and its "good until"
  date. In the Android app the phone reminds them 30 days ahead, 7 days ahead and
  on the day, at 9 AM.
- **Family emergency plan**: meeting places, contacts, people, who grabs what,
  shut-offs. Saved only on the phone, with a print button.
- **Offline guides**: power outage, tornado, winter storm and extreme cold,
  flood, carbon monoxide, first aid basics. Sourced from the National Weather
  Service, CDC, Ready.gov, FoodSafety.gov, the Red Cross and Mayo Clinic (linked
  in the footer).
- **Medical Survival**: bleeding, shock, wounds, breaks, heat, cold, bites and more,
  for when help is delayed. Based on the 2024 Heart Association and Red Cross
  first aid guidelines.
- **Natural Medicine Guide**: home remedies by symptom, each marked Good support,
  Some support, Traditional or Skip it, with safety warnings.
- **Off-Grid Basics**: getting found, shelter, fire, water, waste, food, power, radio.
- **Gear We Recommend**: hidden until you add affiliate links (section 6).
- **Privacy policy** at ready.kingdomlifeworks.com/privacy.html, which Google
  Play requires.

The Android app opens the live website, the same way the study app does. A push
to GitHub reaches the app with no new build.

---

## 1. Put the changes in (Termux)

Download `kingdom-ready.patch` to your Download folder. If you don't have the
repo on your phone yet:

```
cd ~
git clone https://github.com/michaelpeccia/kingdom-ready.git
```

Then:

```
cd ~/kingdom-ready
git pull
git am /storage/emulated/0/Download/kingdom-ready.patch
git push
```

The website updates in about a minute.

## 2. Add the app build file (GitHub website)

1. Open github.com/michaelpeccia/kingdom-ready
2. **Add file** → **Create new file**
3. Name it exactly: `.github/workflows/android.yml`
4. Paste everything from `android.yml` (sent with this note)
5. **Commit changes**

## 3. Signing key secrets (once)

Use the same key you set up for the study app. Google Play only uses it to
check that uploads come from you. Swap in your key's file name and alias:
`kingdom-study-release.jks` / `kingdomstudy`, or
`kingdom-life-release.jks` / `kingdomlife`.

```
read -s -p "Key password: " P; printf '%s' "$P" > ~/keys/pass.txt; unset P; echo
keytool -list -keystore ~/keys/kingdom-study-release.jks -storepass:file ~/keys/pass.txt
base64 -w0 ~/keys/kingdom-study-release.jks | gh secret set ANDROID_KEYSTORE_BASE64 -R michaelpeccia/kingdom-ready
gh secret set ANDROID_KEYSTORE_PASSWORD -R michaelpeccia/kingdom-ready < ~/keys/pass.txt
gh secret set ANDROID_KEY_ALIAS -R michaelpeccia/kingdom-ready -b kingdomstudy
rm ~/keys/pass.txt
```

Stuck at a `Key password:` prompt? Tap **CTRL**, then **c**.

## 4. Build

1. github.com/michaelpeccia/kingdom-ready → **Actions**
2. **Build Kingdom Ready app** → **Run workflow** → **Run workflow**
3. When it's green, download **kingdom-ready-android** from the bottom of the run.
   - `KingdomReady-N.apk`: install it on your phone to test
   - `KingdomReady-N.aab`: this is the file you upload to Google Play

Test on your phone: add a reminder dated a few days out, and when it asks,
allow notifications.

---

## 5. Google Play listing

Create the app in Play Console once your account is ready (personal now with 12
testers for 14 days, or the LLC account once your D-U-N-S number comes).

- **App name:** Kingdom Ready: Survival Prep
- **Package:** com.kingdomlifeworks.kingdomready (it's set by the build, so you can't change it later)
- **Free**, no ads, no in-app purchases
- **Category:** Lifestyle (Tools also fits)
- **Privacy policy:** https://ready.kingdomlifeworks.com/privacy.html
- **Contact email:** michael@kingdomlifeworks.com
- **Website:** https://ready.kingdomlifeworks.com

**Short description (80 characters max):**

```
Free prep checklists, expiration reminders, family plan and offline storm guides
```

**Full description:**

```
Be ready before the storm comes. Kingdom Ready is a free emergency prep app from Kingdom Life Works, and everything in it works offline.

SUPPLY CHECKLISTS
• 72-hour emergency kit, based on the Ready.gov supply list
• 30-day and 90-day home stockpile lists that figure amounts for your household: water, food, toilet paper, batteries, generators, solar power, first aid and more

EXPIRATION REMINDERS
Add your stored water, food, batteries and medicines with their "good until" dates. Your phone reminds you 30 days ahead, 7 days ahead and on the day, so nothing goes bad on the shelf.

FAMILY EMERGENCY PLAN
Meeting places, an out-of-area contact, each person's medical needs, who grabs what, and where the shut-offs are. Print a copy for the fridge and every go-bag.

OFFLINE GUIDES
Power outages, tornadoes, winter storms and extreme cold, floods, carbon monoxide, first aid basics, and how to make water safe to drink. Drawn from the National Weather Service, CDC, Ready.gov, the Red Cross and Mayo Clinic.

MEDICAL SURVIVAL
Step-by-step first aid for when help is delayed: severe bleeding, shock, wounds, broken bones, heat stroke, hypothermia, snakebite and more.

NATURAL MEDICINE GUIDE
Home remedies sorted by symptom, with an honest rating of how well each is supported and who should avoid it.

OFF-GRID BASICS
Shelter, fire, finding water, sanitation, safe canning, backup power and radios.

WATER CALCULATORS
How much water to store for your family, and how much bleach makes it safe.

PREPARED, NOT AFRAID
Joseph stored grain in the years of plenty (Genesis 41). Preparing is wisdom, and our trust stays in YHWH.

PRIVATE BY DESIGN
No account, no ads, no tracking. Everything you enter stays on your phone.

Kingdom Ready gives general preparedness information, not professional or medical advice. It is not a medical device and does not diagnose, treat, cure or prevent any condition. In an emergency, call 911. Always follow your local officials.
```

**App content answers (Play Console → Policy → App content):**

- Ads: **No**
- Data safety: **No data collected, no data shared.** Everything stays on the
  device. (The reminders use notifications on the phone; that is not data
  collection.)
- Target audience: **18 and over** is simplest; 13+ also fits
- Content rating questionnaire: Reference/news/educational, no violence, no
  user content
- Health apps declaration: Google asks every app. Kingdom Ready now has first aid
  AND natural remedy information, so declare it. Pick the choice closest to
  medical reference and education. It doesn't measure, diagnose or treat
  anything. Keep the "not a medical device" line in the description.
- Government apps: No. News app: No.

**Graphics you need:** app icon 512×512 (use `icon-512.png`), a feature graphic
1024×500 (ask Claude to make one), and at least 2 phone screenshots (take them on
your phone: checklist, reminders, family plan, a guide).

---

## 6. Affiliate links

All links live at the top of the **Gear We Recommend** part of `features.js`
(look for `const SHOP`). The section stays hidden until at least one item has a
link, and the disclosure shows with it.

### Amazon Associates: website only

1. Sign up at affiliate-program.amazon.com with ready.kingdomlifeworks.com as your site.
2. Amazon reviews the account after you make **3 qualifying sales within 180 days**. Your own purchases don't count.
3. Your tracking ID **kingdomready-20** is already in `amazonTag`. To change it, edit that line in `features.js` and push.

Amazon links show only on the website, never inside the Play app. Amazon's
mobile app rules don't allow Amazon pages inside an app like this one, and
in-app links have to come through their product API. Keeping Amazon to the
website keeps the account safe.

### Brand programs: website and app

Sign up, and when you're approved, paste your affiliate link into that item's
`link: ''`. Before you do, check that the program's terms allow links inside a
mobile app.

| Company | What | Where to sign up |
|---|---|---|
| ReadyWise | Emergency food | ReadyWise affiliate program (FlexOffers or their site) |
| Valley Food Storage | Emergency food | AvantLink |
| EcoFlow | Solar generators | Awin |
| Jackery | Solar generators | Jackery affiliate page |
| LifeStraw | Water filters | LifeStraw affiliate page |
| Survival Frog | Prep gear | Awin |

**BLUETTI (Awin, approved December 2026):** three links are in. Luna at BLUETTI
approved by email on December 24, 2026: the links are allowed in the Android app,
code AFF5OFF works for the Elite 30 V2 and Elite 200 V2 (ELITE5OFF is for the
Elite 100 V2), and we may use the product photos from their Awin product feed.
Photos may only be resized or cropped, with no other changes, so the cards load
BLUETTI's own photo from its address (`photo`) and fall back to our drawing offline.
The Pioneer Na uses code NaAFF6 (5% off, tested in the cart December 24, 2026). Left out December 24, 2026: Elite 400, EB70S and X30
(sold out), and the Elite 300 (code ends December 31, 2026).

**Modern Roots Life (own program, approved December 2026, 20%):** 28 products in
five categories, shown on the website AND in the Play app. Josh Truex (owner) approved
by email on December 26, 2026: the links are allowed in the Android app, and we may use
their photos as long as they promote his products and nothing else. So never put his
photos on a category tile, another brand, or a general ad. Dashboard: modernrootslife.bixgrow.com.
Whole-store link: www.modernrootslife.com/kingdomready (in `SHOP.stores`). Orders from family don't count.
The cards load his own photo from its address (`photo`) and fall back to our drawing
(`tools/make_wellness_art.py`) offline. Held back, not listed: Thyroid
Support, both Men's Performance products, Pressure In My Veins lotion and
Bug BACK lotion.

**My Patriot Supply (Ready Alliance, approved December 2026, affiliate ID 1418):**
nine products plus a whole-store tile. These show on the website AND in the Play app:
Sean Montana confirmed by email on December 23, 2026 that links are allowed in the
app and that we may use product photos from their site. Dashboard:
prepared.everflowclient.io. Ads or banners you make yourself need his approval first.
Each button opens its exact product, using the links Sean emailed on December 29, 2026.
They are the product address plus `MPS_REF` in `features.js`. The 72-Hour Food Kit was
sold out that day (expected back mid-January, not certain): remove that note when it returns.

To add a brand that isn't listed, copy one item in `SHOP.items` and change it.
Set `brand` to the company name and the disclosure at the top adds it by itself.

**Categories and pictures:** the Gear page is a grid of categories (`SHOP.cats`).
Each item's `cat` says which one it's in. Pictures are in `img/gear/`. To use a
real photo, add it to that folder and put its file name in the item's `img`.

---

## Before you publish: one thing to look at

The 30 and 90-day lists recommend **long-burning candles** and **oil lanterns**.
The Red Cross and the power outage guide in this same app say to use flashlights,
not candles, because of fire risk. The items already carry safety notes. You can
keep them as they are, or drop the candle line so the app gives one message.

---

## 7. Getting found on Google

Each topic now has its own page (72-hour kit, 30-day list, bug out bag, water
and so on) plus a **Free Survival PDFs** page. Google ranks pages, not apps, so
these are what people will find.

### Do this once: Google Search Console

1. Go to **search.google.com/search-console** and sign in with Google
2. Choose **Domain** and type `kingdomlifeworks.com`
3. Google gives you a line starting with `google-site-verification=`. Paste it to
   Claude to add in Cloudflare, or add it yourself: Cloudflare, kingdomlifeworks.com,
   DNS, Add record, Type **TXT**, Name **@**, Content = that line
4. Back in Search Console press **Verify**
5. Open **Sitemaps** and enter: `https://ready.kingdomlifeworks.com/sitemap.xml`
6. In the search bar at the top, paste `https://ready.kingdomlifeworks.com/survival-pdfs/`
   and press **Request indexing**. Do the same for the 72-hour kit page.

Check it once a month. **Performance** shows what people searched to find you.

### What moves you up

- Links from other sites. Share a specific page (like the bug out bag list), not
  just the home page.
- Ask churches, county emergency managers, homeschool groups and preppers you know
  to link to the free PDFs page.

### My bag page

`/get-home-bag-checklist/` shows the photos in `img/gobag/`. When you buy something
from the "next store trip" list, tell Claude, or move it from `BAG_NEXT` to `MYBAG`
in `tools/build_pages.py` and rebuild.

### My generator

`/power-outage-checklist/` shows the photos in `img/power/`. The words are in
`my_generator()` in `tools/build_pages.py`. A running video with voice over may come later.

### BTECH radio links

Affiliate id: michael777. Add `/ref/michael777/` to the end of any baofengtech.com
product address. BTECH sales (Katy) approved by email on
December 24, 2026: we may use their product photos next to the links, on the site and
in the app, and the links are allowed in the Android app. Keep the disclosure clear.

### Offline Library page

`/offline-library/` points people to the free Kiwix reader and its files. Nothing is
hosted by us, and there are no affiliate links. The list is `KIWIX` in
`tools/build_pages.py`. The buttons search Kiwix's library by name instead of linking to a
file, because Kiwix deletes old editions and direct links would break. Don't copy iFixit
files onto our site: they are licensed for non-commercial use.

### Offline Maps page

`/offline-maps/` teaches CoMaps (a free map app) and has a bug out plan people fill in.
The plan is saved only on their device. The words are in `maps()` in `tools/build_pages.py`.
Once or twice a year, open CoMaps and check that the button names in the steps still match.

### Changing a list, page or PDF

Edit the list in `index.html` (bug out bag and car kit are at the top of
`tools/build_pages.py`), then ask Claude to rebuild, or on a computer run:

```
python3 tools/build_pages.py
```

Bump `VERSION` in `sw.js`, then commit and push. The medical guide has no PDF yet on
purpose: printed copies can't be corrected, so it waits for TJ's review.

### Dr. Sarah, The Natsarim Naturopath

Her link sits at the bottom of the Natural Medicine guide in `index.html` (`id="n-sarah"`).
"Dr." and her credentials (DNM, DFM, DHM, PhD) were added at her request on December 29, 2026.
Her schools have not been confirmed. Keep the "not a physician" line, and leave out "licensed".

---

## Search engines

- **Google** reads `sitemap.xml`, which is submitted in Search Console. The
  sitemap lists every guide page and every PDF, and `tools/build_pages.py`
  keeps it current.
- **Bing and others** are told about changed pages on every push by
  `.github/workflows/indexnow.yml`. The 32-character `.txt` file in the main
  folder is the public key for that. Do not delete it. To send every page again:
  **Actions** → **Tell search engines** → **Run workflow**.
