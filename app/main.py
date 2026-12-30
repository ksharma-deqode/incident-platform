from fastapi import FastAPI

from app.routes.events import router as events_router

app = FastAPI(title="Autonomous IT Operations API", version="0.1.0")

app.include_router(events_router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}