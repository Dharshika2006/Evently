from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import AwareDatetime
from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError

from auth import AdminUser, CurrentUser, Database, current_user
from database import utc_now
from models import Event
from schemas import AddSeatsRequest, DatabaseId, EventInput, EventResponse, Price

router = APIRouter(prefix="/api/events", tags=["events"])


def get_event(db, event_id):
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(404, "Event not found")
    return event


def save_event(db, event):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Event code already exists") from None
    db.refresh(event)
    return EventResponse.from_event(event)


def event_results(db, query):
    return [
        EventResponse.from_event(event)
        for event in db.scalars(query.order_by(Event.date_time, Event.id))
    ]


@router.get("", response_model=list[EventResponse])
def list_events(db: Database, user: CurrentUser, include_past: bool = False):
    query = select(Event)
    if include_past and user.role != "admin":
        raise HTTPException(403, "Administrator access required")
    if not include_past:
        query = query.where(Event.date_time > utc_now())
    return event_results(db, query)


@router.get("/search", response_model=list[EventResponse], dependencies=[Depends(current_user)])
@router.get("/catalog", response_model=list[EventResponse])
def search_events(
    db: Database, q: str = "", name: str = "", venue: str = "",
    category: str = "", date_from: AwareDatetime | None = None,
    date_to: AwareDatetime | None = None, min_price: Price | None = None,
    max_price: Price | None = None,
):
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(422, "Start date must precede end date")
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(422, "Minimum price must not exceed maximum price")

    query = select(Event).where(Event.date_time > utc_now())
    if q.strip():
        term = q.strip().lower()
        query = query.where(or_(
            func.lower(Event.name).contains(term, autoescape=True),
            func.lower(Event.venue).contains(term, autoescape=True),
        ))
    if name.strip():
        query = query.where(func.lower(Event.name).contains(name.strip().lower(), autoescape=True))
    if venue.strip():
        query = query.where(func.lower(Event.venue).contains(venue.strip().lower(), autoescape=True))
    if category.strip():
        query = query.where(func.lower(Event.category) == category.strip().lower())
    if date_from is not None:
        query = query.where(Event.date_time >= date_from.astimezone(UTC).replace(tzinfo=None))
    if date_to is not None:
        query = query.where(Event.date_time <= date_to.astimezone(UTC).replace(tzinfo=None))
    if min_price is not None:
        query = query.where(Event.ticket_price >= int(min_price * 100))
    if max_price is not None:
        query = query.where(Event.ticket_price <= int(max_price * 100))
    return event_results(db, query)


@router.post("", response_model=EventResponse, status_code=201)
def create_event(data: EventInput, db: Database, user: AdminUser):
    event = Event(**data.database_values())
    db.add(event)
    return save_event(db, event)


@router.put("/{event_id}", response_model=EventResponse)
def update_event(event_id: DatabaseId, data: EventInput, db: Database, user: AdminUser):
    event = get_event(db, event_id)
    for field, value in data.database_values().items():
        setattr(event, field, value)
    return save_event(db, event)


@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: DatabaseId, db: Database, user: AdminUser):
    event = get_event(db, event_id)
    db.delete(event)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Events with booking history cannot be deleted") from None
    return Response(status_code=204)


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_seats(event_id: DatabaseId, data: AddSeatsRequest, db: Database, user: AdminUser):
    event = db.scalar(
        update(Event)
        .where(Event.id == event_id)
        .values(seats_available=Event.seats_available + data.seats)
        .returning(Event)
    )
    if event is None:
        raise HTTPException(404, "Event not found")
    result = EventResponse.from_event(event)
    db.commit()
    return result
