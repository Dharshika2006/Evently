import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import models  # Register model metadata.
from database import Base, engine


def create_app(database_engine=engine):
    app = FastAPI(title="Evently API")
    Base.metadata.create_all(database_engine)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[os.getenv("EVENTLY_FRONTEND_ORIGIN", "http://localhost:5173")],
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    return app
