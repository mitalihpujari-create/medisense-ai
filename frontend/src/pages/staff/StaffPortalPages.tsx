import { useEffect, useState } from 'react';
import { Bot, ClipboardList, Search, UserCheck } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { DataTable } from '@/components/ui/Table';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { GenericStatusBadge, TriageUrgencyBadge } from '@/components/common/StatusBadge';
import { useAuth } from '@/contexts/AuthContext';
import { staffService } from '@/services/portalService';
import { formatDateTime } from '@/lib/utils';
import type { AIReceptionistHandoff, StaffQueueEntry } from '@/types/api';

export function StaffDashboardPage() {
  const { isSandboxSession } = useAuth();
  const [queue, setQueue] = useState<StaffQueueEntry[]>([]);
  const [handoffs, setHandoffs] = useState<AIReceptionistHandoff[]>([]);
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
      const [q, h] = await Promise.all([
        staffService.getQueue(),
        staffService.getAIHandoffs(),
      ]);
      setQueue(q);
      setHandoffs(h);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load reception dashboard.');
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
        <h1 className="text-2xl font-extrabold text-navy-900">Receptionist &amp; Staff Portal</h1>
        <p className="text-sm text-slate-600">
          Patient check-in, queue orchestration, billing/report tracking, and AI receptionist
          handoffs.
        </p>
      </div>

      {loading && <LoadingState label="Loading hospital operations..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardContent className="flex items-center gap-3 p-5">
            <UserCheck className="h-8 w-8 text-teal-600" />
            <div>
              <p className="text-xs font-semibold uppercase text-slate-500">Queue Entries</p>
              <p className="text-2xl font-extrabold text-navy-900">{queue.length}</p>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-center gap-3 p-5">
            <ClipboardList className="h-8 w-8 text-navy-800" />
            <div>
              <p className="text-xs font-semibold uppercase text-slate-500">Pending Check-Ins</p>
              <p className="text-2xl font-extrabold text-navy-900">
                {queue.filter((q) => q.check_in_status === 'scheduled').length}
              </p>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-center gap-3 p-5">
            <Bot className="h-8 w-8 text-status-amber" />
            <div>
              <p className="text-xs font-semibold uppercase text-slate-500">Open AI Handoffs</p>
              <p className="text-2xl font-extrabold text-navy-900">
                {handoffs.filter((h) => h.status === 'open').length}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export function StaffAppointmentsQueuePage({ mode }: { mode: 'search' | 'queue' | 'billing' }) {
  const { isSandboxSession } = useAuth();
  const [search, setSearch] = useState('');
  const [entries, setEntries] = useState<StaffQueueEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async (q?: string) => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      setEntries(await staffService.getQueue(q));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load queue records.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  const handleCheckIn = async (appointmentId: string) => {
    try {
      const updated = await staffService.checkInPatient(appointmentId);
      setEntries((prev) => prev.map((e) => (e.appointment_id === appointmentId ? updated : e)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Check-in failed.');
    }
  };

  const handleMarkPaid = async (appointmentId: string) => {
    try {
      const updated = await staffService.updateBillingStatus(appointmentId, 'paid');
      setEntries((prev) => prev.map((e) => (e.appointment_id === appointmentId ? updated : e)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Billing update failed.');
    }
  };

  const title =
    mode === 'search'
      ? 'Appointment Search'
      : mode === 'billing'
      ? 'Billing, Reports & Follow-Up Status'
      : 'Patient Check-In & Queue Management';

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-extrabold text-navy-900">{title}</h1>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void load(search);
          }}
          className="flex gap-2"
        >
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Patient name or token..."
              className="h-10 rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-sm"
            />
          </div>
          <Button type="submit" variant="primary">
            Search
          </Button>
        </form>
      </div>

      {loading && <LoadingState label="Loading patient queue..." />}
      {error && <ErrorState message={error} onRetry={() => void load(search)} />}

      {!loading && !error && (
        <DataTable
          rowKey={(r) => r.appointment_id}
          data={entries}
          emptyMessage="No matching appointments or queue entries."
          columns={[
            { key: 'token', header: 'Token', render: (r) => <strong>{r.queue_token}</strong> },
            { key: 'patient', header: 'Patient', render: (r) => r.patient_name },
            { key: 'doctor', header: 'Doctor', render: (r) => `${r.doctor_name} (${r.department})` },
            { key: 'slot', header: 'Slot', render: (r) => formatDateTime(r.slot_time) },
            {
              key: 'checkin',
              header: 'Check-In',
              render: (r) => <GenericStatusBadge status={r.check_in_status} />,
            },
            {
              key: 'billing',
              header: 'Billing',
              render: (r) => <GenericStatusBadge status={r.billing_status} />,
            },
            {
              key: 'report',
              header: 'Report',
              render: (r) => <GenericStatusBadge status={r.report_status} />,
            },
            {
              key: 'actions',
              header: 'Actions',
              render: (r) => (
                <div className="flex gap-1.5">
                  {r.check_in_status === 'scheduled' && (
                    <Button
                      size="sm"
                      variant="teal"
                      onClick={() => void handleCheckIn(r.appointment_id)}
                    >
                      Check In
                    </Button>
                  )}
                  {r.billing_status !== 'paid' && (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => void handleMarkPaid(r.appointment_id)}
                    >
                      Mark Paid
                    </Button>
                  )}
                </div>
              ),
            },
          ]}
        />
      )}
    </div>
  );
}

export function StaffAIHandoffPage() {
  const { isSandboxSession } = useAuth();
  const [handoffs, setHandoffs] = useState<AIReceptionistHandoff[]>([]);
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
      setHandoffs(await staffService.getAIHandoffs());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load AI handoff requests.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  const handleUpdate = async (id: string, status: AIReceptionistHandoff['status']) => {
    try {
      const updated = await staffService.updateHandoffStatus(id, status);
      setHandoffs((prev) => prev.map((h) => (h.id === id ? updated : h)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update handoff status.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">AI Receptionist Handoff</h1>
        <p className="text-sm text-slate-600">
          Review escalated Geeni / voice-kiosk conversations requiring human receptionist action.
        </p>
      </div>

      {loading && <LoadingState label="Loading AI receptionist handoffs..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {!loading && !error && handoffs.length === 0 && (
        <EmptyState
          title="No active AI handoffs"
          description="Escalations from Geeni AI or hospital reception kiosks will appear here."
        />
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {handoffs.map((h) => (
          <Card key={h.id}>
            <CardHeader className="flex-row items-center justify-between">
              <CardTitle className="text-base">{h.patient_name}</CardTitle>
              <TriageUrgencyBadge urgency={h.urgency} />
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-sm text-slate-700">{h.summary}</p>
              <p className="text-xs font-semibold text-teal-800">
                Requested: {h.requested_action}
              </p>
              <div className="flex items-center justify-between border-t border-slate-100 pt-3">
                <GenericStatusBadge status={h.status} />
                <div className="flex gap-2">
                  {h.status === 'open' && (
                    <Button size="sm" variant="primary" onClick={() => void handleUpdate(h.id, 'claimed')}>
                      Claim
                    </Button>
                  )}
                  {h.status !== 'resolved' && (
                    <Button size="sm" variant="teal" onClick={() => void handleUpdate(h.id, 'resolved')}>
                      Resolve
                    </Button>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
