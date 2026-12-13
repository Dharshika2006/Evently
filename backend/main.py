import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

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

    @app.get("/api/health", include_in_schema=False)
    def health():
        return {"status": "ok"}

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError):
        if request.url.path.startswith("/api/auth/"):
            # Authentication validation errors can otherwise include submitted credentials.
            return JSONResponse(status_code=422, content={
                "detail": [{"loc": ["body"], "msg": "Check the information you entered and try again.",
                            "type": "invalid_auth_input"}],
            })
        detail = [
            {
                "loc": item["loc"][:1] if item["type"] == "extra_forbidden" else item["loc"],
                "msg": "Invalid value" if item["type"] == "value_error" else item["msg"],
                "type": item["type"],
            }
            for item in error.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": detail})

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[os.getenv("EVENTLY_FRONTEND_ORIGIN", "http://localhost:5173")],
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    return app
