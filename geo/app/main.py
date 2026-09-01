"""FastAPI application for geo operations (distance, future: matching)."""
import httpx
from fastapi import FastAPI

from .haversine import distance_meters
from .schemas import DistanceRequest, DistanceResult

app = FastAPI(
    title="Rider Geo Service",
    version="0.1.0",
    description="Location/distance helpers used by the Rider App backend.",
)

OSRM_BASE = "https://router.project-osrm.org"
OSRM_TIMEOUT = 10.0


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