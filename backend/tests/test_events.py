from datetime import timedelta

import pytest

from database import utc_now

EVENTS = "/api/events"


@pytest.fixture
def event_payload():
    return {
        "event_code": "INDIE-01",
        "name": "Indie Music Festival",
        "venue": "HITEX, Hyderabad",
        "category": "Music",
        "date_time": (utc_now() + timedelta(days=7)).isoformat() + "Z",
        "ticket_price": 799,
        "seats_available": 42,
    }


@pytest.mark.parametrize("method,path", [
    ("GET", EVENTS), ("GET", f"{EVENTS}/search"), ("POST", EVENTS),
    ("PUT", f"{EVENTS}/1"), ("DELETE", f"{EVENTS}/1"),
    ("POST", f"{EVENTS}/1/add-seats"),
])
def test_event_routes_require_authentication(client, method, path):
    assert client.request(method, path).status_code == 401


def test_guest_catalog_lists_and_searches_only_upcoming_events(client, seed_event):
    seed_event("FIRST", days=2)
    seed_event("PAST", days=-1)
    seed_event("SECOND", name="Tech Summit", category="Conference", days=4)

    response = client.get(f"{EVENTS}/catalog", params={"include_past": True})
    assert response.status_code == 200
    assert [event["event_code"] for event in response.json()] == ["FIRST", "SECOND"]
    filtered = client.get(f"{EVENTS}/catalog", params={"q": "tech", "category": "conference"})
    assert filtered.status_code == 200
    assert [event["event_code"] for event in filtered.json()] == ["SECOND"]


def test_regular_user_cannot_manage_events(client, login_as, event_payload):
    headers = login_as()
    assert client.post(EVENTS, json=event_payload, headers=headers).status_code == 403
    assert client.put(f"{EVENTS}/1", json=event_payload, headers=headers).status_code == 403
    assert client.delete(f"{EVENTS}/1", headers=headers).status_code == 403
    assert client.post(f"{EVENTS}/1/add-seats", json={"seats": 1}, headers=headers).status_code == 403


def test_admin_creates_updates_and_deletes_event(client, login_as, event_payload):
    headers = login_as("admin")
    created = client.post(EVENTS, json=event_payload, headers=headers)
    assert created.status_code == 201
    event_id = created.json()["id"]
    assert created.json()["event_code"] == event_payload["event_code"]

    path = f"{EVENTS}/{event_id}"
    updated = client.put(path, json={**event_payload, "name": "Indie Nights"}, headers=headers)
    assert updated.status_code == 200
    assert updated.json()["name"] == "Indie Nights"
    assert client.delete(path, headers=headers).status_code == 204
    assert client.get(EVENTS, headers=headers).json() == []


def test_duplicate_event_codes_are_rejected_on_create_and_update(
    client, login_as, event_payload, seed_event,
):
    headers = login_as("admin")
    seed_event(event_payload["event_code"])
    other_id = seed_event("INDIE-02")
    assert client.post(EVENTS, json=event_payload, headers=headers).status_code == 409
    updated = client.put(f"{EVENTS}/{other_id}", json=event_payload, headers=headers)
    assert updated.status_code == 409


def test_upcoming_events_are_sorted_and_past_events_are_excluded(client, login_as, seed_event):
    headers = login_as()
    seed_event("LATE", days=10)
    seed_event("PAST", days=-1)
    seed_event("EARLY", days=2)
    response = client.get(EVENTS, headers=headers)
    assert response.status_code == 200
    assert [event["event_code"] for event in response.json()] == ["EARLY", "LATE"]


def test_search_combines_text_category_date_and_price_filters(client, login_as, seed_event):
    headers = login_as()
    seed_event("MATCH")
    seed_event("PRICE", price=1200)
    seed_event("DATE", days=20)
    seed_event("CATEGORY", category="Conference")
    seed_event("VENUE", venue="Elsewhere")
    seed_event("NAME", name="Classical concert")
    params = {
        "name": "indie", "venue": "hyderabad", "category": "music",
        "date_from": (utc_now() + timedelta(days=1)).isoformat() + "Z",
        "date_to": (utc_now() + timedelta(days=10)).isoformat() + "Z",
        "min_price": 700, "max_price": 900,
    }
    response = client.get(f"{EVENTS}/search", params=params, headers=headers)
    assert response.status_code == 200
    assert [event["event_code"] for event in response.json()] == ["MATCH"]


@pytest.mark.parametrize("invalid_field", [
    {"name": " "}, {"ticket_price": -1}, {"ticket_price": "10.001"},
    {"seats_available": -1}, {"seats_available": 1.5},
])
def test_event_validation(client, login_as, event_payload, invalid_field):
    response = client.post(EVENTS, json={**event_payload, **invalid_field}, headers=login_as("admin"))
    assert response.status_code == 422


@pytest.mark.parametrize("seats,expected_status", [(5, 200), (0, 422), (-1, 422), (1.5, 422)])
def test_add_seats(client, login_as, seed_event, seats, expected_status):
    headers = login_as("admin")
    event_id = seed_event("INDIE-01")
    response = client.post(f"{EVENTS}/{event_id}/add-seats", json={"seats": seats}, headers=headers)
    assert response.status_code == expected_status
    events = client.get(EVENTS, headers=headers).json()
    assert events[0]["seats_available"] == (47 if expected_status == 200 else 42)
