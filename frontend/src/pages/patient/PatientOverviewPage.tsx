import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  BellRing,
  Bot,
  Building2,
  CalendarCheck,
  CreditCard,
  FileBarChart2,
  HeartPulse,
  Pill,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { GenericStatusBadge, TriageUrgencyBadge } from '@/components/common/StatusBadge';
import { useAuth } from '@/contexts/AuthContext';
import { appointmentService } from '@/services/appointmentService';
import { triageService } from '@/services/triageService';
import { patientService } from '@/services/patientService';
import { formatDateTime } from '@/lib/utils';
import type { Appointment, ReminderItem, TriageResult } from '@/types/api';

export function PatientOverviewPage() {
  const { user, isSandboxSession } = useAuth();
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [triages, setTriages] = useState<TriageResult[]>([]);
  const [reminders, setReminders] = useState<ReminderItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadOverview = async () => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [appts, hist, rems] = await Promise.all([
        appointmentService.getMyAppointments().catch(() => []),
        triageService.getHistory().catch(() => []),
        patientService.getReminders().catch(() => []),
      ]);
      setAppointments(appts);
      setTriages(hist);
      setReminders(rems);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load patient overview.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadOverview();
  }, [isSandboxSession]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">
            Welcome, {user?.full_name || 'Patient'}
          </h1>
          <p className="text-sm text-slate-600">
            Your connected care workspace—triage, reports, appointments, and emergency card.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/patient/symptom-checker">
            <Button variant="teal">
              <HeartPulse className="h-4 w-4" />
              Check Symptoms
            </Button>
          </Link>
          <Link to="/patient/appointments">
            <Button variant="primary">
              <CalendarCheck className="h-4 w-4" />
              Book Appointment
            </Button>
          </Link>
        </div>
      </div>

      {loading && <LoadingState label="Syncing your care summary..." />}
      {error && <ErrorState message={error} onRetry={() => void loadOverview()} />}

      {/* Quick Action Modules */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          {
            to: '/patient/geeni',
            title: 'Geeni AI Assistant',
            sub: 'EN / HI / KN voice & chat',
            icon: Bot,
            accent: 'bg-teal-50 text-teal-700',
          },
          {
            to: '/patient/reports',
            title: 'Medical Reports',
            sub: 'OCR upload & AI summary',
            icon: FileBarChart2,
            accent: 'bg-navy-50 text-navy-800',
          },
          {
            to: '/patient/hospitals',
            title: 'Nearby Hospitals',
            sub: 'Live OpenStreetMap search',
            icon: Building2,
            accent: 'bg-teal-50 text-teal-700',
          },
          {
            to: '/patient/emergency-card',
            title: 'Emergency Health Card',
            sub: 'Allergies, blood group & ICE',
            icon: CreditCard,
            accent: 'bg-status-redBg text-status-red',
          },
        ].map((card) => {
          const Icon = card.icon;
          return (
            <Link key={card.to} to={card.to}>
              <Card className="clinical-card-hover h-full">
                <CardContent className="flex items-center gap-3.5 p-4">
                  <div className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${card.accent}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-navy-900">{card.title}</h3>
                    <p className="text-xs text-slate-500">{card.sub}</p>
                  </div>
                </CardContent>
              </Card>
            </Link>
          );
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Appointments Summary */}
        <Card>
          <CardHeader className="flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2 text-sm">
              <CalendarCheck className="h-4 w-4 text-teal-600" />
              Upcoming Appointments
            </CardTitle>
            <Link to="/patient/appointments" className="text-xs font-semibold text-teal-700 hover:underline">
              View all
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {appointments.length === 0 ? (
              <p className="text-sm text-slate-500">
                No appointments found from backend. Book a consultation when ready.
              </p>
            ) : (
              appointments.slice(0, 3).map((appt) => (
                <div key={appt.id} className="rounded-lg border border-slate-100 bg-slate-50 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-bold text-navy-900">{appt.doctor_name}</span>
                    <GenericStatusBadge status={appt.status} />
                  </div>
                  <p className="text-xs text-slate-600">
                    {appt.department} • {formatDateTime(appt.slot_time)}
                  </p>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {/* Recent Triage */}
        <Card>
          <CardHeader className="flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Activity className="h-4 w-4 text-teal-600" />
              Recent Triage Assessments
            </CardTitle>
            <Link to="/patient/triage" className="text-xs font-semibold text-teal-700 hover:underline">
              History
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {triages.length === 0 ? (
              <p className="text-sm text-slate-500">
                No backend triage screenings recorded yet.
              </p>
            ) : (
              triages.slice(0, 3).map((t) => (
                <div key={t.id} className="rounded-lg border border-slate-100 bg-slate-50 p-3 space-y-1.5">
                  {t.urgency && <TriageUrgencyBadge urgency={t.urgency} />}
                  <p className="text-xs text-slate-700 line-clamp-2">{t.summary || 'Assessment completed'}</p>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {/* Reminders */}
        <Card>
          <CardHeader className="flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2 text-sm">
              <BellRing className="h-4 w-4 text-teal-600" />
              Active Reminders
            </CardTitle>
            <Link to="/patient/reminders" className="text-xs font-semibold text-teal-700 hover:underline">
              Manage
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {reminders.length === 0 ? (
              <p className="text-sm text-slate-500">No active reminders loaded.</p>
            ) : (
              reminders.slice(0, 3).map((rem) => (
                <div key={rem.id} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 p-3">
                  <div>
                    <p className="text-sm font-semibold text-navy-900">{rem.title}</p>
                    <p className="text-xs text-slate-500">{formatDateTime(rem.due_at)}</p>
                  </div>
                  <Pill className="h-4 w-4 text-teal-600" />
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
