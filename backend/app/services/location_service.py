"""Genuine map/location integration (OpenStreetMap Nominatim/Overpass & optional Google Maps)."""

import math
from typing import Any

import httpx

from app.core.config import settings
from app.core.exceptions import ExternalProviderError, ValidationDomainError


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance between two WGS84 coordinates in kilometers."""
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return round(radius_km * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def build_directions_links(
    *,
    dest_lat: float,
    dest_lon: float,
    origin_lat: float | None = None,
    origin_lon: float | None = None,
) -> tuple[str, str]:
    """Build real OpenStreetMap and Google Maps directions URLs."""
    if origin_lat is not None and origin_lon is not None:
        osm_url = (
            f"https://www.openstreetmap.org/directions?engine=fossgis_osrm_car"
            f"&route={origin_lat}%2C{origin_lon}%3B{dest_lat}%2C{dest_lon}"
        )
        gmaps_url = (
            f"https://www.google.com/maps/dir/?api=1"
            f"&origin={origin_lat},{origin_lon}&destination={dest_lat},{dest_lon}"
        )
    else:
        osm_url = f"https://www.openstreetmap.org/?mlat={dest_lat}&mlon={dest_lon}#map=16/{dest_lat}/{dest_lon}"
        gmaps_url = f"https://www.google.com/maps/dir/?api=1&destination={dest_lat},{dest_lon}"
    return osm_url, gmaps_url


async def geocode_location(query: str) -> tuple[float, float, str]:
    """Resolve a manual location string into coordinates via Google Maps or OSM Nominatim."""
    if not query.strip():
        raise ValidationDomainError("Location query cannot be empty.")

    if settings.LOCATION_PROVIDER == "google" and settings.GOOGLE_MAPS_API_KEY:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://maps.googleapis.com/maps/api/geocode/json",
                params={"address": query, "key": settings.GOOGLE_MAPS_API_KEY},
            )
        if resp.status_code != 200:
            raise ExternalProviderError("Google Geocoding service returned an error.")
        data = resp.json()
        results = data.get("results", [])
        if not results:
            raise ValidationDomainError(f"Could not geocode location '{query}'.")
        loc = results[0]["geometry"]["location"]
        return float(loc["lat"]), float(loc["lng"]), results[0].get("formatted_address", query)

    async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": settings.OSM_USER_AGENT}) as client:
        resp = await client.get(
            f"{settings.OSM_NOMINATIM_URL.rstrip('/')}/search",
            params={"q": query, "format": "jsonv2", "limit": 1},
        )
    if resp.status_code != 200:
        raise ExternalProviderError("OpenStreetMap Nominatim geocoding service returned an error.")
    items = resp.json()
    if not items:
        raise ValidationDomainError(f"Could not find location '{query}'.")
    first = items[0]
    return float(first["lat"]), float(first["lon"]), str(first.get("display_name", query))


async def search_external_medical_facilities(
    *,
    latitude: float,
    longitude: float,
    radius_km: float = 5.0,
    emergency_only: bool = False,
) -> tuple[list[dict[str, Any]], str, list[str]]:
    """Query genuine map providers (OSM Overpass or Google Places) without fabricating data."""
    warnings: list[str] = []
    radius_meters = int(min(max(radius_km, 0.5), 50.0) * 1000)

    if settings.LOCATION_PROVIDER == "google" and settings.GOOGLE_MAPS_API_KEY:
        try:
            params: dict[str, Any] = {
                "location": f"{latitude},{longitude}",
                "radius": radius_meters,
                "type": "hospital",
                "key": settings.GOOGLE_MAPS_API_KEY,
            }
            if emergency_only:
                params["keyword"] = "emergency"
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    "https://maps.googleapis.com/maps/api/place/nearbysearch/json",
                    params=params,
                )
            resp.raise_for_status()
            payload = resp.json()
            results = []
            for place in payload.get("results", [])[:20]:
                loc = place.get("geometry", {}).get("location", {})
                if "lat" not in loc or "lng" not in loc:
                    continue
                plat, plon = float(loc["lat"]), float(loc["lng"])
                results.append(
                    {
                        "external_id": str(place.get("place_id", "")),
                        "name": place.get("name", "Unnamed Facility"),
                        "provider": "google_maps",
                        "category": "emergency_hospital" if emergency_only else "hospital",
                        "address": place.get("vicinity"),
                        "latitude": plat,
                        "longitude": plon,
                        "distance_km": haversine_km(latitude, longitude, plat, plon),
                        "phone": None,
                        "opening_hours_raw": None,
                        "emergency_tag": "emergency" if emergency_only else None,
                    }
                )
            results.sort(key=lambda r: r["distance_km"] or 0.0)
            return results, "google_maps", warnings
        except Exception:
            warnings.append("Google Places lookup failed; returning registered hospital data only.")
            return [], "google_maps", warnings

    amenity_filter = '["amenity"="hospital"]["emergency"="yes"]' if emergency_only else '["amenity"~"hospital|clinic"]'
    overpass_query = (
        f"[out:json][timeout:10];"
        f"(node{amenity_filter}(around:{radius_meters},{latitude},{longitude});"
        f"way{amenity_filter}(around:{radius_meters},{latitude},{longitude}););"
        f"out center 25;"
    )
    try:
        async with httpx.AsyncClient(timeout=12.0, headers={"User-Agent": settings.OSM_USER_AGENT}) as client:
            resp = await client.post(settings.OSM_OVERPASS_URL, data={"data": overpass_query})
        resp.raise_for_status()
        elements = resp.json().get("elements", [])
        results = []
        for elem in elements:
            tags = elem.get("tags", {})
            name = tags.get("name")
            if not name:
                continue
            lat = elem.get("lat") or elem.get("center", {}).get("lat")
            lon = elem.get("lon") or elem.get("center", {}).get("lon")
            if lat is None or lon is None:
                continue
            plat, plon = float(lat), float(lon)
            address_parts = [
                tags.get("addr:housenumber"),
                tags.get("addr:street"),
                tags.get("addr:city"),
                tags.get("addr:postcode"),
            ]
            address = ", ".join(part for part in address_parts if part) or tags.get("addr:full")
            results.append(
                {
                    "external_id": f"osm:{elem.get('type')}:{elem.get('id')}",
                    "name": name,
                    "provider": "openstreetmap_overpass",
                    "category": tags.get("amenity", "hospital"),
                    "address": address,
                    "latitude": plat,
                    "longitude": plon,
                    "distance_km": haversine_km(latitude, longitude, plat, plon),
                    "phone": tags.get("phone") or tags.get("contact:phone"),
                    "opening_hours_raw": tags.get("opening_hours"),
                    "emergency_tag": tags.get("emergency"),
                }
            )
        results.sort(key=lambda r: r["distance_km"] or 0.0)
        return results, "openstreetmap_overpass", warnings
    except Exception:
        warnings.append("OpenStreetMap Overpass lookup unavailable; returning verified registered facilities only.")
        return [], "openstreetmap_overpass", warnings
