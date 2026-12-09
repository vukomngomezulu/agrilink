# Running AgriLink (v0.9.1)

> **Docker:** to run everything in containers that restart automatically, see `DOCKER.md` (`docker compose up -d --build`).


Two processes: the backend API (port **8000**) and the static front-end (port
**5000**). Use those exact ports — CORS is locked to them (or set
`AGRILINK_ORIGINS`). Use Chrome/Edge; the map and photo check need internet.

## 0. Upgrading from an older version? Start with a fresh database
v0.8/v0.9 change the rules for listings (fixed product names, ±20% price band,
required photo) and for accounts (an emailed code verifies every new account).
Delete your old database and re-seed so the demo data follows the new rules:

```bash
cd agrilink-backend
# Windows:  del agrilink.db        macOS/Linux:  rm agrilink.db
```
(An old `agrilink.db` still opens — new columns are added automatically — but
its listings were made under the old rules.)

## 1. Backend (Terminal 1)

**First time only — install and create the demo data:**
```bash
cd agrilink-backend
python -m venv venv
# Windows:  venv\Scripts\Activate.ps1      macOS/Linux:  source venv/bin/activate
pip install -r requirements.txt
python seed.py          # creates agrilink.db, the demo accounts AND your settings file .env
```

**Settings live in `agrilink-backend/.env`** — no more typing `$env:...` lines.
It is created automatically on the first run (with a random secret key). Open it
in any text editor and fill in your Resend details once:
```
AGRILINK_SMTP_HOST=smtp.resend.com
AGRILINK_SMTP_PORT=587
AGRILINK_SMTP_USER=resend
AGRILINK_SMTP_PASSWORD=re_your_real_api_key
AGRILINK_MAIL_FROM=AgriLink <onboarding@resend.dev>
```
Leave `AGRILINK_SMTP_HOST` empty to keep emails in the terminal and the
`outbox/` folder instead. Set `AGRILINK_EXPOSE_OTP=1` in `.env` to also show
codes on screen for demos. (Anything typed in the terminal still overrides `.env`.)

**Keep `.env` private** — it holds your Resend API key. It is not part of the
project you share: everyone you send AgriLink to gets their own `.env` on their
first run and can add their own key (or leave email in outbox mode).

With Resend's test sender `onboarding@resend.dev`, emails only reach the address
you signed up to Resend with. To email anyone, verify your own domain in Resend
and use an address on it in `AGRILINK_MAIL_FROM`. (Free plan: 100 emails/day.)

**Check email before a demo:**
```
python check_email.py you@example.com
```
It prints `OK`, or the exact error (e.g. `535 Authentication credentials invalid`
= the API key in `.env` is wrong).

**Every time — start the server:**
```bash
cd agrilink-backend
# Windows:  venv\Scripts\Activate.ps1      macOS/Linux:  source venv/bin/activate
python -m uvicorn app.main:app --port 8000
```
The first lines tell you whether email is set up, e.g.
`[agrilink] settings loaded from …\.env | email: via smtp.resend.com:587 from AgriLink <onboarding@resend.dev>`
Confirm at http://localhost:8000/docs.

## 2. Front-end (Terminal 2)
```bash
cd agrilink-frontend
python -m http.server 5000
```
Open **http://localhost:5000** and pick a role. Admin is at
`/admin-dashboard/` (not linked from the home page).

| Role | URL | Login |
|---|---|---|
| Buyer | /buyer-app/ | buyer@example.com / password123 |
| Farmer | /farmer-app/ | register one - the old demo farmer was removed in v0.9.3 |
| Driver (verified) | /transport-app/ | transport@example.com / password123 |
| Admin | /admin-dashboard/ | admin@agrilink.co.za / admin123 |

Hard-refresh each app once (Ctrl+Shift+R) so the browser drops the old cached files.
The demo accounts are already verified, so they don't need an email code.

## Testing the v0.9 changes
- **Registration with an emailed code**: register in any app. Every field is
  checked (bad email, short phone number, one-letter name, password without a
  number are flagged in red). Farmers and drivers also give gender and **date of
  birth** (18+); there is no ID number any more. After *Create account* you see
  "Check your email": enter the 6-digit code from the email (terminal / `outbox/`
  locally, or your inbox with Resend) and you are verified and signed in.
  Farmers can list and drivers can take deliveries straight away. *Send a new
  code* resends; signing in before confirming asks for a code again.
- **Admin review and flagging**: admin → *User Review* lists farmers and drivers
  with name, surname, gender, date of birth/age, email-confirmed, contact
  details, vehicle and activity. *Flag* (a reason is required; presets
  available) emails the person the reason: a flagged farmer's listings are hidden
  and they can't list, a flagged driver can't see or accept deliveries, a flagged
  buyer can't order (buyers can be flagged from the *Buyers* page). The person
  sees a banner with the reason. *Remove flag* restores the account and emails them.
- **Ratings after delivery**: the buyer's home page shows "Rate your delivery";
  the rating asks for stars for the **product**, the **delivery**, the **farmer**
  and the **AgriLink app experience**, plus optional comments. Product ratings
  appear on the product page; admin → *Feedback* shows averages, the app-rating
  breakdown, lowest-rated products and buyers' comments about the app.

## Still in place from v0.8
- **Listing a product** (farmer): the name is picked from a list for the
  category; the recommended market price and the allowed ±20% range are shown
  and the price is pre-filled; a price outside the range is refused. A photo is
  required; if the photo check thinks it shows something else (e.g. an animal
  when listing potatoes) the listing is blocked. If it can't confirm the photo
  (or the model can't load offline) the farmer must tick "I confirm this photo
  shows the item".
- **Admin removes a listing**: *Listings → Remove* asks for a reason; the farmer
  is emailed it and can't relist it.
- **Returns**: *My orders → Return* (reason required, within 48 h) puts the order
  "under review" - nothing is refunded until an admin approves it on *Returns*.
- **Sandbox payments**: every payment screen says "SANDBOX – SIMULATED PAYMENTS";
  no CVV anywhere. Test card `4242 4242 4242 4242` (any future expiry);
  `4000 0000 0000 0002` is declined.
- **2FA by email**: Profile → Security → *Turn on two-factor sign-in*.
- **Email notifications** for orders, deliveries, flags, removals and returns
  (users can switch notification emails off; account emails always go).

### The order loop (from v0.7)
Buyer pays → farmer *Confirm* → driver *Accept delivery* (allow location to
stream GPS) → buyer *Track* → buyer reads the 4-digit hand-off code → driver
*Mark delivered* and enters it.

## Tests
```bash
cd agrilink-backend && pytest -q     # 171 passed
```

## Common issues
- **Login fails / CORS error** → front-end must be on **:5000**, backend **:8000**.
- **Where's my code / email?** → look in the backend terminal or `agrilink-backend/outbox/`.
- **Emails not sent** → look at the `[agrilink] … email:` line when the server starts.
  "NOT configured" = fill in `AGRILINK_SMTP_HOST` / `AGRILINK_SMTP_PASSWORD` in `.env`
  and restart. Then run `python check_email.py you@example.com`.
  From `onboarding@resend.dev` Resend only delivers to your own Resend account
  address; verify a domain to email anyone else. Check the spam folder too.
- **Photo check says it couldn't run** → the MobileNet model loads from a CDN and needs internet.
- **Map blank** → map tiles and routing need internet.
