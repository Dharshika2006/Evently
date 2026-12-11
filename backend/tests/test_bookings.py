from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier

import pytest

from database import utc_now
from models import Event

MY_BOOKINGS = "/api/bookings/me"


@pytest.fixture
def booking_case(login_as, seed_event):
    return seed_event("INDIE-01", seats=4), login_as()


def book(client, event_id, headers, tickets=2):
    return client.post(f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers)


def cancel(client, booking_id, headers):
    return client.post(f"/api/bookings/{booking_id}/cancel", headers=headers)


def seats_left(db_session, event_id):
    with db_session() as session:
        return session.get(Event, event_id).seats_available


@pytest.mark.parametrize("method,path", [
    ("POST", "/api/events/1/book"),
    ("GET", MY_BOOKINGS),
    ("POST", "/api/bookings/1/cancel"),
])
def test_booking_routes_require_authentication(client, method, path):
    assert client.request(method, path, json={"tickets": 1}).status_code == 401


def test_booking_preserves_price_and_is_visible_only_to_owner(
    client, booking_case, db_session, login_as,
):
    event_id, owner = booking_case
    response = book(client, event_id, owner)
    assert response.status_code == 201
    booking = response.json()
    assert booking["ticket_count"] == 2
    assert booking["status"] == "confirmed"
    assert booking["booked_at"]
    assert Decimal(booking["total_price"]) == Decimal("1598.00")
    assert seats_left(db_session, event_id) == 2

    with db_session.begin() as session:
        session.get(Event, event_id).ticket_price = 99900

    booked = client.get(MY_BOOKINGS, headers=owner).json()
    assert [entry["id"] for entry in booked] == [booking["id"]]
    assert Decimal(booked[0]["total_price"]) == Decimal("1598.00")
    other = login_as(email="other@example.com")
    assert client.get(MY_BOOKINGS, headers=other).json() == []


@pytest.mark.parametrize("tickets", [0, -1, 1.5, 2.0, True, "2"])
def test_invalid_tickets_leave_seats_unchanged(client, booking_case, db_session, tickets):
    event_id, owner = booking_case
    assert book(client, event_id, owner, tickets).status_code == 422
    assert seats_left(db_session, event_id) == 4
    assert client.get(MY_BOOKINGS, headers=owner).json() == []


@pytest.mark.parametrize("days,seats,tickets", [(7, 2, 3), (7, 0, 1), (-1, 5, 1)])
def test_unavailable_bookings_leave_seats_unchanged(
    client, db_session, login_as, seed_event, days, seats, tickets,
):
    owner = login_as()
    event_id = seed_event("REJECTED", days=days, seats=seats)
    assert book(client, event_id, owner, tickets).status_code == 409
    assert seats_left(db_session, event_id) == seats
    assert client.get(MY_BOOKINGS, headers=owner).json() == []


def test_cancellation_restores_seats_once(client, booking_case, db_session):
    event_id, owner = booking_case
    booking_id = book(client, event_id, owner).json()["id"]
    cancelled = cancel(client, booking_id, owner)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert seats_left(db_session, event_id) == 4
    assert cancel(client, booking_id, owner).status_code == 409
    assert seats_left(db_session, event_id) == 4


def test_cancellation_requires_owner_and_future_event(client, booking_case, db_session, login_as):
    event_id, owner = booking_case
    booking_id = book(client, event_id, owner).json()["id"]
    other = login_as(email="other@example.com")
    assert cancel(client, booking_id, other).status_code == 404
    with db_session.begin() as session:
        session.get(Event, event_id).date_time = utc_now() - timedelta(seconds=1)
    assert cancel(client, booking_id, owner).status_code == 409
    assert seats_left(db_session, event_id) == 2


def test_event_with_cancelled_booking_history_cannot_be_deleted(
    client, booking_case, login_as,
):
    event_id, owner = booking_case
    booking_id = book(client, event_id, owner).json()["id"]
    assert cancel(client, booking_id, owner).status_code == 200
    admin = login_as("admin", email="admin@example.com")
    response = client.delete(f"/api/events/{event_id}", headers=admin)
    assert response.status_code == 409
    assert client.get(MY_BOOKINGS, headers=owner).json()[0]["id"] == booking_id


def test_concurrent_bookings_cannot_oversell(client, booking_case, db_session, login_as):
    event_id, first_owner = booking_case
    second_owner = login_as(email="other@example.com")
    start = Barrier(2, timeout=5)

    def request(headers):
        start.wait()
        return book(client, event_id, headers, tickets=3).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(request, [first_owner, second_owner])) == [201, 409]
    assert seats_left(db_session, event_id) == 1


def test_concurrent_cancellations_cannot_restore_twice(client, booking_case, db_session):
    event_id, owner = booking_case
    booking_id = book(client, event_id, owner).json()["id"]
    start = Barrier(2, timeout=5)

    def request():
        start.wait()
        return cancel(client, booking_id, owner).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(request)
        second = pool.submit(request)
        assert sorted([first.result(), second.result()]) == [200, 409]
    assert seats_left(db_session, event_id) == 4
