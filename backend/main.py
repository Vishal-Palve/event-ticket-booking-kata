import os
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from .api import create_app

app = create_app(os.environ.get("DOORLIST_DB", "doorlist.sqlite"))
app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1]/"frontend", html=True), name="ui")
