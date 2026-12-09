"""Unit checks for Gmail SMTP that need no network or third-party packages.

Run from agrilink-backend:
  python -m unittest discover -s tests -p test_mailer_gmail_unittest.py -v
"""
import os
import smtplib
import unittest
from unittest.mock import patch

from app import mailer


class SMTPFake:
    instances = []
    auth_error = None
    send_error = None

    def __init__(self, host, port, timeout=None, context=None):
        self.host, self.port = host, port
        self.esmtp_features = {"auth": "LOGIN PLAIN XOAUTH2"}
        self.calls = []
        type(self).instances.append(self)

    def __enter__(self): return self
    def __exit__(self, *_): return False

    def starttls(self, context=None):
        self.calls.append('starttls')

    def ehlo(self):
        self.calls.append('ehlo')
        return (250, b'hello')

    def login(self, user, password, initial_response_ok=True):
        self.calls.append(("login", user, password, initial_response_ok,
                           self.esmtp_features.get("auth")))
        if type(self).auth_error:
            raise type(self).auth_error

    def send_message(self, message):
        self.calls.append(("send", message["To"], message["Subject"], message["From"]))
        if type(self).send_error:
            raise type(self).send_error


class GmailMailTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            'AGRILINK_SMTP_HOST': 'smtp.gmail.com',
            'AGRILINK_SMTP_PORT': '587',
            'AGRILINK_SMTP_TLS': 'on',
            'AGRILINK_SMTP_USER': 'demo@gmail.com',
            'AGRILINK_SMTP_PASSWORD': 'abcd efgh ijkl mnop',
            'AGRILINK_MAIL_FROM': 'AgriLink <no-reply@agrilink.local>',
        }, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        SMTPFake.instances = []
        SMTPFake.auth_error = None
        SMTPFake.send_error = None
        self.mock = patch.object(mailer.smtplib, 'SMTP', SMTPFake)
        self.mock.start()
        self.addCleanup(self.mock.stop)
        mailer.LAST_ERROR['error'] = None

    def test_default_gmail_login_mode_with_sender_and_spaced_password(self):
        cfg = mailer._cfg()
        self.assertEqual(cfg['auth'], 'login')
        self.assertEqual(cfg['password'], 'abcdefghijklmnop')
        self.assertEqual(cfg['sender'], 'AgriLink <demo@gmail.com>')
        self.assertTrue(mailer.send_email('buyer@example.com', 'Order approved', 'Your order', wait=True))
        instance = SMTPFake.instances[0]
        self.assertEqual(instance.calls[0:2], ['starttls', 'ehlo'])
        self.assertIn(('login', 'demo@gmail.com', 'abcdefghijklmnop', False, 'LOGIN'), instance.calls)
        self.assertEqual(instance.calls[-1][0], 'send')

    def test_rejected_password_gives_specific_google_535_error(self):
        SMTPFake.auth_error = smtplib.SMTPAuthenticationError(535, b'bad credentials')
        self.assertFalse(mailer.send_email('buyer@example.com', 'OTP', '123456', wait=True))
        self.assertEqual(len(SMTPFake.instances), 1)
        self.assertIn('Gmail rejected', mailer.LAST_ERROR['error'])
        self.assertNotIn('abcdefghijklmnop', mailer.LAST_ERROR['error'])

    def test_transient_auth_disconnect_retried_once_before_submission(self):
        class FirstDisconnect(SMTPFake):
            def login(self, user, password, initial_response_ok=True):
                if len(type(self).instances) == 1:
                    raise smtplib.SMTPServerDisconnected('connection closed')
                return super().login(user, password, initial_response_ok)
        with patch.object(mailer.smtplib, 'SMTP', FirstDisconnect):
            FirstDisconnect.instances = []
            self.assertTrue(mailer.send_email('buyer@example.com', 'Hello', 'Message', wait=True))
            self.assertEqual(len(FirstDisconnect.instances), 2)

    def test_does_not_retry_after_submission_started(self):
        SMTPFake.send_error = smtplib.SMTPServerDisconnected('connection lost during DATA')
        self.assertFalse(mailer.send_email('buyer@example.com', 'Hello', 'Message', wait=True))
        self.assertEqual(len(SMTPFake.instances), 1)
        self.assertIn('message submission', mailer.LAST_ERROR['error'])

    def test_missing_password_is_reported_without_contacting_gmail(self):
        os.environ['AGRILINK_SMTP_PASSWORD'] = ''
        self.assertFalse(mailer.send_email('buyer@example.com', 'Hello', 'Message', wait=True))
        self.assertIn('password is empty', mailer.LAST_ERROR['error'])
        self.assertEqual(len(SMTPFake.instances), 1)
        # Config check occurs before login, so no message was submitted.
        self.assertNotIn('send', [c[0] for c in SMTPFake.instances[0].calls if isinstance(c, tuple)])

    def test_non_gmail_provider_keeps_auto_login(self):
        os.environ['AGRILINK_SMTP_HOST'] = 'smtp.example.org'
        os.environ['AGRILINK_MAIL_FROM'] = 'Test <noreply@example.org>'
        self.assertTrue(mailer.send_email('buyer@example.com', 'Hello', 'Message', wait=True))
        instance = SMTPFake.instances[0]
        self.assertIn(('login', 'demo@gmail.com', 'abcd efgh ijkl mnop', True, 'LOGIN PLAIN XOAUTH2'), instance.calls)


if __name__ == '__main__':
    unittest.main()
