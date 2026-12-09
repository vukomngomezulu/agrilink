"""v0.9.2: farmer response reminders and buyer cancellation rights."""
from datetime import timedelta

from app import models, scheduler
from app.auth import utcnow
from .conftest import TestingSessionLocal, pay_order


def _place(client, buyer, listing, qty=2):
    response = client.post('/orders', headers=buyer['headers'],
                           json={'product_id': listing['id'], 'quantity': qty})
    assert response.status_code == 200, response.text
    return response.json()['id']


def _at(minutes):
    db = TestingSessionLocal()
    try:
        return scheduler.run_sweep(db, now=utcnow() + timedelta(minutes=minutes))
    finally:
        db.close()


def test_paid_order_reminds_farmer_at_10_and_5_minutes_left_then_cancels_at_15(client, buyer, farmer, listing):
    """v0.9.3: the farmer has 15 minutes from payment to approve."""
    oid = _place(client, buyer, listing)
    pay_order(client, buyer, oid)
    assert _at(4)['reminded_farmers'] == 0            # 11 min left - nothing yet
    assert _at(6)['reminded_farmers'] == 1            # 9 min left - first reminder
    assert _at(7)['reminded_farmers'] == 0            # not repeated
    assert _at(11)['reminded_farmers'] == 1           # 4 min left - final reminder
    assert _at(12)['reminded_farmers'] == 0
    titles = [n['title'] for n in client.get('/notifications', headers=farmer['headers']).json()]
    assert sum(1 for x in titles if x.startswith('Reminder: approve within')) == 1
    assert sum(1 for x in titles if x.startswith('Final reminder: approve within')) == 1
    assert client.get('/orders/mine', headers=buyer['headers']).json()[0]['status'] == 'pending'

    assert _at(16)['cancelled_no_farmer'] == 1        # time is up
    o = client.get('/orders/mine', headers=buyer['headers']).json()[0]
    assert o['status'] == 'cancelled' and o['cancel_reason'] == 'farmer_timeout' and o['payment_status'] == 'refunded'
    assert client.get('/products/mine', headers=farmer['headers']).json()[0]['quantity'] == 20


def test_unpaid_order_does_not_trigger_farmer_reminder(client, buyer, farmer, listing):
    _place(client, buyer, listing)
    result = _at(16)
    assert result['reminded_farmers'] == 0
    assert not any('Reminder:' in n['title'] for n in client.get(
        '/notifications', headers=farmer['headers']).json())


def test_approved_order_no_longer_triggers_farmer_reminder(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing)
    pay_order(client, buyer, oid)
    approved = client.post(f'/orders/{oid}/approve', headers=farmer['headers'])
    assert approved.status_code == 200, approved.text
    assert _at(16)['reminded_farmers'] == 0


def test_buyer_can_cancel_paid_pending_order_and_stock_is_restored(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing, 3)
    pay_order(client, buyer, oid)
    # A farmer cannot access the buyer's endpoint.
    assert client.post(f'/orders/{oid}/buyer-cancel', headers=farmer['headers']).status_code == 403
    cancelled = client.post(f'/orders/{oid}/buyer-cancel', headers=buyer['headers'])
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()['refunded'] is True
    o = client.get('/orders/mine', headers=buyer['headers']).json()[0]
    assert o['status'] == 'cancelled' and o['payment_status'] == 'refunded'
    assert o['cancel_reason'] == 'buyer_cancelled'
    stock = client.get('/products/mine', headers=farmer['headers']).json()[0]
    assert stock['quantity'] == 20
    assert _at(16)['reminded_farmers'] == 0
    assert client.post(f'/orders/{oid}/buyer-cancel', headers=buyer['headers']).status_code == 400


def test_buyer_cannot_cancel_approved_order(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing)
    pay_order(client, buyer, oid)
    assert client.post(f'/orders/{oid}/approve', headers=farmer['headers']).status_code == 200
    r = client.post(f'/orders/{oid}/buyer-cancel', headers=buyer['headers'])
    assert r.status_code == 400
    assert client.get('/orders/mine', headers=buyer['headers']).json()[0]['status'] == 'accepted'
