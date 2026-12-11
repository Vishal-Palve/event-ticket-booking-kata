from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from .auth import current_user
from .events import PositiveCount, event_row
from .store import connection, now

router = APIRouter(prefix="/api")
BOOKING_VIEW = """SELECT b.*, e.name, e.venue, e.code, e.starts_at
                  FROM bookings b JOIN events e ON e.id=b.event_id"""


class Order(BaseModel):
    tickets: PositiveCount


def booking_row(db, booking_id):
    row = db.execute(BOOKING_VIEW + " WHERE b.id=?", (booking_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Booking not found")
    return dict(row)


def require_upcoming(starts_at, timestamp):
    if starts_at <= timestamp:
        raise HTTPException(409, "This event has already started")


@router.post("/events/{event_id}/book", status_code=201)
def book(event_id: int, data: Order, request: Request, user=Depends(current_user)):
    with connection(request.app.state.path, write=True) as db:
        event = event_row(db, event_id)
        booked_at = now()
        require_upcoming(event["starts_at"], booked_at)
        if data.tickets > event["seats"]:
            raise HTTPException(409, "Insufficient seats available")
        db.execute("UPDATE events SET seats=seats-? WHERE id=?", (data.tickets, event_id))
        booking_id = db.execute("""INSERT INTO bookings
            (user_id,event_id,tickets,total_paise,booked_at,status)
            VALUES (?,?,?,?,?,'confirmed')""", (user["id"], event_id, data.tickets,
            data.tickets * event["price_paise"], booked_at)).lastrowid
        return booking_row(db, booking_id)


@router.get("/bookings/me")
def mine(request: Request, user=Depends(current_user)):
    with connection(request.app.state.path) as db:
        return [dict(row) for row in db.execute(
            BOOKING_VIEW + " WHERE user_id=? ORDER BY b.id DESC", (user["id"],))]


@router.post("/bookings/{booking_id}/cancel")
def cancel(booking_id: int, request: Request, user=Depends(current_user)):
    with connection(request.app.state.path, write=True) as db:
        booking = booking_row(db, booking_id)
        if booking["user_id"] != user["id"]:
            raise HTTPException(403, "Only the booking owner can cancel")
        if booking["status"] == "cancelled":
            raise HTTPException(409, "Booking already cancelled")
        require_upcoming(booking["starts_at"], now())
        db.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (booking_id,))
        db.execute("UPDATE events SET seats=seats+? WHERE id=?",
                   (booking["tickets"], booking["event_id"]))
        return booking_row(db, booking_id)
