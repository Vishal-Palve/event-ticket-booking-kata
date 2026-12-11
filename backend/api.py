from fastapi import Depends, FastAPI
from .auth import current_user, router
from .store import initialize


def create_app(path):
    initialize(path)
    app = FastAPI(title="Doorlist")
    app.state.path = path
    app.include_router(router)

    @app.get("/api/events")
    def events(user=Depends(current_user)):
        return []

    return app
