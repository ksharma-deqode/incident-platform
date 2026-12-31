from fastapi import FastAPI

from app.routes.events import router as events_router
from app.routes.incidents import router as incidents_router
from app.routes.correlate import router as correlate_router
from app.routes.auth import router as auth_router
from app.routes.trends import router as trends_router

app = FastAPI(title="Autonomous IT Operations API", version="0.1.0")

app.include_router(events_router)
app.include_router(incidents_router)
app.include_router(correlate_router)
app.include_router(auth_router)
app.include_router(trends_router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}