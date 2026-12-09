# Running AgriLink with Docker

> **v0.9.3 update:** rebuild with `docker compose up -d --build` - your data volume is kept
> (never use `docker compose down -v`). On start-up the API removes the old demo farmer
> "Nomsa Mthembu" (farmer@example.com) together with her listings and orders, and adds the
> new database columns automatically. Orders now have 15-minute countdowns (farmer approval,
> then driver claim) - see `CHANGELOG_v0.9.3.md`. No `.env` changes are needed.
> Email is delivered to real users only when SMTP is configured; otherwise
> reminders appear in the app and in the local email outbox.

Two containers, started together and restarted automatically:

| Container | What it runs | Address |
|---|---|---|
| `agrilink-api` | FastAPI backend (one worker) | http://localhost:8000 (docs at `/docs`) |
| `agrilink-web` | nginx serving the home page and the four apps | http://localhost:5000 |

The database, product photos and the local email outbox live in a Docker **volume** named `agrilink_data`, so they survive restarts, rebuilds and `docker compose down`.


## Gmail SMTP for email notifications (v0.9.3 mail fix)

The **existing backend and four frontends are unchanged**; only the mailer and
related configuration/testing were updated. Email delivery requires valid
credentials; no application code can override a Google `535 BadCredentials`
response.

1. In the Google Account that matches your SMTP sender, turn on 2-Step
   Verification and generate an **App Password** at
   https://myaccount.google.com/apppasswords. Revoke any password previously
   exposed in a chat or shared file. The app password belongs to that Google
   Account; it is **not** your ordinary Gmail login password.
2. Copy your existing `.env` into this version's project root. Preserve your
   `AGRILINK_SECRET_KEY` to keep existing sessions valid. Set:

   ```env
   AGRILINK_SMTP_HOST=smtp.gmail.com
   AGRILINK_SMTP_PORT=587
   AGRILINK_SMTP_TLS=on
   AGRILINK_SMTP_AUTH=login
   AGRILINK_SMTP_USER=YOUR_ACCOUNT@gmail.com
   AGRILINK_SMTP_PASSWORD=YOUR_NEW_16_CHARACTER_APP_PASSWORD
   AGRILINK_MAIL_FROM=AgriLink <YOUR_ACCOUNT@gmail.com>
   ```

   The value may be pasted with or without Gmail's display spaces; this mailer
   normalizes them for Gmail. Keep `.env` out of Git and ZIP files.
3. Rebuild (the **code** changed, not just environment variables), recreate the
   API container and verify email:

   ```powershell
   docker compose up -d --build --force-recreate api
   docker compose exec api python check_email.py YOUR_ACCOUNT@gmail.com
   docker compose logs --tail=60 api
   ```

   `check_email.py` is now included in the Docker image. A successful test
   means Gmail accepted a message; check the recipient inbox/spam as well.

**Troubleshooting:** If output reports `535 Gmail rejected the username/app
password`, create a fresh App Password in the *same* Gmail account configured
in `AGRILINK_SMTP_USER`, save it to `.env` and recreate the API. The `535` error
is a Google credential rejection, **not** a Docker port or code bug. If Google
closes the connection, the mailer logs which stage failed and tries a second
connection once if safe. It does **not** automatically retry a rejected password
or retry uncertain message submissions, to avoid duplicates. The buyer, farmer,
transport and admin **in-app** notifications continue to work even if email
fails. There is no automatic delivery of previously failed emails.

**Important for 2FA:** Do not enable OTP exposure on internet-accessible
installations. A pending code cannot be emailed while Gmail rejects the
credentials. With SMTP_HOST empty, local development instead prints codes in
API logs and saves them in `/data/outbox`; that is only for trusted local demos.

## 1. First run

Install **Docker Desktop** (Windows: it needs WSL 2, which the installer sets up). Then, in this folder (the one with `docker-compose.yml`):

```powershell
copy .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"    # copy the output
notepad .env                                                    # paste it after AGRILINK_SECRET_KEY=
docker compose up -d --build
```

Wait until `docker compose ps` shows both containers as **healthy** (about 30 seconds the first time), then open http://localhost:5000.

Demo logins (created because `AGRILINK_SEED=1`):

| Role | Login |
|---|---|
| Buyer | buyer@example.com / password123 |
| Farmer | none - register one in the farmer app (the old demo farmer was removed in v0.9.3) |
| Driver | transport@example.com / password123 |
| Admin | admin@agrilink.co.za / admin123 |

## 2. Everyday commands

```powershell
docker compose ps                # status and health
docker compose logs -f api       # live backend log (emails print here if SMTP is not set)
docker compose restart api       # restart one service
docker compose down              # stop and remove containers (DATA IS KEPT)
docker compose up -d --build     # start again / rebuild after you change code
```

