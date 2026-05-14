"""FastAPI application entry point for the Guard Tour System."""

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

from app.errors import register_error_handlers
from app.routers import admin, guard, reports, scan, websocket

app = FastAPI(
    title="TagTour - Guard Tour System",
    description="Complete guard tour management with NFC scanning, GPS tracking, and real-time monitoring",
    version="1.0.0",
)

# Static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Register error handlers
register_error_handlers(app)

# Mount API routers
app.include_router(admin.router)
app.include_router(guard.router)
app.include_router(scan.router)
app.include_router(reports.router)
app.include_router(websocket.router)


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Serve the root dashboard selector."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    """Serve the admin dashboard."""
    return templates.TemplateResponse("admin.html", {"request": request})


@app.get("/client", response_class=HTMLResponse)
async def client_dashboard(request: Request, client_id: int | None = None):
    """Serve the client dashboard."""
    return templates.TemplateResponse("client.html", {"request": request, "client_id": client_id})
