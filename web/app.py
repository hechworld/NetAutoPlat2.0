from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from .ui import STATIC_HTML

app = FastAPI(title="NetAutoPlat")

@app.get("/", response_class=HTMLResponse)
def index():
    return STATIC_HTML