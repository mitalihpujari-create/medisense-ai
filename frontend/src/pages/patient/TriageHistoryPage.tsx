import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { HeartPulse, Share2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { TriageUrgencyBadge } from '@/components/common/StatusBadge';
import { useAuth } from '@/contexts/AuthContext';
import { triageService } from '@/services/triageService';
import { formatDateTime } from '@/lib/utils';
import type { TriageResult } from '@/types/api';

export function TriageHistoryPage() {
  const { isSandboxSession } = useAuth();
  const [history, setHistory] = useState<TriageResult[]>([]);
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
      setHistory(await triageService.getHistory());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load triage history.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Smart Triage History</h1>
          <p className="text-sm text-slate-600">
            Past backend-evaluated symptom screenings and doctor-sharing consent status.
          </p>
        </div>
        <Link to="/patient/symptom-checker">
          <Button variant="teal">
            <HeartPulse className="h-4 w-4" />
            New Symptom Check
          </Button>
        </Link>
      </div>

      {loading && <LoadingState label="Loading screening history..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}

      {!loading && !error && history.length === 0 && (
        <EmptyState
          title="No triage screenings recorded"
          description="Run the AI Symptom Checker to receive a backend urgency assessment."
          action={
            <Link to="/patient/symptom-checker">
              <Button variant="primary">Start Symptom Check</Button>
            </Link>
          }
        />
      )}

      <div className="space-y-4">
        {history.map((item) => (
          <Card key={item.id}>
            <CardContent className="space-y-3 p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                {item.urgency && <TriageUrgencyBadge urgency={item.urgency} />}
                <span className="text-xs text-slate-500">{formatDateTime(item.created_at)}</span>
              </div>
              <p className="text-sm text-navy-900">{item.summary || 'Triage screening complete'}</p>
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs text-slate-600">
                <span>
                  Department: <strong>{item.recommended_department || 'General'}</strong>
                </span>
                <span className="inline-flex items-center gap-1 font-semibold">
                  <Share2 className="h-3.5 w-3.5 text-teal-600" />
                  {item.shared_with_doctor ? 'Shared with doctor' : 'Private (not shared)'}
                </span>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
