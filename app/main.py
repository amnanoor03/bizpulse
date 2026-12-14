from fastapi import FastAPI

from app.routers import auth

app = FastAPI(title="BizPulse", version="1.1")
app.include_router(auth.router)


@app.get("/health")
def health():
    """Simple check that the app is running."""
    return {"status": "ok"}