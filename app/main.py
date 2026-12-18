from fastapi import FastAPI

from app.routers import auth, dashboard, uploads

app = FastAPI(title="BizPulse", version="1.1")
app.include_router(auth.router)
app.include_router(uploads.router)
app.include_router(dashboard.router)


@app.get("/health")
def health():
    """Simple check that the app is running."""
    return {"status": "ok"}