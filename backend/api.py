from fastapi import Depends, FastAPI
from .auth import router
from .bookings import router as bookings_router
from .events import router as events_router
from .store import initialize


def create_app(path):
    initialize(path)
    app = FastAPI(title="Doorlist")
    app.state.path = path
    app.include_router(router)

    app.include_router(events_router)
    app.include_router(bookings_router)

    return app
