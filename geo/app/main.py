"""FastAPI application for geo operations (distance, future: matching)."""
import httpx
import os
import secrets
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .haversine import distance_meters
from .schemas import DistanceRequest, DistanceResult

app = FastAPI(
    title="Rider Geo Service",
    version="0.1.0",
    description="Location/distance helpers used by the Rider App backend.",
)

OSRM_BASE = "https://router.project-osrm.org"
OSRM_TIMEOUT = httpx.Timeout(1.5, connect=0.5)
GEO_API_KEY = os.environ.get('GEO_API_KEY', '')
if os.environ.get('NODE_ENV') == 'production' and len(GEO_API_KEY) < 32:
    raise RuntimeError('GEO_API_KEY must be at least 32 characters in production')


@app.middleware('http')
async def require_service_key(request: Request, call_next):
    if request.url.path.startswith('/api/') and GEO_API_KEY:
        if not secrets.compare_digest(request.headers.get('x-geo-api-key', ''), GEO_API_KEY):
            return JSONResponse(status_code=401, content={'error': 'Service authentication required'})
    return await call_next(request)


def _osrm_route_km(origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float) -> float | None:
    """Try OSRM driving distance (km); return None on any failure."""
    url = (
        f"{OSRM_BASE}/route/v1/driving/"
        f"{origin_lon},{origin_lat};{dest_lon},{dest_lat}"
        "?overview=false&steps=false&alternatives=false"
    )
    try:
        with httpx.Client(timeout=OSRM_TIMEOUT) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return None
            data = resp.json()
            route = (data.get("routes") or [None])[0]
            if not route:
                return None
            # distance is in meters in OSRM responses
            return float(route["distance"]) / 1_000.0
    except Exception:
        return None


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "geo"}


@app.get("/api/v1/version")
def version() -> dict:
    return {"service": "geo", "version": "0.1.0"}


@app.post("/api/v1/distance")
def distance(request: DistanceRequest) -> dict:
    origin = request.origin
    dest = request.destination

    # Prefer OSRM road routing, fall back to haversine great-circle distance.
    osrm_km = _osrm_route_km(origin.lat, origin.lon, dest.lat, dest.lon)
    if osrm_km is not None and osrm_km > 0:
        meters = osrm_km * 1_000.0
        source = "osrm"
    else:
        meters = distance_meters(origin.lat, origin.lon, dest.lat, dest.lon)
        source = "haversine"

    return DistanceResult(meters=meters, source=source).to_response()
