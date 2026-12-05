"""TradeLens backend entry point."""

from fastapi import FastAPI

app = FastAPI(
    title="TradeLens API",
    description="Backend service for the TradeLens stock analysis application.",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, str]:
    """Report that the service is running."""
    return {"status": "ok"}