import sqlite3
from datetime import UTC
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints

from .auth import current_user
from .store import connection, now

router = APIRouter(prefix="/api/events", dependencies=[Depends(current_user)])
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Code = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True,
                                       pattern=r"^[a-zA-Z0-9_-]{1,32}$")]
Count = Annotated[int, Field(strict=True, ge=0, le=1000000)]
PositiveCount = Annotated[int, Field(strict=True, ge=1, le=1000000)]


class EventDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    name: Label
    venue: Label
    category: Label
    starts_at: AwareDatetime
    price_paise: int = Field(strict=True, ge=0, le=1000000000)


class NewEvent(EventDetails):
    seats: Count


class UpdateEvent(EventDetails):
    seats: Count | None = None


class Seats(BaseModel):
    seats: PositiveCount


def admin(user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Administrator access required")


def event_row(db, event_id):
    row = db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Event not found")
    return dict(row)


def save_event(request, data, event_id=None):
    values = data.model_dump(exclude_none=True)
    values["starts_at"] = data.starts_at.astimezone(UTC).isoformat()
    with connection(request.app.state.path, write=True) as db:
        try:
            if event_id is None:
                event_id = db.execute("""INSERT INTO events
                    (code,name,venue,category,starts_at,price_paise,seats)
                    VALUES (:code,:name,:venue,:category,:starts_at,:price_paise,:seats)""",
                    values).lastrowid
            else:
                event_row(db, event_id)
                # Column names come exclusively from the validated model.
                assignments = ", ".join(f"{key}=:{key}" for key in values)
                db.execute(f"UPDATE events SET {assignments} WHERE id=:id",
                           {**values, "id":event_id})
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
                raise HTTPException(409, "Event code already exists")
            raise
        return event_row(db, event_id)


@router.post("", status_code=201, dependencies=[Depends(admin)])
def create(data: NewEvent, request: Request):
    return save_event(request, data)


@router.put("/{event_id}", dependencies=[Depends(admin)])
def update(event_id: int, data: UpdateEvent, request: Request):
    return save_event(request, data, event_id)


@router.get("")
@router.get("/search")
def search(request: Request, name: str = "", venue: str = "", category: str = "",
           date_from: AwareDatetime | None = None, date_to: AwareDatetime | None = None,
           min_price: int = Query(0, ge=0), max_price: int = Query(1000000000, ge=0)):
    if min_price > max_price or (date_from and date_to and date_from > date_to):
        raise HTTPException(422, "Range ends must follow range starts")
    with connection(request.app.state.path) as db:
        rows = db.execute("""SELECT * FROM events WHERE starts_at>? AND starts_at>=?
            AND starts_at<=? AND price_paise BETWEEN ? AND ?
            AND instr(lower(name),lower(?)) AND instr(lower(venue),lower(?))
            AND (?='' OR lower(category)=lower(?)) ORDER BY starts_at,id""",
            (now(), date_from.astimezone(UTC).isoformat() if date_from else "",
             date_to.astimezone(UTC).isoformat() if date_to else "Z",
             min_price, max_price, name, venue, category, category))
        return [dict(row) for row in rows]


@router.post("/{event_id}/add-seats", dependencies=[Depends(admin)])
def add_seats(event_id: int, data: Seats, request: Request):
    with connection(request.app.state.path, write=True) as db:
        event = event_row(db, event_id)
        if event["seats"] + data.seats > 1000000:
            raise HTTPException(422, "Seat limit exceeded")
        db.execute("UPDATE events SET seats=seats+? WHERE id=?", (data.seats, event_id))
        return event_row(db, event_id)


@router.delete("/{event_id}", status_code=204, dependencies=[Depends(admin)])
def delete(event_id: int, request: Request):
    with connection(request.app.state.path, write=True) as db:
        event_row(db, event_id)
        if db.execute("SELECT 1 FROM bookings WHERE event_id=? LIMIT 1", (event_id,)).fetchone():
            raise HTTPException(409, "Events with booking history cannot be deleted")
        db.execute("DELETE FROM events WHERE id=?", (event_id,))
    return Response(status_code=204)
