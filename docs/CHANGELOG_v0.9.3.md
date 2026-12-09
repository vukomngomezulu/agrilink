# AgriLink v0.9.3

## 1. Nomsa removed from the database
* The demo farmer **Nomsa Mthembu** (`farmer@example.com`) is no longer created by `seed.py`.
* Existing databases are cleaned automatically when the API starts (`app/cleanup.py`): her account,
  her listings and their photo files, every order on those listings with its payments, messages,
  ratings and driver earnings, and notifications that mention her by name. Other accounts are untouched.
  It only matches that exact demo account (demo email **and** her name/username), runs once, and can be
  switched off with `AGRILINK_PURGE_DEMO_FARMER=0`.
* `remove_user.py --email someone@example.com` removes any other test account the same way
  (`docker compose exec api python remove_user.py --email ... --yes`).
* There is now no demo farmer: register one in the farmer app and verify them from the admin dashboard.

## 2. Voice search (buyer app)
* The mic button is always shown. Tapping it starts listening (red pulsing mic); what you say appears
  in the search box live; tap again to stop. Clear messages when the microphone is blocked, no speech
  was heard, there is no internet, or the browser doesn't support it.
* Spoken queries are understood, not just pasted in: "I want tomatoes in Eshowe", "show me fruits under
  20 rand", "cheapest potatoes", and common isiZulu words ("ngifuna ubhanana", "izinkukhu", "imifino").
  Category words set the category filter, "under N rand" sets the maximum price, "fresh" sets the
  freshness filter. A "You said: ..." chip shows what was heard and clears it in one tap.
* The browser often returns several guesses; the one that finds the most products is used.
* Search now matches every word anywhere on the listing (name, category, zone, breed, farmer) and
  ignores singular/plural ("tomato" finds "Tomatoes"), both in the app and in `GET /products?q=`.
* **Voice needs a secure page**: it works on `http://localhost:5000` or over HTTPS, not on a plain
  `http://192.168.x.x` LAN address (browsers block the microphone there). The app says so if you try.

## 3. 15-minute cancellation timers with reminders
| Step | Who | Time limit | Reminders | When time runs out |
|---|---|---|---|---|
| Pay | buyer | 15 min after placing | - | order released, stock returned |
| Approve | farmer | 15 min after payment | 10 and 5 min left | cancelled, buyer refunded, stock returned |
| Accept the delivery | drivers | 15 min after approval | 10 and 5 min left | cancelled, buyer refunded, stock returned |

* A live countdown with a progress bar shows on the buyer's orders/track pages, the farmer's orders and
  the driver's queue; it turns amber under 5 minutes and red under 2. The time left is calculated on the
  server, so a phone with the wrong clock still counts down correctly.
* Reminders are in-app notifications, live pop-ups and (when SMTP is set) emails. A missed sweep sends
  one reminder, never a burst. The farmer's orders show "Reminder sent" / "Final reminder sent", and
  orders closest to their deadline are listed first (drivers' queue too).
* Approving or accepting after the deadline is refused even in the seconds before the background sweep runs.
* Before v0.9.3 the farmer was only reminded (never cancelled) and drivers had 30 minutes.
* Settings: `FARMER_APPROVE_MINUTES`, `DRIVER_CLAIM_MINUTES`, `UNPAID_EXPIRE_MINUTES`, `REMINDER_MINUTES_LEFT`
  (default `10,5`). These names are new on purpose, so an old `.env` with `DRIVER_CANCEL_MINUTES=30`
  doesn't keep the old 30 minutes.

## 4. Buyers can flag wrong product photos
* Product page: "Photo doesn't match? Report it". Delivered orders: "Didn't look like the photo?".
  Reasons: different product, stock/internet photo, misleading quality, inappropriate, other (with a note).
* One open report per buyer per listing, at most 10 a day. A report from a buyer who **received** the
  product counts double.
* At a report weight of 3 (`IMAGE_REPORT_HIDE_WEIGHT`) the photo is hidden from the marketplace
  ("Photo under review") - the listing stays on sale. Farmer and admins are notified.
* The farmer is told on the first report and can tap **Change photo** in My listings (the same in-browser
  photo check runs). A new photo closes the reports, shows it again and tells the reporters.
* Admin dashboard -> **Photo reports**: see the photo and every report, then "Photo is fine - dismiss"
  or "Keep hidden" (with a reason emailed to the farmer). Both are written to the audit log.

## 5. Smoother pages
* Removed the background blur (`backdrop-filter`) from every card, the side menu and the top bars - a
  blur behind each card in a list was the main cause of stutter while scrolling on phones. Cards are a
  touch more opaque so they look the same.
* The washed-out field background is one GPU layer instead of two full-screen layers.
* Page change is a short opacity fade; the loading line only appears if a page takes over 150 ms.
* **Back** returns you to where you were in the list (e.g. product -> back to the grid).
* Orders lists show the last copy instantly and refresh in the background (no skeleton flash when
  switching tabs; measured ~35 ms per tab switch).
* Product cards and order lists load the 400 px thumbnails instead of full photos; photos are cached by
  the browser for an hour (URL changes when a photo is replaced).
* The home page no longer re-downloads the whole marketplace on every visit.
* Logo file 362 KB -> 20 KB (same look). No 300 ms tap delay on phones; skeletons pulse without repainting.
* Service-worker cache versions bumped so browsers pick up the new files.

## Tests
* `tests/test_v093_features.py` (14 tests): demo-farmer purge, countdown fields, late approve/accept,
  configurable reminders, one reminder after a missed sweep, photo reports/hide/replace/admin review,
  word search. Timer tests updated to the 15-minute rules. **194 passed.**
* Checked in Chromium (phone size): voice search with a simulated microphone (English, isiZulu,
  category + price), report flow, countdowns for all three roles, photo replacement, admin review,
  scroll restore on Back, and no JavaScript errors.

---

# Update 2 (same day)

## 1. No more double page titles
Pages that have their own heading ("‹ Notifications", "‹ Orders", ...) no longer repeat the name in
the top bar. Pages without a heading (buyer Home, the driver and admin dashboards) still show it there.
Applies to all four apps.

## 2. Live weather where you are (buyer, farmer, driver)
* A weather chip in the top bar ("☁ 26° Empangeni") shows the current temperature for the person's
  **actual location** (the browser asks once for location permission). If location is not allowed, it
  uses their AgriLink zone and says so, with a "Use my location" button.
* Tap it for details: conditions, feels-like, humidity, wind, rain, the next 8 hours (with chance of
  rain), the next 3 days, and a tip for that role - e.g. farmers "Rain expected - harvest and cover
  produce early", drivers "Rain on the roads - allow extra time", buyers "Hot day - refrigerate fresh
  produce as soon as it arrives".
* The driver dashboard's weather panel uses the same live data (now / today / tomorrow).
* Refreshes every 10 minutes and when you return to the app. Data: Open-Meteo (free, no key); place
  name: BigDataCloud (free), falling back to the nearest KZN zone. Needs internet in the browser.
* Location, like the microphone, only works on `localhost` or `https://` - on a plain LAN address the
  zone is used instead.

## 3. Test codes no longer shown on screen
The "Local test mode - your code is 123456" boxes are gone from sign-up, sign-in (two-factor) and
forgot-password. Codes only arrive by email. `.env.example` now has `AGRILINK_EXPOSE_OTP=0`.
**Set `AGRILINK_EXPOSE_OTP=0` in your own `.env` too.** Without SMTP set up, read the code from
`docker compose logs api` (every email is printed there).
