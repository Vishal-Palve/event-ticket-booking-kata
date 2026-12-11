import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .store import connection, now

router = APIRouter(prefix="/api/auth")


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=256)

    @field_validator("email")
    @classmethod
    def email_address(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Enter a valid email address")
        return value


def derive(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt),
                          n=2**15, r=8, p=1, maxmem=64*1024**2).hex()


def token_digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


@router.post("/register", status_code=201)
def register(data: Credentials, request: Request):
    salt = secrets.token_hex(16)
    encoded = salt + "." + derive(data.password, salt)
    try:
        with connection(request.app.state.path, write=True) as db:
            db.execute("INSERT INTO users(email,password) VALUES (?,?)", (data.email, encoded))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Email is already registered")
    return {"email": data.email}


@router.post("/login")
def login(data: Credentials, request: Request):
    with connection(request.app.state.path) as db:
        user = db.execute("SELECT * FROM users WHERE email=?", (data.email,)).fetchone()
    salt, expected = user["password"].split(".") if user else ("00"*16, "")
    if not hmac.compare_digest(derive(data.password, salt), expected):
        raise HTTPException(401, "Incorrect email or password")
    token = secrets.token_urlsafe(32)
    expiry = datetime.now(UTC) + timedelta(hours=12)
    with connection(request.app.state.path, write=True) as db:
        db.execute("DELETE FROM sessions WHERE expires<=?", (now(),))
        db.execute("INSERT INTO sessions VALUES (?,?,?)",
                   (token_digest(token), user["id"], expiry.isoformat()))
    return {"token": token, "role": user["role"], "email": user["email"]}


def current_user(request: Request, authorization: str = Header("")):
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() == "bearer" and token:
        with connection(request.app.state.path) as db:
            user = db.execute("""SELECT users.id, email, role FROM sessions JOIN users
                ON users.id=sessions.user_id WHERE digest=? AND expires>?""",
                (token_digest(token), now())).fetchone()
            if user:
                return dict(user)
    raise HTTPException(401, "Sign in to continue")
