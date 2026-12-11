from datetime import UTC
from decimal import Decimal

from fastapi import APIRouter, HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import joinedload

from auth import CurrentUser, Database
from database import utc_now
from models import Booking, Event
from schemas import BookingRequest, BookingResponse, EventResponse

router = APIRouter(prefix="/api", tags=["bookings"])


def booking_response(booking):
    return BookingResponse(
        id=booking.id,
        event=EventResponse.from_event(booking.event),
        ticket_count=booking.ticket_count,
        total_price=Decimal(booking.total_price).scaleb(-2),
        booked_at=booking.booked_at.replace(tzinfo=UTC),
        status=booking.status,
    )


@router.post("/events/{event_id}/book", response_model=BookingResponse, status_code=201)
def book_event(event_id: int, data: BookingRequest, db: Database, user: CurrentUser):
    now = utc_now()
    # Make availability checks and seat reduction one database operation.
    event = db.scalar(
        update(Event)
        .where(Event.id == event_id, Event.date_time > now, Event.seats_available >= data.tickets)
        .values(seats_available=Event.seats_available - data.tickets)
        .returning(Event)
    )
    if event is None:
        event = db.get(Event, event_id)
        if event is None:
            raise HTTPException(404, "Event not found")
        if event.date_time <= now:
            raise HTTPException(409, "This event has already started")
        raise HTTPException(409, "Not enough seats are available")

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
def cancel_booking(booking_id: int, db: Database, user: CurrentUser):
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
