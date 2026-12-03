import { useEffect, useState } from 'react';
import { CalendarCheck, FileText, Lock, ShieldCheck, Stethoscope, Users } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Textarea } from '@/components/ui/Input';
import { DataTable } from '@/components/ui/Table';
import { Badge } from '@/components/ui/Badge';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { GenericStatusBadge, TriageUrgencyBadge } from '@/components/common/StatusBadge';
import { useAuth } from '@/contexts/AuthContext';
import { useOfflineDraft } from '@/hooks/useOfflineDraft';
import { doctorService } from '@/services/portalService';
import { formatDateTime } from '@/lib/utils';
import type {
  Appointment,
  AuthorizedPatientRecord,
  ClinicalNote,
  StaffQueueEntry,
} from '@/types/api';

function useDoctorData() {
  const { isSandboxSession } = useAuth();
  const [schedule, setSchedule] = useState<Appointment[]>([]);
  const [queue, setQueue] = useState<StaffQueueEntry[]>([]);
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
      const [sched, q] = await Promise.all([
        doctorService.getSchedule(),
        doctorService.getQueue(),
      ]);
      setSchedule(sched);
      setQueue(q);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load doctor schedule.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  return { schedule, queue, loading, error, reload: load };
}

export function DoctorDashboardPage() {
  const { user } = useAuth();
  const { schedule, queue, loading, error, reload } = useDoctorData();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">
          Doctor Portal — {user?.full_name}
        </h1>
        <p className="text-sm text-slate-600">
          Manage your outpatient queue, consent-verified patient records, and clinical notes.
        </p>
      </div>

      {loading && <LoadingState label="Loading clinical dashboard..." />}
      {error && <ErrorState message={error} onRetry={() => void reload()} />}

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardContent className="flex items-center gap-3 p-5">
            <CalendarCheck className="h-8 w-8 text-teal-600" />
            <div>
              <p className="text-xs font-semibold uppercase text-slate-500">Scheduled Slots</p>
              <p className="text-2xl font-extrabold text-navy-900">{schedule.length}</p>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-center gap-3 p-5">
            <Users className="h-8 w-8 text-navy-800" />
            <div>
              <p className="text-xs font-semibold uppercase text-slate-500">Active Queue</p>
              <p className="text-2xl font-extrabold text-navy-900">{queue.length}</p>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-center gap-3 p-5">
            <Stethoscope className="h-8 w-8 text-teal-600" />
            <div>
              <p className="text-xs font-semibold uppercase text-slate-500">Department</p>
              <p className="text-lg font-bold text-navy-900">
                {user?.department || 'General Medicine'}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Live Patient Queue</CardTitle>
        </CardHeader>
        <CardContent>
          <DataTable
            rowKey={(r) => r.appointment_id}
            data={queue}
            emptyMessage="No patients checked into your queue right now."
            columns={[
              { key: 'token', header: 'Token', render: (r) => <strong>{r.queue_token}</strong> },
              { key: 'patient', header: 'Patient', render: (r) => r.patient_name },
              { key: 'time', header: 'Slot', render: (r) => formatDateTime(r.slot_time) },
              {
                key: 'urgency',
                header: 'Triage',
                render: (r) => (r.urgency ? <TriageUrgencyBadge urgency={r.urgency} /> : '—'),
              },
              {
                key: 'status',
                header: 'Status',
                render: (r) => <GenericStatusBadge status={r.check_in_status} />,
              },
            ]}
          />
        </CardContent>
      </Card>
    </div>
  );
}

export function DoctorSchedulePage() {
  const { schedule, loading, error, reload } = useDoctorData();
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-extrabold text-navy-900">Appointment Schedule</h1>
      {loading && <LoadingState />}
      {error && <ErrorState message={error} onRetry={() => void reload()} />}
      {!loading && !error && (
        <DataTable
          rowKey={(a) => a.id}
          data={schedule}
          emptyMessage="No appointments scheduled."
          columns={[
            { key: 'patient', header: 'Patient', render: (a) => a.patient_name || a.patient_id },
            { key: 'time', header: 'Time', render: (a) => formatDateTime(a.slot_time) },
            { key: 'reason', header: 'Reason', render: (a) => a.reason || 'Consultation' },
            { key: 'status', header: 'Status', render: (a) => <GenericStatusBadge status={a.status} /> },
          ]}
        />
      )}
    </div>
  );
}

