"""Check the live SMTP settings in the API container.

    docker compose exec api python check_email.py you@example.com

The script never prints passwords. Exit code 0 means SMTP accepted the message,
not that it arrived in a mailbox. Check inbox and spam folders.
"""
import sys
from app import mailer

if len(sys.argv) != 2 or "@" not in sys.argv[1]:
    sys.exit("usage: python check_email.py you@example.com")

recipient = sys.argv[1]
cfg = mailer._cfg()
print(f"SMTP: {cfg['host'] or '(disabled - local outbox)'}:{cfg['port']}, "
      f"TLS: {cfg['tls']}, auth: {cfg['auth']}, user: {cfg['user'] or '(unset)'}, "
      f"sender: {cfg['sender']}")
if cfg['host'] and not cfg['password']:
    sys.exit("ERROR: AGRILINK_SMTP_PASSWORD is empty in this container. Update .env and recreate the API.")

ok = mailer.send_email(recipient, "Test email",
                       "If you can read this, AgriLink SMTP is working.", wait=True)
if ok:
    print("OK - the SMTP server accepted the message; check inbox/spam.")
else:
    print("FAILED -", mailer.LAST_ERROR['error'])
    if '535' in (mailer.LAST_ERROR['error'] or ''):
        print("Fix: Google rejected the app password. Create a new app password at "
              "https://myaccount.google.com/apppasswords while logged into "
              f"{cfg['user']}, save it in this project's .env, then "
              "run: docker compose up -d --force-recreate api")
    sys.exit(1)
