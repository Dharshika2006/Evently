from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import Path
from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field, StringConstraints

SQLITE_MAX_INTEGER = 2**63 - 1
DatabaseId = Annotated[int, Path(ge=1, le=SQLITE_MAX_INTEGER)]


class LoginRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class RegisterRequest(LoginRequest):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    password: Annotated[str, StringConstraints(min_length=8, max_length=128)]


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: Literal["user", "admin"]


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserResponse


Price = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
SeatCount = Annotated[int, Field(strict=True, ge=0, le=2_147_483_647)]


class EventInput(BaseModel):
    event_code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=140)]
    venue: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)]
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
    date_time: AwareDatetime
    ticket_price: Price
    seats_available: SeatCount

    def database_values(self):
        return self.model_dump() | {
            "date_time": self.date_time.astimezone(UTC).replace(tzinfo=None),
            "ticket_price": int(self.ticket_price * 100),
        }


class EventResponse(BaseModel):
    id: int
    event_code: str
    name: str
    venue: str
    category: str
    date_time: datetime
    ticket_price: Decimal
    seats_available: int

    @classmethod
    def from_event(cls, event):
        return cls(
            id=event.id, event_code=event.event_code, name=event.name,
            venue=event.venue, category=event.category,
            date_time=event.date_time.replace(tzinfo=UTC),
            ticket_price=Decimal(event.ticket_price).scaleb(-2),
            seats_available=event.seats_available,
        )


class AddSeatsRequest(BaseModel):
    seats: Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)]


TICKET_LIMIT = 6


class BookingRequest(BaseModel):
    tickets: Annotated[int, Field(strict=True, gt=0, le=TICKET_LIMIT)]


class BookingAvailability(BaseModel):
    seats_available: int
    tickets_remaining: int
    ticket_limit: int = TICKET_LIMIT


class BookingResponse(BaseModel):
    id: int
    event: EventResponse
    ticket_count: int
    total_price: Decimal
    booked_at: datetime
    status: Literal["confirmed", "cancelled"]
