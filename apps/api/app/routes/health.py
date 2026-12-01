from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter(tags=["health"])


@router.api_route("/health/live", methods=["GET", "HEAD"])
async def liveness() -> dict[str, str]:
    return {"status": "ok"}


@router.api_route("/health/ready", methods=["GET", "HEAD"])
def readiness(request: Request):
    db = getattr(request.app.state, "db", None)
    if db is not None and not db.ping():
        return JSONResponse({"status": "unavailable"}, status_code=503)
    return {"status": "ready"}


# A worker that has not recorded its heartbeat for this long is reported as stale.
WORKER_STALE_SECONDS = 300


@router.api_route("/health/worker", methods=["GET", "HEAD"])
def worker_health(request: Request):
    """For uptime monitoring (Phase 6H): 200 while the background worker is alive, else 503.

    Only a status word is returned (no timestamps, counts or names). The worker refreshes its
    database heartbeat about once a minute; 5 minutes without one means it stopped or cannot
    reach the database.
    """
    db = getattr(request.app.state, "db", None)
    if db is None:
        return JSONResponse({"status": "unavailable"}, status_code=503)
    try:
        with db.jobs_transaction(timeout=3) as conn:  # answer quickly in an outage
            age = conn.execute("select app_private.worker_heartbeat_age() as age").fetchone()["age"]
    except Exception:  # noqa: BLE001 - any database problem means "cannot confirm"
        return JSONResponse({"status": "unavailable"}, status_code=503)
    if age is None or age > WORKER_STALE_SECONDS:
        return JSONResponse({"status": "stale"}, status_code=503)
    return {"status": "ok"}
