# Doorlist

Doorlist is an event ticket desk for guests and organisers. Guests can search upcoming events, reserve multiple seats and cancel before the doors open. Organisers maintain the catalogue and release additional seats. The included demo features four fictional events in Pune.

![Doorlist event catalogue with search filters and four illustrated event cards](docs/events.png)

## Run locally

Use Python 3.12. Open a terminal in the repository root. To restore a downloaded bundle, start with `git clone Ayush-Chorghe.bundle doorlist` and `cd doorlist`.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m backend.manage demo
python -m uvicorn backend.main:app --reload
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1`. Open **http://127.0.0.1:8000/** for the React application. FastAPI serves the frontend and API from the same origin. The demo command is optional and idempotent. It seeds events relative to the first run. Set the environment variable `DOORLIST_DB` to choose the SQLite file location. The default is `doorlist.sqlite` in the working directory.

Select **Create account**, register an email and password, and book an event. To try organiser controls, register a separate account and run the following locally against the same database. Sign in again to refresh the role displayed by the browser.

```sh
python -m backend.manage promote organiser@example.org
```

![A confirmed two-ticket booking with its total and cancellation control](docs/bookings.png)

## API

Interactive documentation with payload schemas is at **http://127.0.0.1:8000/docs**. Registration and login accept an email and password. Send the token from login as `Authorization: Bearer <token>` for every other route.

| Method | Path | Who | Request or effect |
|---|---|---|---|
| POST | /api/auth/register | Public | Create a guest account |
| POST | /api/auth/login | Public | Return token, role and email |
| GET | /api/events | Signed-in | Upcoming events in chronological order |
| GET | /api/events/search | Signed-in | Combine name, venue, category, date_from, date_to, min_price and max_price |
| POST | /api/events | Admin | Create event with opening seat inventory |
| PUT | /api/events/{id} | Admin | Replace event details. Omit seats to preserve current availability |
| DELETE | /api/events/{id} | Admin | Delete an event without booking history |
| POST | /api/events/{id}/add-seats | Admin | Add inventory with `{"seats": 50}` |
| POST | /api/events/{id}/book | Signed-in | Reserve seats with `{"tickets": 2}` |
| GET | /api/bookings/me | Signed-in | View own confirmed and cancelled bookings |
| POST | /api/bookings/{id}/cancel | Booking owner | Cancel and return seats once |

Example event payload:

```json
{"code":"LIVE-27","name":"After Hours","venue":"Pune Hall","category":"Concert","starts_at":"2027-10-11T19:00:00+05:30","price_paise":65000,"seats":48}
```

Dates require a timezone. The API normalises them to UTC. The browser displays times in the visitor's local timezone. Date bounds are inclusive and search always excludes started events. Name and venue use case-insensitive substring matching. Category and event code use case-insensitive equality. Price filters use integer paise, so `min_price=5000` means ₹50. The UI accepts rupees.

## Design decisions

- **Inventory consistency.** Each booking or cancellation acquires a SQLite write transaction before reading inventory or checking time. Seat changes and booking changes commit together. A competing buyer sees the committed balance. This trades parallel writes for simple, verifiable consistency in a single-instance kata.
- **History.** The booking row stores its owner, event, timestamp, quantity, status and purchase total in integer paise. Event price updates leave the stored total intact. Deleting an event that has ever been booked returns HTTP 409 to retain the guest's history. Event name, venue and start time in a booking reflect the current event details.
- **Authentication.** Passwords use salted scrypt. Random bearer tokens expire after 12 hours. SQLite stores their SHA-256 digests. The SPA keeps the token in session storage and clears it on sign-out. A previously copied token remains valid until expiry. Admin promotion requires local database access.
- **UI.** The JSX source is in `frontend/app.jsx`. React and React DOM 18.3.1 and Tailwind CSS 2.2.19 are distributed with their licences under `frontend/vendor/`. Layout utilities, custom CSS, and original CSS poster illustrations work offline after installation. The generated `app.js` is committed so starting the app needs no Node toolchain. To rebuild after changing JSX, run `npm install --no-save --package-lock=false @babel/standalone@7.26.4` from the root, then `node scripts/build-ui.cjs`.

## Tests and TDD

```sh
python -m pip install -r requirements-dev.txt
python -m coverage run --source=backend -m unittest discover -v
python -m coverage report -m
python -m playwright install chromium
python scripts/browser_check.py
```

On a Linux machine missing browser system dependencies use `python -m playwright install --with-deps chromium`. To select an existing browser set `CHROMIUM_PATH` to its executable. The browser journey starts its own server and temporary on-disk database. Add `--capture` to regenerate the two README screenshots. GitHub Actions runs the API and browser suites on pushes and pull requests.

[Recorded test output and backend statement coverage](docs/test-report.txt). Coverage is measured during the API suite. The operator CLI and static app entry point are exercised separately by the browser journey.

Read `git log --reverse --oneline` to follow the tests for authentication, events and booking rules before their implementations. Cases include last-seat competition, competing cancellations, stale inventory, purchase-time prices, authorisation and rejected mutations. The browser check began as a failing guest journey. It was later extended to cover administrator controls and mobile layout.

## My AI Usage

OpenAI Codex in ChatGPT Work Mode was used in one assessment conversation. The assistant selected the stack, wrote the failing API specifications, implemented the backend and React UI, created the illustrations in CSS, ran the tests, captured screenshots, drafted this README and prepared the Git bundle. The commit author and AI trailers reflect that contribution. The candidate supplied the assessment brief. Independent candidate implementation or review is not claimed.

AI made it practical to test failure paths alongside the happy path, particularly two simultaneous requests for the final seat and two attempts to cancel the same booking. Execution exposed mistakes that a plausible-looking implementation could hide. The first browser run found an unusable system Chromium launcher. After selecting a working Chromium binary, Playwright found an ambiguous tickets selector. Making the selector exact let the browser verify the real two-ticket flow.

For interview review, trace a booking through the React dialog, the authenticated route and the SQLite transaction. Try editing the ticket price after purchase, then inspect the booking and cancel it. The test report records the outcome of the runs performed during development. The conversation is under [prompts/](prompts/).

**Assessment history status.** The text in that folder is a manually copied working record. The exact session export or a public share link is still needed to verify completeness before submission.
