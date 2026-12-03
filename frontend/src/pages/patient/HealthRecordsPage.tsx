import { useEffect, useState } from 'react';
import { FolderHeart, ShieldCheck } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { useAuth } from '@/contexts/AuthContext';
import { patientService } from '@/services/patientService';
import { formatDateOnly } from '@/lib/utils';
import type { HealthRecord } from '@/types/api';

export function HealthRecordsPage() {
  const { isSandboxSession } = useAuth();
  const [records, setRecords] = useState<HealthRecord[]>([]);
  const [filter, setFilter] = useState<string>('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      setRecords(await patientService.getHealthRecords());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load health records.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  const filtered = filter === 'all' ? records : records.filter((r) => r.category === filter);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Health Records</h1>
          <p className="text-sm text-slate-600">
            Verified consultations, prescriptions, lab summaries, and discharge documents.
          </p>
        </div>
        <select
          aria-label="Filter records by category"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm"
        >
          <option value="all">All Categories</option>
          <option value="consultation">Consultations</option>
          <option value="lab">Lab Results</option>
          <option value="prescription">Prescriptions</option>
          <option value="vaccination">Vaccinations</option>
          <option value="discharge">Discharge</option>
        </select>
      </div>

      {loading && <LoadingState label="Loading your health records..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}

      {!loading && !error && filtered.length === 0 && (
        <EmptyState
          title="No health records available"
          description="Records created by your doctors or uploaded diagnostic reports will appear here once synced with the backend."
        />
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {filtered.map((rec) => (
          <Card key={rec.id}>
            <CardContent className="space-y-2.5 p-5">
              <div className="flex items-center justify-between">
                <Badge variant="navy">{rec.category}</Badge>
                <span className="text-xs text-slate-500">{formatDateOnly(rec.recorded_at)}</span>
              </div>
              <h3 className="flex items-center gap-2 font-bold text-navy-900">
                <FolderHeart className="h-4 w-4 text-teal-600" />
                {rec.title}
              </h3>
              <p className="text-sm text-slate-600">{rec.summary}</p>
              <div className="flex items-center justify-between pt-1 text-xs text-slate-500">
                <span>
                  {rec.provider_name || 'Clinician'} {rec.facility_name ? `• ${rec.facility_name}` : ''}
                </span>
                {rec.verified_by_clinician && (
                  <span className="inline-flex items-center gap-1 font-semibold text-emerald-700">
                    <ShieldCheck className="h-3.5 w-3.5" /> Verified
                  </span>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
