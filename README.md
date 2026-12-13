# Evently

Evently is an event ticket booking system. Users can create an account, search upcoming events, reserve tickets, and cancel a reservation before the event starts. Admins can create, edit, and delete events and add seats.

## Stack and architecture

React, Vite, React Router, Tailwind CSS, and Lucide run the frontend. The frontend uses Fetch to call a FastAPI backend on Python 3.12. Pydantic validates API inputs, SQLAlchemy persists data in SQLite, and Pytest exercises the API using an isolated temporary database.

FastAPI routers handle authentication, events, and bookings. Passwords are hashed with Argon2. Login issues a one-hour JWT. The backend checks the user's current role for admin operations and revokes the current token on sign-out.

## Run locally on Windows

Use Python 3.12 and Node.js 20.19+ or 22.12+. The project was verified using Python 3.12.6 and Node 24.

From the project root in PowerShell:

```powershell
Copy-Item .env.example .env
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade "pip>=26.3.1"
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

## Free demo hosting

Deploy the frontend to Vercel Hobby and the API to a Render Free web service. The hosted demo uses a separate SQLite file. Use demo accounts and bookings only.

**Render web service**

| Setting | Value |
| --- | --- |
| Branch | `main` |
| Root directory | `backend` |
| Runtime and instance | Python 3.12 on Free |
| Build command | `python -m pip install --upgrade "pip>=26.3.1" && python -m pip install -r requirements.txt` |
| Start command | `python deploy.py` |
| Health check path | `/api/health` |

Set these variables in Render. Use the exact HTTPS Vercel production origin without a trailing slash. Render supplies `PORT`.

| Variable | Value |
| --- | --- |
| `PYTHON_VERSION` | `3.12.16` |
| `EVENTLY_DATABASE_URL` | `sqlite:////tmp/evently.sqlite3` |
| `EVENTLY_FRONTEND_ORIGIN` | Your Vercel production origin, such as `https://your-evently.vercel.app` |
| `EVENTLY_JWT_SECRET` | An independently generated random secret of at least 32 bytes |
| `EVENTLY_ADMIN_EMAIL` | A dedicated demo admin email |
| `EVENTLY_ADMIN_PASSWORD` | A strong random password of at least 16 characters |

**Vercel project**

Use `frontend` as the root directory, the Vite preset, `npm run build` as the build command, and `dist` as the output directory. Set the production `VITE_API_URL` to the Render HTTPS service URL followed by `/api`, then deploy. The SPA rewrite serves client-side routes after a refresh. Set the actual Vercel production origin on Render once both URLs are assigned. Store the JWT secret and admin password only on the backend.

**Free-tier behavior**

Render Free spins down after about 15 minutes of inactivity. The frontend waits for the API to respond and retries readiness checks for up to 90 seconds. Booking and other writes are sent once per submission. [Render Free limits](https://render.com/docs/free)

Render's ephemeral filesystem can lose accounts, bookings, admin edits, and revocations on spin-down, restart, or deploy. Startup creates missing tables and seeds the configured admin and sample events. Each backend process uses a fresh signing key so sessions from before a reset cannot authenticate against reused account IDs. Sign in again after a restart and register again if the database was reset.

Vercel Hobby is for personal, non-commercial use and has usage limits. [Vercel Hobby plan](https://vercel.com/docs/plans/hobby)

## API

| Methods and paths | Access | Purpose |
| --- | --- | --- |
| `POST /api/auth/register`, `POST /api/auth/login` | Public | Create a regular account or obtain a token. |
| `POST /api/auth/logout` | Signed in | Revoke the bearer token used by the current session. |
| `GET /api/events/catalog` | Public | Browse and filter upcoming events before signing in. |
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

The latest run recorded 59 passed and 0 failed, with 94% overall statement coverage across the measured files, including tests. Application modules alone had 89% statement coverage, including the seed script.

The Vite production build passed in both the project and a clean install. Chrome checks covered account switching, booking and cancellation, admin actions, responsive layouts, and recovery after restarting the API.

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
- Sign-out requires the API to acknowledge revocation. If the API is unavailable, the browser shows an error and lets the user retry. Tokens issued before the revocation update require a new sign-in.
- The project uses a single SQLite database and SQLAlchemy schema creation. The free deployment is a disposable demo.

## My AI Usage

I used OpenAI Codex as my coding assistant. I supplied the project specification and UI references, directed the design revisions, and reviewed proposed Git commits before approving them.

Codex helped scaffold the React and FastAPI apps, write Pytest cases, implement the APIs and user interface, and verify the workflows in Chrome. For the six-ticket rule, Codex wrote and ran failing tests for repeated and concurrent bookings and reproduced the SQLite overflow. After I approved the test commit, Codex implemented the limit and overflow guard, then reran the full suite and production build.

AI sped up implementation and helped surface edge cases. The test-first workflow made the effect of each change easier to judge. For example, the failing concurrency test showed that two requests could both succeed above the allowance. The passing test after the fix gave me a concrete way to verify that the database enforces the limit under concurrent requests.
