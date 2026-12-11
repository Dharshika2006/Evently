import os
from datetime import timedelta

from sqlalchemy import select

from auth import password_hasher
from database import Base, SessionLocal, engine, utc_now
from models import Event, User

EVENTS = [
    ("INDIE-LIVE", "Indie Music Festival", "HITEX, Hyderabad", "Music", 4, 799, 42),
    ("TECH-SUMMIT", "Tech Innovators Summit", "T-Hub, Hyderabad", "Conference", 6, 499, 85),
    ("COMEDY-NIGHT", "The Comedy Night", "Lamakaan, Hyderabad", "Entertainment", 8, 599, 12),
    ("CITY-DERBY", "Hyderabad City Derby", "Gachibowli Stadium, Hyderabad", "Sports", 12, 649, 70),
    ("STAGE-LIGHTS", "Under the Stage Lights", "Ravindra Bharathi, Hyderabad", "Theatre", 16, 899, 35),
    ("ACOUSTIC-LIVE", "Acoustic Evenings", "Shilpakala Vedika, Hyderabad", "Music", 20, 1199, 54),
    ("DESIGN-FORUM", "Deccan Design Forum", "HICC, Hyderabad", "Conference", 24, 749, 66),
    ("NIGHT-RUN", "Necklace Road Night Run", "People's Plaza, Hyderabad", "Sports", 29, 399, 90),
]


def seed():
    email = os.getenv("EVENTLY_ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("EVENTLY_ADMIN_PASSWORD", "")
    if not email or not 8 <= len(password) <= 128:
        raise SystemExit("Set EVENTLY_ADMIN_EMAIL and an 8–128 character EVENTLY_ADMIN_PASSWORD.")

    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        admin = db.scalar(select(User).where(User.email == email))
        if admin is None:
            db.add(User(
                name="Evently Admin", email=email, role="admin",
                password_hash=password_hasher.hash(password),
            ))
        elif admin.role != "admin":
            raise SystemExit("That email already belongs to a regular user. Choose a different admin email.")

        start = utc_now().replace(hour=13, minute=30, second=0, microsecond=0)
        existing_codes = set(db.scalars(select(Event.event_code)))
        for code, name, venue, category, days, price, seats in EVENTS:
            if code not in existing_codes:
                db.add(Event(
                    event_code=code, name=name, venue=venue, category=category,
                    date_time=start + timedelta(days=days),
                    ticket_price=price * 100, seats_available=seats,
                ))
    print("Evently seed complete.")


if __name__ == "__main__":
    seed()
