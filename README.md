# Evently

Evently is an event ticket booking system. Users can create an account, search upcoming events, reserve tickets, and cancel a reservation before the event starts. Admins can create, edit, and delete events and add seats.

Each user can hold up to **six confirmed tickets per event**, even when booking across multiple orders. Cancelled tickets free up seats and restore the user's allowance. The booking dialog shows the remaining allowance and caps the quantity at the lower of that allowance and the available seats.

## Stack and architecture

React, Vite, React Router, Tailwind CSS, and Lucide run the frontend. The frontend uses Fetch to call a FastAPI backend on Python 3.12. Pydantic validates API inputs, SQLAlchemy persists data in SQLite, and Pytest exercises the API using an isolated temporary database.

FastAPI routers handle authentication, events, and bookings. Passwords are hashed with Argon2. Login issues a one-hour JWT, and the backend checks the current role in the database before admin operations.

## Run locally on Windows

Use Python 3.12 and Node.js 20.19+ or 22.12+. The project was verified using Python 3.12.6 and Node 24.

From the project root in PowerShell:

```powershell
Copy-Item .env.example .env
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Edit the root `.env`. Generate a random JWT secret with `.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"` and paste it into `EVENTLY_JWT_SECRET`. Set an admin email and password if you want to seed the admin account and sample events.

| Variable | Local configuration |
| --- | --- |
| `EVENTLY_JWT_SECRET` | At least 32 bytes. Required to issue and verify tokens. |
| `EVENTLY_DATABASE_URL` | Leave blank to use `backend/evently.sqlite3`. |
| `EVENTLY_ADMIN_EMAIL` | Email for the seeded administrator. |
| `EVENTLY_ADMIN_PASSWORD` | Password for the seeded administrator, 8–128 characters. |
| `EVENTLY_FRONTEND_ORIGIN` | Defaults to `http://localhost:5173`. Update it if the frontend runs on a different origin. |
| `VITE_API_URL` | Defaults to `http://localhost:8000/api`. |

Start the backend from the project root:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe seed.py # Optional. Set the admin email and password first.
..\.venv\Scripts\python.exe -m uvicorn main:create_app --factory --reload
```

The seed adds eight events with dates relative to the day it runs and creates the configured administrator. Rerunning it preserves existing events and passwords.

In a second PowerShell terminal, start the frontend from the project root:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open [Evently](http://localhost:5173). Sign in with the credentials you set to access Admin, or register to use the booking flow. Interactive API docs are available at [FastAPI Swagger UI](http://localhost:8000/docs).

## API

| Methods and paths | Access | Purpose |
| --- | --- | --- |
| `POST /api/auth/register`, `POST /api/auth/login` | Public | Create a regular account or obtain a token. |
| `GET /api/events`, `GET /api/events/search` | Signed in | List upcoming events or combine search filters. An admin can list past events with `include_past=true`. |
| `POST /api/events`, `PUT /api/events/{id}`, `DELETE /api/events/{id}` | Admin | Create, update, or delete an event. |
| `POST /api/events/{id}/add-seats` | Admin | Add seats with `{"seats": 5}`. |
| `GET /api/events/{id}/booking-availability` | Signed in | Get current seats, the ticket limit, and the caller's remaining allowance. |
| `POST /api/events/{id}/book` | Signed in | Book tickets with `{"tickets": 2}`. |
| `GET /api/bookings/me`, `POST /api/bookings/{id}/cancel` | Booking owner | List personal bookings or cancel an eligible booking. |

Send the JWT in the `Authorization: Bearer <token>` header. Search supports `q` for event name or venue, plus `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, and `max_price`. Date inputs use ISO 8601 timestamps with a timezone. API prices are in rupees with up to two decimal places.

## Tests and build

From the project root:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m pytest --cov=. --cov-report=term-missing --html=../test-report.html --self-contained-html
Set-Location ..\frontend
npm.cmd run build
```

The latest run recorded **54 passed and 0 failed**, with **94% overall statement coverage** across the measured files, including tests. Application modules alone had **88% statement coverage**. The suite covers cumulative ticket limits, cancellation and restored allowance, concurrent booking requests, and booking totals at SQLite's integer boundary. One existing Starlette test-client deprecation warning remains.

The Vite production build passed. Chrome checks covered registration, sign-in, filtering, booking limits, cancellation, admin actions, and responsive layouts.

[Open the generated Pytest report](test-report.html).

## Screenshots

![Explore Events with the warm palette and ticket-inspired cards](screenshots/explore.png)

- [Sign in](screenshots/sign-in.png)
- [Explore events](screenshots/explore.png) and [mobile view](screenshots/explore-mobile.png)
- [Booking dialog](screenshots/booking-dialog.png) and [quantity capped by remaining allowance](screenshots/booking-limit.png)
- [My bookings](screenshots/my-bookings.png)
- [Admin dashboard](screenshots/admin.png)

## Design decisions and limitations

- SQLite stores integer paise and UTC timestamps. Booking totals retain the price at the time of purchase. The API rejects a total beyond SQLite's integer range before changing seat availability.
- Conditional database updates enforce seat availability and the user's allowance within the booking transaction. Concurrent cancellations can restore seats only once.
- Events with any booking history return HTTP 409 on deletion. The foreign key preserves that history after cancellations.
- The browser stores the JWT in session storage. JavaScript running on the same origin can read it, so a cross-site scripting vulnerability could expose it.
- The project uses a single SQLite database and SQLAlchemy schema creation. Payments and production deployment are outside the assessment scope.

## My AI Usage

I used ChatGPT and OpenAI Codex to support the development of Evently. AI helped me with project planning, technology selection, exploring UI designs and understanding the assessment requirements.

During development, I guided the implementation of the frontend, backend APIs and test cases with AI assistance. I reviewed the code, tested the application locally, refined the user interface and used AI to help debug errors and handle edge cases such as concurrent bookings and booking-total overflow.

Using AI helped me save development time, improve code quality and gain a better understanding of test-driven development, particularly the Red-Green-Refactor approach.