**Never** run `docker compose down -v` unless you want to delete the database and photos: `-v` removes the volume.

## 3. How "runs constantly" works

- `restart: unless-stopped` restarts a container if it crashes and starts it again whenever Docker starts. It does not restart a container you stopped yourself.
- **Docker Desktop must itself be running.** On Windows: Docker Desktop > Settings > General > tick *Start Docker Desktop when you sign in*. Your PC must stay on and awake.
- For genuinely 24/7 hosting, run the same `docker compose up -d` on an always-on machine (a cloud VM such as an Azure Linux VM with Docker installed, or a spare computer). Nothing in the files changes.

## 4. Settings (`.env`)

| Setting | Meaning |
|---|---|
| `AGRILINK_SECRET_KEY` | Required. Keep it the same between restarts, or everyone is signed out. The API refuses to start without it. |
| `AGRILINK_SEED` | `1` creates the demo accounts and listings on start (safe to leave on; it only adds what is missing). Use `0` for anything real, and change the admin password. |
| `AGRILINK_EXPOSE_OTP` | `1` shows sign-up, 2FA and reset codes on screen for demos. Use `0` once real email works. |
| `AGRILINK_SMTP_*`, `AGRILINK_MAIL_FROM` | Real email. Leave the host empty and emails are printed in `docker compose logs api` and saved in the volume's `outbox` folder instead. |
| `AGRILINK_BIND` | `127.0.0.1` (default): only this computer can connect. `0.0.0.0`: other devices on your network can too. |
| `AGRILINK_ORIGINS` | The web addresses people use to open the apps (see section 5). |

After editing `.env`: `docker compose up -d` (the API picks up the change).

## 5. Opening it from a phone or another computer

1. In `.env` set `AGRILINK_BIND=0.0.0.0`.
2. Find your computer's address (e.g. `192.168.1.20`) and set
   `AGRILINK_ORIGINS=http://localhost:5000,http://127.0.0.1:5000,http://192.168.1.20:5000`
3. `docker compose up -d`, allow ports 5000 and 8000 through the firewall, then open `http://192.168.1.20:5000` on the other device.

The apps call the API on the same address at port **8000**, so both ports must be reachable. If the page loads but the apps say they can't reach the server, the address is missing from `AGRILINK_ORIGINS`.

## 6. Backup and restore (do this before you show or update anything important)

SQLite should be copied with its own backup command, not by copying the file while the app is running:

```powershell
docker compose exec api python -c "import sqlite3; s=sqlite3.connect('/data/agrilink.db'); d=sqlite3.connect('/data/backup.db'); s.backup(d)"
docker compose cp api:/data/backup.db ./agrilink-backup.db
```

Product photos are in the same volume under `/data/media`:

```powershell
docker compose cp api:/data/media ./media-backup
```

To restore the database: `docker compose down`, then start a temporary container that mounts the volume and replaces `/data/agrilink.db` with your backup, then `docker compose up -d`.

## 7. Updating the application

Change the code, then run `docker compose up -d --build`. Only the changed image is rebuilt, and the volume (your data) is untouched. New database columns are added automatically on start.

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| `api` keeps restarting, log says `AGRILINK_SECRET_KEY is not set` | Fill it in `.env`, then `docker compose up -d`. |
| `port is already allocated` | Something else uses 8000 or 5000 (e.g. a backend you started by hand). Stop it. |
| `web` stays "waiting" | It starts only after `api` is healthy. Check `docker compose logs api`. |
| Apps load but can't reach the server | Opening from another address? Add it to `AGRILINK_ORIGINS` (section 5). |
| Old page after an update | Hard-refresh (Ctrl+F5); the apps use service workers. |
| Entrypoint error `\r: command not found` on Windows | The Dockerfile strips Windows line endings; rebuild with `docker compose build --no-cache`. |

## 9. Limits of this setup

- **One API worker.** The rate limiter, live updates (SSE) and the order time-limit sweep run inside the process, so do not raise the worker count or run several API containers.
- **SQLite on one volume**: fine for a demo and a small pilot, not for many concurrent writers. The code reads `AGRILINK_DATABASE_URL` for a move to PostgreSQL (not tested).
- **No HTTPS.** Traffic is plain HTTP. For the public internet put a reverse proxy with a certificate (Caddy, nginx, Azure Front Door) in front, and set `AGRILINK_ORIGINS` and the frontend's API address to the https names.
- The demo accounts and `AGRILINK_EXPOSE_OTP=1` are for demonstrations only. Turn both off before real users.
- The photo check, maps and weather need internet access in the user's browser.
