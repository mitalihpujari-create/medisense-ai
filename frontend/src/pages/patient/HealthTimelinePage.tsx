import { useEffect, useState } from 'react';
import { Clock } from 'lucide-react';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { TriageUrgencyBadge } from '@/components/common/StatusBadge';
import { Badge } from '@/components/ui/Badge';
import { useAuth } from '@/contexts/AuthContext';
import { patientService } from '@/services/patientService';
import { formatDateTime } from '@/lib/utils';
import type { TimelineEvent } from '@/types/api';

export function HealthTimelinePage() {
  const { isSandboxSession } = useAuth();
  const [events, setEvents] = useState<TimelineEvent[]>([]);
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
      setEvents(await patientService.getTimeline());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load health timeline.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">Health Timeline</h1>
        <p className="text-sm text-slate-600">
          Chronological care history across triage assessments, appointments, reports, and orders.
        </p>
      </div>

      {loading && <LoadingState label="Loading chronological timeline..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}

      {!loading && !error && events.length === 0 && (
        <EmptyState
          title="Timeline is empty"
          description="Your triage checks, lab uploads, appointments, and pharmacy deliveries will be plotted chronologically here."
        />
      )}

      <div className="relative space-y-4 border-l-2 border-teal-200 pl-6">
        {events.map((ev) => (
          <div key={ev.id} className="relative rounded-xl border border-slate-200 bg-white p-4 shadow-card">
            <span className="absolute -left-[33px] top-5 flex h-4 w-4 items-center justify-center rounded-full bg-teal-600 ring-4 ring-slate-50" />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Badge variant="navy">{ev.event_type.replace('_', ' ')}</Badge>
                {ev.urgency && <TriageUrgencyBadge urgency={ev.urgency} />}
              </div>
              <span className="inline-flex items-center gap-1 text-xs text-slate-500">
                <Clock className="h-3.5 w-3.5" />
                {formatDateTime(ev.timestamp)}
              </span>
            </div>
            <h3 className="mt-2 font-bold text-navy-900">{ev.title}</h3>
            <p className="mt-1 text-sm text-slate-600">{ev.description}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
