"""Start the Render demo with a fresh signing key for this process."""

import os
from secrets import token_urlsafe
from urllib.parse import urlsplit

import uvicorn


def main():
    jwt_secret = os.environ.get("EVENTLY_JWT_SECRET", "")
    if len(jwt_secret.encode()) < 32:
        raise SystemExit("Set EVENTLY_JWT_SECRET to at least 32 random bytes.")
    if len(os.environ.get("EVENTLY_ADMIN_PASSWORD", "")) < 16:
        raise SystemExit("Set EVENTLY_ADMIN_PASSWORD to at least 16 characters.")

    origin = urlsplit(os.environ.get("EVENTLY_FRONTEND_ORIGIN", ""))
    if (origin.scheme != "https" or not origin.hostname or origin.username is not None
            or origin.geturl() != f"https://{origin.netloc}"):
        raise SystemExit("Set EVENTLY_FRONTEND_ORIGIN to the exact HTTPS frontend origin.")

    # A filesystem reset can reuse user IDs and erase revoked tokens.
    # Tokens from a previous process must never authenticate against that database.
    os.environ["EVENTLY_JWT_SECRET"] = f"{jwt_secret}.{token_urlsafe(32)}"

    from seed import seed

    seed()
    uvicorn.run("main:create_app", factory=True, host="0.0.0.0",
                port=int(os.getenv("PORT", "8000")), workers=1)


if __name__ == "__main__":
    main()
