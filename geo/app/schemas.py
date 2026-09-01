from dataclasses import dataclass

from pydantic import BaseModel, Field


class Location(BaseModel):
    lat: float = Field(ge=-90.0, le=90.0, description="Latitude in decimal degrees")
    lon: float = Field(ge=-180.0, le=180.0, description="Longitude in decimal degrees")


class DistanceRequest(BaseModel):
    origin: Location
    destination: Location


@dataclass(frozen=True)
class DistanceResult:
    meters: float
    source: str = "haversine"

    def to_response(self) -> dict:
        return {
            "data": {
                "distance_meters": round(self.meters, 2),
                "distance_km": round(self.meters / 1_000.0, 2),
                "source": self.source,
            }
        }