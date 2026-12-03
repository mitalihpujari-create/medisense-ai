import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarCheck, Stethoscope } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { useAuth } from '@/contexts/AuthContext';
import { appointmentService } from '@/services/appointmentService';
import { formatCurrencyINR } from '@/lib/utils';
import type { DoctorSummary } from '@/types/api';

export function DoctorConnectPage() {
  const { isSandboxSession } = useAuth();
  const [doctors, setDoctors] = useState<DoctorSummary[]>([]);
  const [department, setDepartment] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async (dept?: string) => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      setDoctors(await appointmentService.getDoctors(dept || undefined));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to fetch doctors.');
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
          <h1 className="text-2xl font-extrabold text-navy-900">Doctor Connect</h1>
          <p className="text-sm text-slate-600">
            Browse verified specialists by department and proceed to slot booking.
          </p>
        </div>
        <div className="flex gap-2">
          <input
            type="text"
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            placeholder="Filter by department..."
            className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm"
          />
          <Button variant="outline" onClick={() => void load(department)}>
            Filter
          </Button>
        </div>
      </div>

      {loading && <LoadingState label="Loading verified doctors..." />}
      {error && <ErrorState message={error} onRetry={() => void load(department)} />}

      {!loading && !error && doctors.length === 0 && (
        <EmptyState
          title="No doctors available"
          description="Doctors registered on the FastAPI backend will appear here for consultation booking."
        />
      )}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {doctors.map((doc) => (
          <Card key={doc.id} className="clinical-card-hover">
            <CardContent className="space-y-3 p-5">
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-navy-50 text-navy-800">
                    <Stethoscope className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="font-bold text-navy-900">{doc.full_name}</h3>
                    <p className="text-xs text-slate-500">{doc.specialization}</p>
                  </div>
                </div>
                <Badge variant="teal">{doc.department}</Badge>
              </div>
              <p className="text-xs text-slate-600">
                {doc.hospital_name || 'Connected Hospital'} • Fee:{' '}
                <strong>{formatCurrencyINR(doc.consultation_fee)}</strong>
              </p>
              <Link to={`/patient/appointments?doctorId=${encodeURIComponent(doc.id)}`}>
                <Button variant="primary" size="sm" className="w-full">
                  <CalendarCheck className="h-4 w-4" />
                  Book Slot
                </Button>
              </Link>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
