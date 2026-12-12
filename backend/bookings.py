from datetime import UTC
from decimal import Decimal

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import joinedload

from auth import CurrentUser, Database
from database import utc_now
from models import Booking, Event
from schemas import (
    SQLITE_MAX_INTEGER, TICKET_LIMIT, BookingAvailability, BookingRequest, BookingResponse, DatabaseId, EventResponse,
)

router = APIRouter(prefix="/api", tags=["bookings"])


def confirmed_ticket_count(user_id: int, event_id: int):
    return select(func.coalesce(func.sum(Booking.ticket_count), 0)).where(
        Booking.user_id == user_id,
        Booking.event_id == event_id,
        Booking.status == "confirmed",
    ).scalar_subquery()


def booking_response(booking):
    return BookingResponse(
        id=booking.id,
        event=EventResponse.from_event(booking.event),
        ticket_count=booking.ticket_count,
        total_price=Decimal(booking.total_price).scaleb(-2),
        booked_at=booking.booked_at.replace(tzinfo=UTC),
        status=booking.status,
    )


@router.get("/events/{event_id}/booking-availability", response_model=BookingAvailability)
def booking_availability(event_id: DatabaseId, db: Database, user: CurrentUser):
    result = db.execute(
        select(Event.seats_available, Event.date_time, confirmed_ticket_count(user.id, event_id))
        .where(Event.id == event_id)
    ).one_or_none()
    if result is None:
        raise HTTPException(404, "Event not found")
    seats, starts_at, confirmed = result
    return BookingAvailability(
        seats_available=seats if starts_at > utc_now() else 0,
        tickets_remaining=max(0, TICKET_LIMIT - confirmed),
    )


@router.post("/events/{event_id}/book", response_model=BookingResponse, status_code=201)
def book_event(event_id: DatabaseId, data: BookingRequest, db: Database, user: CurrentUser):
    now = utc_now()
    confirmed = confirmed_ticket_count(user.id, event_id)
    max_unit_price = SQLITE_MAX_INTEGER // data.tickets
    # SQLite serializes writers. Check seats and the user's allowance in the seat update.
    event = db.scalar(
        update(Event)
        .where(
            Event.id == event_id,
            Event.date_time > now,
            Event.seats_available >= data.tickets,
            confirmed <= TICKET_LIMIT - data.tickets,
            Event.ticket_price <= max_unit_price,
        )
        .values(seats_available=Event.seats_available - data.tickets)
        .returning(Event)
    )
    if event is None:
        event = db.get(Event, event_id)
        if event is None:
            raise HTTPException(404, "Event not found")
        if event.date_time <= now:
            raise HTTPException(409, "This event has already started")
        if event.seats_available < data.tickets:
            raise HTTPException(409, "Not enough seats are available")
        if event.ticket_price > max_unit_price:
            raise HTTPException(409, "The booking total is too large")
        raise HTTPException(409, f"You can book up to {TICKET_LIMIT} tickets per event")

    booking = Booking(
        user_id=user.id, event=event, ticket_count=data.tickets,
        total_price=event.ticket_price * data.tickets, booked_at=now,
    )
    db.add(booking)
    db.flush()
    result = booking_response(booking)
    db.commit()
    return result


@router.get("/bookings/me", response_model=list[BookingResponse])
def my_bookings(db: Database, user: CurrentUser):
    bookings = db.scalars(
        select(Booking)
        .options(joinedload(Booking.event))
        .where(Booking.user_id == user.id)
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
    )
    return [booking_response(booking) for booking in bookings]


@router.post("/bookings/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(booking_id: DatabaseId, db: Database, user: CurrentUser):
    owner_booking = (Booking.id == booking_id, Booking.user_id == user.id)
    booking = db.scalar(
        update(Booking)
        .where(*owner_booking, Booking.status == "confirmed", Booking.event.has(Event.date_time > utc_now()))
        .values(status="cancelled")
        .returning(Booking)
    )
    if booking is None:
        booking = db.scalar(select(Booking).where(*owner_booking))
        if booking is None:
            raise HTTPException(404, "Booking not found")
        if booking.status == "cancelled":
            raise HTTPException(409, "Booking has already been cancelled")
        raise HTTPException(409, "This event has already started")

    db.execute(
        update(Event)
        .where(Event.id == booking.event_id)
        .values(seats_available=Event.seats_available + booking.ticket_count)
    )
    result = booking_response(booking)
    db.commit()
    return result
