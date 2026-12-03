import { useEffect, useRef } from 'react';
import L from 'leaflet';
import type { Facility } from '@/types/api';

interface LeafletFacilityMapProps {
  center: { latitude: number; longitude: number; label: string };
  facilities: Facility[];
  selectedFacilityId?: string;
  onSelectFacility: (facility: Facility) => void;
}

export function LeafletFacilityMap({
  center,
  facilities,
  selectedFacilityId,
  onSelectFacility,
}: LeafletFacilityMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: [center.latitude, center.longitude],
      zoom: 13,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map);

    layerGroupRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    if (!map || !group) return;

    group.clearLayers();
    map.setView([center.latitude, center.longitude], 13);

    // Search center marker
    L.circleMarker([center.latitude, center.longitude], {
      radius: 8,
      color: '#0D213D',
      fillColor: '#14B8A6',
      fillOpacity: 0.9,
      weight: 2,
    })
      .bindPopup(`<strong>Search Location</strong><br/>${center.label}`)
      .addTo(group);

    const bounds = L.latLngBounds([[center.latitude, center.longitude]]);

    facilities.forEach((fac) => {
      const isSelected = fac.id === selectedFacilityId;
      const color = fac.type === 'hospital' ? '#0D213D' : '#0D9488';

      const marker = L.circleMarker([fac.latitude, fac.longitude], {
        radius: isSelected ? 10 : 7,
        color: '#FFFFFF',
        fillColor: color,
        fillOpacity: 0.95,
        weight: isSelected ? 3 : 2,
      })
        .bindPopup(
          `<strong>${fac.name}</strong><br/><span style="text-transform:capitalize">${fac.type}</span>${
            fac.distance_km !== undefined ? ` • ${fac.distance_km} km` : ''
          }<br/>${fac.address}`
        )
        .on('click', () => onSelectFacility(fac))
        .addTo(group);

      if (isSelected) {
        marker.openPopup();
      }
      bounds.extend([fac.latitude, fac.longitude]);
    });

    if (facilities.length > 0) {
      map.fitBounds(bounds, { padding: [36, 36], maxZoom: 15 });
    }
  }, [center, facilities, selectedFacilityId, onSelectFacility]);

  return (
    <div
      ref={containerRef}
      aria-label="Interactive facility discovery map"
      className="h-[360px] w-full overflow-hidden rounded-xl border border-slate-200 bg-slate-100 lg:h-[480px]"
    />
  );
}
