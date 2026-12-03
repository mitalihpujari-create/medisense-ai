import { apiRequest } from './apiClient';
import type { Facility, FacilityType } from '@/types/api';

export interface DiscoverySearchParams {
  query?: string;
  latitude?: number;
  longitude?: number;
  type?: FacilityType | 'all';
  radiusKm?: number;
}

export interface DiscoverySearchResponse {
  center: { latitude: number; longitude: number; label: string };
  facilities: Facility[];
  provider: 'backend' | 'openstreetmap';
}

function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const R = 6371;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return Math.round(R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a)) * 10) / 10;
}

async function geocodeLocationOSM(
  query: string
): Promise<{ latitude: number; longitude: number; label: string }> {
  const url = `https://nominatim.openstreetmap.org/search?format=json&limit=1&q=${encodeURIComponent(
    query
  )}`;
  const res = await fetch(url, {
    headers: { Accept: 'application/json' },
  });
  if (!res.ok) {
    throw new Error('Geocoding service returned an error.');
  }
  const results = (await res.json()) as Array<{
    lat: string;
    lon: string;
    display_name: string;
  }>;
  if (!results.length) {
    throw new Error(`No matching location found for "${query}".`);
  }
  return {
    latitude: Number(results[0].lat),
    longitude: Number(results[0].lon),
    label: results[0].display_name,
  };
}

async function queryOverpassFacilities(
  lat: number,
  lon: number,
  type: FacilityType | 'all',
  radiusMeters: number
): Promise<Facility[]> {
  const filters: string[] = [];
  if (type === 'all' || type === 'hospital') {
    filters.push(`node["amenity"="hospital"](around:${radiusMeters},${lat},${lon});`);
    filters.push(`way["amenity"="hospital"](around:${radiusMeters},${lat},${lon});`);
    filters.push(`node["amenity"="clinic"](around:${radiusMeters},${lat},${lon});`);
  }
  if (type === 'all' || type === 'pharmacy') {
    filters.push(`node["amenity"="pharmacy"](around:${radiusMeters},${lat},${lon});`);
    filters.push(`way["amenity"="pharmacy"](around:${radiusMeters},${lat},${lon});`);
  }

  const overpassQuery = `[out:json][timeout:15];(${filters.join('')});out center 40;`;
  const res = await fetch('https://overpass-api.de/api/interpreter', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: `data=${encodeURIComponent(overpassQuery)}`,
  });

  if (!res.ok) {
    throw new Error('OpenStreetMap Overpass query failed.');
  }

  const data = (await res.json()) as {
    elements?: Array<{
      id: number;
      type: string;
      lat?: number;
      lon?: number;
      center?: { lat: number; lon: number };
      tags?: Record<string, string>;
    }>;
  };

  const elements = data.elements || [];
  const facilities: Facility[] = [];

  for (const el of elements) {
    const elLat = el.lat ?? el.center?.lat;
    const elLon = el.lon ?? el.center?.lon;
    const tags = el.tags || {};
    if (elLat === undefined || elLon === undefined || !tags.name) continue;

    const amenity = tags.amenity;
    const facilityType: FacilityType = amenity === 'pharmacy' ? 'pharmacy' : 'hospital';
    const addressParts = [
      tags['addr:housenumber'],
      tags['addr:street'],
      tags['addr:suburb'] || tags['addr:neighbourhood'],
      tags['addr:city'] || tags['addr:town'],
      tags['addr:postcode'],
    ].filter(Boolean);

    facilities.push({
      id: `osm-${el.type}-${el.id}`,
      name: tags.name,
      type: facilityType,
      address: addressParts.length ? addressParts.join(', ') : 'Address listed on OpenStreetMap',
      city: tags['addr:city'] || tags['addr:town'],
      pin_code: tags['addr:postcode'],
      latitude: elLat,
      longitude: elLon,
      distance_km: haversineKm(lat, lon, elLat, elLon),
      phone: tags.phone || tags['contact:phone'],
      website: tags.website || tags['contact:website'],
      emergency_available: tags.emergency === 'yes',
      open_24x7: tags.opening_hours === '24/7',
      source: 'openstreetmap',
    });
  }

  return facilities.sort((a, b) => (a.distance_km ?? 999) - (b.distance_km ?? 999));
}

export const discoveryService = {
  /**
   * Searches via FastAPI discovery endpoint first.
   * If backend discovery is unavailable, falls back to real OpenStreetMap
   * Nominatim + Overpass API results (never hardcoded mock facilities).
   */
  async searchFacilities(params: DiscoverySearchParams): Promise<DiscoverySearchResponse> {
    const qs = new URLSearchParams();
    if (params.query) qs.set('q', params.query);
    if (params.latitude !== undefined) qs.set('lat', String(params.latitude));
    if (params.longitude !== undefined) qs.set('lon', String(params.longitude));
    if (params.type && params.type !== 'all') qs.set('type', params.type);
    if (params.radiusKm) qs.set('radius_km', String(params.radiusKm));

    try {
      return await apiRequest<DiscoverySearchResponse>(`/discovery/facilities?${qs.toString()}`, {
        skipAuth: true,
        timeoutMs: 8000,
      });
    } catch {
      let centerLat = params.latitude;
      let centerLon = params.longitude;
      let label = 'Current location';

      if ((centerLat === undefined || centerLon === undefined) && params.query?.trim()) {
        const geocoded = await geocodeLocationOSM(params.query.trim());
        centerLat = geocoded.latitude;
        centerLon = geocoded.longitude;
        label = geocoded.label;
      }

      if (centerLat === undefined || centerLon === undefined) {
        throw new Error('Provide a city, area, PIN code, landmark, or allow location access.');
      }

      const radiusMeters = Math.min((params.radiusKm || 5) * 1000, 20000);
      const facilities = await queryOverpassFacilities(
        centerLat,
        centerLon,
        params.type || 'all',
        radiusMeters
      );

      return {
        center: { latitude: centerLat, longitude: centerLon, label },
        facilities,
        provider: 'openstreetmap',
      };
    }
  },
};
