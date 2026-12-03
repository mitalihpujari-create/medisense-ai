import { useState } from 'react';
import {
  Building2,
  Compass,
  ExternalLink,
  MapPin,
  Navigation,
  Phone,
  Search,
  Store,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Modal } from '@/components/ui/Modal';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { LeafletFacilityMap } from '@/components/maps/LeafletFacilityMap';
import { discoveryService } from '@/services/discoveryService';
import type { Facility, FacilityType } from '@/types/api';

export function FacilityDiscoveryPage({
  defaultType = 'all',
}: {
  defaultType?: FacilityType | 'all';
}) {
  const [query, setQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState<FacilityType | 'all'>(defaultType);
  const [radiusKm, setRadiusKm] = useState(5);
  const [center, setCenter] = useState<{ latitude: number; longitude: number; label: string } | null>(
    null
  );
  const [facilities, setFacilities] = useState<Facility[]>([]);
  const [provider, setProvider] = useState<'backend' | 'openstreetmap' | null>(null);
  const [selected, setSelected] = useState<Facility | null>(null);
  const [detailModal, setDetailModal] = useState<Facility | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runSearch = async (params: { lat?: number; lon?: number; q?: string }) => {
    setLoading(true);
    setError(null);
    try {
      const res = await discoveryService.searchFacilities({
        query: params.q,
        latitude: params.lat,
        longitude: params.lon,
        type: typeFilter,
        radiusKm,
      });
      setCenter(res.center);
      setFacilities(res.facilities);
      setProvider(res.provider);
      setSelected(res.facilities[0] || null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to discover nearby facilities.');
      setFacilities([]);
    } finally {
      setLoading(false);
    }
  };

  const handleManualSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) {
      setError('Enter a city, area, PIN code, or landmark to search.');
      return;
    }
    void runSearch({ q: query.trim() });
  };

  const handleUseCurrentLocation = () => {
    if (!navigator.geolocation) {
      setError('Geolocation is not supported by your browser. Search manually instead.');
      return;
    }
    setLoading(true);
    setError(null);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        void runSearch({ lat: pos.coords.latitude, lon: pos.coords.longitude });
      },
      (geoErr) => {
        setLoading(false);
        setError(`Location access denied (${geoErr.message}). Use city/PIN search instead.`);
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const pageTitle =
    defaultType === 'hospital'
      ? 'Hospital Discovery'
      : defaultType === 'pharmacy'
      ? 'Medical Store & Pharmacy Discovery'
      : 'Healthcare Facility Discovery';

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">{pageTitle}</h1>
          <p className="text-sm text-slate-600">
            Search live hospitals and pharmacies by GPS or city, area, PIN code, or landmark.
          </p>
        </div>
        {provider && (
          <Badge variant="teal">
            Live Source: {provider === 'backend' ? 'MediSense Backend' : 'OpenStreetMap Live'}
          </Badge>
        )}
      </div>

      {/* Search Controls */}
      <Card>
        <CardContent className="p-4">
          <form onSubmit={(e) => void handleManualSearch(e)} className="grid gap-3 md:grid-cols-12">
            <div className="md:col-span-5">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="City, area, PIN code, or landmark (e.g., 560038)"
                  aria-label="Search city, area, PIN code, or landmark"
                  className="h-10 w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                />
              </div>
            </div>

            <div className="md:col-span-2">
              <select
                aria-label="Facility type"
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value as FacilityType | 'all')}
                className="h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm"
              >
                <option value="all">Hospitals &amp; Pharmacies</option>
                <option value="hospital">Hospitals Only</option>
                <option value="pharmacy">Pharmacies Only</option>
              </select>
            </div>

            <div className="md:col-span-2">
              <select
                aria-label="Search radius"
                value={radiusKm}
                onChange={(e) => setRadiusKm(Number(e.target.value))}
                className="h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm"
              >
                <option value={3}>Within 3 km</option>
                <option value={5}>Within 5 km</option>
                <option value={10}>Within 10 km</option>
                <option value={15}>Within 15 km</option>
              </select>
            </div>

            <div className="flex gap-2 md:col-span-3">
              <Button type="submit" variant="primary" className="flex-1" isLoading={loading}>
                Search
              </Button>
              <Button
                type="button"
                variant="teal"
                onClick={handleUseCurrentLocation}
                title="Use current GPS location"
                aria-label="Use current location"
              >
                <Compass className="h-4 w-4" />
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {error && <ErrorState title="Discovery Notice" message={error} />}
      {loading && <LoadingState label="Searching live healthcare facilities..." />}

      {!loading && !center && !error && (
        <EmptyState
          title="Search a location to discover real nearby facilities"
          description="Use your current GPS location or enter a city, area, PIN code, or landmark above."
          action={
            <Button variant="teal" onClick={handleUseCurrentLocation}>
              <Compass className="h-4 w-4" />
              Use Current Location
            </Button>
          }
        />
      )}

      {!loading && center && (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="space-y-3 lg:col-span-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              {facilities.length} real facilities near {center.label}
            </p>
            <div className="max-h-[480px] space-y-2.5 overflow-y-auto pr-1">
              {facilities.length === 0 ? (
                <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-600">
                  No hospitals or pharmacies returned within {radiusKm} km. Try expanding the radius.
                </div>
              ) : (
                facilities.map((fac) => (
                  <div
                    key={fac.id}
                    onClick={() => setSelected(fac)}
                    className={`cursor-pointer rounded-xl border p-4 transition-colors ${
                      selected?.id === fac.id
                        ? 'border-teal-600 bg-teal-50/40'
                        : 'border-slate-200 bg-white hover:bg-slate-50'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2">
                        {fac.type === 'hospital' ? (
                          <Building2 className="h-4 w-4 shrink-0 text-navy-800" />
                        ) : (
                          <Store className="h-4 w-4 shrink-0 text-teal-700" />
                        )}
                        <h3 className="text-sm font-bold text-navy-900">{fac.name}</h3>
                      </div>
                      {fac.distance_km !== undefined && (
                        <Badge variant="outline">{fac.distance_km} km</Badge>
                      )}
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{fac.address}</p>

                    <div className="mt-3 flex flex-wrap gap-2">
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={(e) => {
                          e.stopPropagation();
                          setDetailModal(fac);
                        }}
                      >
                        Details
                      </Button>
                      <a
                        href={`https://www.openstreetmap.org/directions?from=${center.latitude},${center.longitude}&to=${fac.latitude},${fac.longitude}`}
                        target="_blank"
                        rel="noreferrer"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <Button type="button" size="sm" variant="ghost">
                          <Navigation className="h-3.5 w-3.5" />
                          Directions
                        </Button>
                      </a>
                      {fac.phone && (
                        <a href={`tel:${fac.phone}`} onClick={(e) => e.stopPropagation()}>
                          <Button type="button" size="sm" variant="teal">
                            <Phone className="h-3.5 w-3.5" />
                            Call
                          </Button>
                        </a>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="lg:col-span-7">
            <LeafletFacilityMap
              center={center}
              facilities={facilities}
              selectedFacilityId={selected?.id}
              onSelectFacility={setSelected}
            />
          </div>
        </div>
      )}

      {/* Facility Detail Modal */}
      <Modal
        open={Boolean(detailModal)}
        onClose={() => setDetailModal(null)}
        title={detailModal?.name || ''}
        description={detailModal?.type.toUpperCase()}
      >
        {detailModal && (
          <div className="space-y-4 text-sm">
            <div className="flex items-start gap-2 text-slate-700">
              <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-teal-600" />
              <span>{detailModal.address}</span>
            </div>

            <div className="flex flex-wrap gap-2">
              {detailModal.emergency_available && <Badge variant="red">Emergency Care</Badge>}
              {detailModal.open_24x7 && <Badge variant="green">Open 24×7</Badge>}
              <Badge variant="navy">Source: {detailModal.source}</Badge>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-1.5">
              <p>
                <strong>Phone:</strong>{' '}
                {detailModal.phone ? (
                  <a href={`tel:${detailModal.phone}`} className="text-teal-700 underline">
                    {detailModal.phone}
                  </a>
                ) : (
                  <span className="text-slate-500">Not listed by provider</span>
                )}
              </p>
              {detailModal.website && (
                <p>
                  <strong>Website:</strong>{' '}
                  <a
                    href={detailModal.website}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-teal-700 underline"
                  >
                    Visit site <ExternalLink className="h-3 w-3" />
                  </a>
                </p>
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
