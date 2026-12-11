import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import models  # Register model metadata.
from auth import router as auth_router
from bookings import router as bookings_router
from database import Base, engine
from events import router as events_router


def create_app(database_engine=engine):
    app = FastAPI(title="Evently API")
    Base.metadata.create_all(database_engine)
    app.include_router(auth_router)
    app.include_router(events_router)
    app.include_router(bookings_router)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[os.getenv("EVENTLY_FRONTEND_ORIGIN", "http://localhost:5173")],
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    return app