export function DoctorQueuePage() {
  const { queue, loading, error, reload } = useDoctorData();
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-extrabold text-navy-900">Patient Queue</h1>
      {loading && <LoadingState />}
      {error && <ErrorState message={error} onRetry={() => void reload()} />}
      {!loading && !error && (
        <DataTable
          rowKey={(r) => r.appointment_id}
          data={queue}
          emptyMessage="Queue is currently empty."
          columns={[
            { key: 'token', header: 'Token', render: (r) => <strong>{r.queue_token}</strong> },
            { key: 'patient', header: 'Patient', render: (r) => r.patient_name },
            {
              key: 'urgency',
              header: 'Urgency',
              render: (r) => (r.urgency ? <TriageUrgencyBadge urgency={r.urgency} /> : '—'),
            },
            {
              key: 'reports',
              header: 'Reports',
              render: (r) => <GenericStatusBadge status={r.report_status} />,
            },
            {
              key: 'status',
              header: 'Check-In',
              render: (r) => <GenericStatusBadge status={r.check_in_status} />,
            },
          ]}
        />
      )}
    </div>
  );
}

export function DoctorAuthorizedRecordsPage() {
  const [patientId, setPatientId] = useState('');
  const [record, setRecord] = useState<AuthorizedPatientRecord | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFetch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!patientId.trim()) return;
    setLoading(true);
    setError(null);
    setRecord(null);
    try {
      const data = await doctorService.getAuthorizedPatientRecord(patientId.trim());
      setRecord(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Access denied or patient has not granted consent.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">Authorised Patient Records</h1>
        <p className="text-sm text-slate-600">
          Patient medical records and shared triages display only when backend access &amp; patient
          consent are confirmed.
        </p>
      </div>

      <form onSubmit={(e) => void handleFetch(e)} className="flex max-w-md gap-2">
        <Input
          value={patientId}
          onChange={(e) => setPatientId(e.target.value)}
          placeholder="Enter Patient ID from appointment..."
          aria-label="Patient ID"
        />
        <Button type="submit" variant="primary" isLoading={loading}>
          Load Records
        </Button>
      </form>

      {error && <ErrorState title="Permission / Backend Notice" message={error} />}

      {record && !record.consent_granted && (
        <div className="flex items-center gap-3 rounded-xl border border-amber-300 bg-status-amberBg p-5 text-sm text-amber-900">
          <Lock className="h-5 w-5 shrink-0 text-status-amber" />
          <span>
            Patient consent is required before medical records can be displayed.
          </span>
        </div>
      )}

      {record && record.consent_granted && (
        <div className="space-y-4">
          <Card>
            <CardHeader className="flex-row items-center justify-between">
              <div>
                <CardTitle>{record.patient_name}</CardTitle>
                <CardDescription>
                  Blood Group: {record.blood_group || 'Unknown'} • Gender: {record.gender || '—'}
                </CardDescription>
              </div>
              <Badge variant="green">
                <ShieldCheck className="h-3.5 w-3.5" /> Consent Verified
              </Badge>
            </CardHeader>
          </Card>

          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Shared Triage Reports</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {(record.triage_reports || []).length === 0 ? (
                  <p className="text-xs text-slate-500">No shared triage reports.</p>
                ) : (
                  record.triage_reports?.map((t) => (
                    <div key={t.id} className="rounded-lg border border-slate-200 p-3 space-y-1">
                      {t.urgency && <TriageUrgencyBadge urgency={t.urgency} />}
                      <p className="text-xs text-slate-700">{t.summary}</p>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Medical History &amp; Reports</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {(record.health_records || []).length === 0 ? (
                  <p className="text-xs text-slate-500">No historical records shared.</p>
                ) : (
                  record.health_records?.map((hr) => (
                    <div key={hr.id} className="rounded-lg border border-slate-200 p-3">
                      <p className="text-sm font-semibold text-navy-900">{hr.title}</p>
                      <p className="text-xs text-slate-600">{hr.summary}</p>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}

export function DoctorConsultationPage() {
  const { value: noteDraft, setValue: setNoteDraft, clearDraft } = useOfflineDraft(
    'medisense_clinical_note_draft',
    {
      appointment_id: '',
      patient_id: '',
      diagnosis: '',
      observations: '',
      prescription_summary: '',
      follow_up_date: '',
    }
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedNote, setSavedNote] = useState<ClinicalNote | null>(null);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteDraft.patient_id || !noteDraft.diagnosis) {
      setError('Patient ID and diagnosis are required.');
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const saved = await doctorService.saveClinicalNote(noteDraft);
      setSavedNote(saved);
      clearDraft();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save clinical note.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">Consultation &amp; Clinical Notes</h1>
        <p className="text-sm text-slate-600">
          Document diagnosis, clinical observations, prescriptions, and follow-up dates (auto-saved
          locally if offline).
        </p>
      </div>

      {error && <ErrorState message={error} />}
      {savedNote && (
        <div className="rounded-xl border border-emerald-200 bg-status-greenBg p-4 text-sm text-emerald-900">
          Clinical note saved to backend (ID: <span className="font-mono">{savedNote.id}</span>).
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <FileText className="h-5 w-5 text-teal-600" />
            New Consultation Note
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={(e) => void handleSave(e)} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Appointment ID *"
                value={noteDraft.appointment_id}
                onChange={(e) => setNoteDraft({ ...noteDraft, appointment_id: e.target.value })}
                required
              />
              <Input
                label="Patient ID *"
                value={noteDraft.patient_id}
                onChange={(e) => setNoteDraft({ ...noteDraft, patient_id: e.target.value })}
                required
              />
            </div>

            <Input
              label="Primary Diagnosis / Assessment *"
              value={noteDraft.diagnosis}
              onChange={(e) => setNoteDraft({ ...noteDraft, diagnosis: e.target.value })}
              required
            />

            <Textarea
              label="Clinical Observations"
              value={noteDraft.observations}
              onChange={(e) => setNoteDraft({ ...noteDraft, observations: e.target.value })}
            />

            <div className="grid gap-4 sm:grid-cols-2">
              <Textarea
                label="Prescription Summary"
                value={noteDraft.prescription_summary}
                onChange={(e) =>
                  setNoteDraft({ ...noteDraft, prescription_summary: e.target.value })
                }
              />
              <Input
                label="Follow-Up Date"
                type="date"
                value={noteDraft.follow_up_date}
                onChange={(e) => setNoteDraft({ ...noteDraft, follow_up_date: e.target.value })}
              />
            </div>

            <Button type="submit" variant="teal" isLoading={saving}>
              Save Clinical Note
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

export function DoctorFollowUpsPage() {
  const { schedule, loading, error, reload } = useDoctorData();
  const followUps = schedule.filter((s) => s.status === 'completed' || s.status === 'scheduled');

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-extrabold text-navy-900">Follow-Up Management</h1>
      {loading && <LoadingState />}
      {error && <ErrorState message={error} onRetry={() => void reload()} />}
      {!loading && !error && followUps.length === 0 && (
        <EmptyState
          title="No follow-ups pending"
          description="Patients scheduled for follow-up review will appear here."
        />
      )}
      {followUps.length > 0 && (
        <DataTable
          rowKey={(a) => a.id}
          data={followUps}
          columns={[
            { key: 'patient', header: 'Patient', render: (a) => a.patient_name || a.patient_id },
            { key: 'slot', header: 'Visit Date', render: (a) => formatDateTime(a.slot_time) },
            { key: 'dept', header: 'Department', render: (a) => a.department },
            { key: 'status', header: 'Status', render: (a) => <GenericStatusBadge status={a.status} /> },
          ]}
        />
      )}
    </div>
  );
}
