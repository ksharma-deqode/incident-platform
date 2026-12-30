"""FastAPI app for the Autonomous IT Operations system.

Stage 2: receives alerts and shows incidents through an API with login.
"""
from fastapi import FastAPI

app = FastAPI(
    title="Autonomous IT Operations API",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict:
    """Liveness check. Returns ok when the app is running."""
    return {"status": "ok"}