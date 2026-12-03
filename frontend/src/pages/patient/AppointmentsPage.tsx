import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { CalendarCheck, CheckCircle2, CreditCard, FlaskConical } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Select } from '@/components/ui/Input';
import { Badge } from '@/components/ui/Badge';
import { QRCodeCard } from '@/components/common/QRCodeCard';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { GenericStatusBadge } from '@/components/common/StatusBadge';
import { useAuth } from '@/contexts/AuthContext';
import { appointmentService } from '@/services/appointmentService';
import { formatCurrencyINR, formatDateTime } from '@/lib/utils';
import type { Appointment, AppointmentSlot, DoctorSummary, PaymentMethod } from '@/types/api';

const DEPARTMENTS = [
  'General Medicine',
  'Cardiology',
  'Dermatology',
  'Orthopedics',
  'Pediatrics',
  'Pulmonology',
  'Neurology',
];

export function AppointmentsPage() {
  const { isSandboxSession } = useAuth();
  const [searchParams] = useSearchParams();
  const preselectedDoctor = searchParams.get('doctorId') || '';

  const [department, setDepartment] = useState('');
  const [doctors, setDoctors] = useState<DoctorSummary[]>([]);
  const [doctorId, setDoctorId] = useState(preselectedDoctor);
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [slots, setSlots] = useState<AppointmentSlot[]>([]);
  const [selectedSlot, setSelectedSlot] = useState<AppointmentSlot | null>(null);
  const [reason, setReason] = useState('');
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>('pay_at_hospital');

  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [activeBooking, setActiveBooking] = useState<Appointment | null>(null);
  const [sandboxPayInfo, setSandboxPayInfo] = useState<{
    appointmentId: string;
    paymentReference: string;
    qrPayload: string;
    amount: number;
  } | null>(null);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [docs, appts] = await Promise.all([
        appointmentService.getDoctors(department || undefined),
        appointmentService.getMyAppointments(),
      ]);
      setDoctors(docs);
      setAppointments(appts);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load doctors or appointments.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, [department, isSandboxSession]);

  useEffect(() => {
    if (!doctorId || !date || isSandboxSession) {
      setSlots([]);
      return;
    }
    appointmentService
      .getDoctorSlots(doctorId, date)
      .then(setSlots)
      .catch(() => setSlots([]));
  }, [doctorId, date, isSandboxSession]);

  const handleBook = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!doctorId || !selectedSlot) {
      setError('Select a doctor and an available slot.');
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const doc = doctors.find((d) => d.id === doctorId);
      const created = await appointmentService.createAppointment({
        doctor_id: doctorId,
        department: doc?.department || department || 'General Medicine',
        slot_id: selectedSlot.id,
        slot_time: selectedSlot.start_time,
        reason: reason.trim() || undefined,
        payment_method: paymentMethod,
      });
      setActiveBooking(created);
      setAppointments((prev) => [created, ...prev]);

      if (paymentMethod === 'online_sandbox') {
        const pay = await appointmentService.initiateSandboxPayment(created.id);
        setSandboxPayInfo({
          appointmentId: created.id,
          paymentReference: pay.payment_reference,
          qrPayload: pay.payment_qr_payload,
          amount: pay.amount,
        });
      } else {
        setSandboxPayInfo(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Appointment booking failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirmSandboxPayment = async () => {
    if (!sandboxPayInfo) return;
    setSubmitting(true);
    setError(null);
    try {
      const updated = await appointmentService.confirmSandboxPayment(
        sandboxPayInfo.appointmentId,
        sandboxPayInfo.paymentReference
      );
      setActiveBooking(updated);
      setAppointments((prev) => prev.map((a) => (a.id === updated.id ? updated : a)));
      setSandboxPayInfo(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sandbox payment confirmation failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">Appointments &amp; Payments</h1>
        <p className="text-sm text-slate-600">
          Select department, doctor, and slot. Appointment check-in QR and payment QR are strictly
          separated and confirmed by the backend.
        </p>
      </div>

      {error && <ErrorState message={error} onRetry={() => void loadData()} />}

      {/* Booking Form */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <CalendarCheck className="h-5 w-5 text-teal-600" />
            Book Consultation Slot
          </CardTitle>
          <CardDescription>Choose Pay at Hospital or Online Sandbox Payment</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={(e) => void handleBook(e)} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-3">
              <Select
                label="Department"
                value={department}
                onChange={(e) => {
                  setDepartment(e.target.value);
                  setDoctorId('');
                }}
              >
                <option value="">All Departments</option>
                {DEPARTMENTS.map((dept) => (
                  <option key={dept} value={dept}>
                    {dept}
                  </option>
                ))}
              </Select>

              <Select
                label="Doctor *"
                value={doctorId}
                onChange={(e) => setDoctorId(e.target.value)}
                required
              >
                <option value="">Select a doctor...</option>
                {doctors.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.full_name} — {d.department} ({formatCurrencyINR(d.consultation_fee)})
                  </option>
                ))}
              </Select>

              <Input
                label="Appointment Date *"
                type="date"
                value={date}
                min={new Date().toISOString().slice(0, 10)}
                onChange={(e) => setDate(e.target.value)}
                required
              />
            </div>

            {doctorId && (
              <div>
                <label className="mb-2 block text-sm font-medium text-navy-900">
                  Available Time Slots
                </label>
                {slots.length === 0 ? (
                  <p className="text-xs text-slate-500">
                    No open slots returned for this doctor/date from the backend.
                  </p>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {slots.map((slot) => (
                      <Button
                        key={slot.id}
                        type="button"
                        size="sm"
                        disabled={!slot.is_available}
                        variant={selectedSlot?.id === slot.id ? 'teal' : 'outline'}
                        onClick={() => setSelectedSlot(slot)}
                      >
                        {new Date(slot.start_time).toLocaleTimeString([], {
                          hour: '2-digit',
                          minute: '2-digit',
                        })}
                      </Button>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Reason for Visit (Optional)"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Persistent cough / lab report follow-up"
              />

              <Select
                label="Payment Method"
                value={paymentMethod}
                onChange={(e) => setPaymentMethod(e.target.value as PaymentMethod)}
              >
                <option value="pay_at_hospital">Pay at Hospital Reception</option>
                <option value="online_sandbox">Online Payment (Sandbox Test Flow)</option>
              </Select>
            </div>

            <Button type="submit" variant="primary" isLoading={submitting}>
              Confirm Booking
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Active Booking Confirmation + Separate QRs */}
      {activeBooking && (
        <Card className="border-2 border-teal-300">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-emerald-800">
              <CheckCircle2 className="h-5 w-5 text-status-green" />
              Booking Confirmed — {activeBooking.doctor_name}
            </CardTitle>
            <CardDescription>
              {activeBooking.department} • {formatDateTime(activeBooking.slot_time)}
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-6 md:grid-cols-2">
            <QRCodeCard
              kind="appointment"
              payload={activeBooking.appointment_qr_payload}
              referenceLabel={`Token: ${activeBooking.queue_token || activeBooking.id}`}
              statusLabel={`Status: ${activeBooking.status}`}
            />

            {sandboxPayInfo ? (
              <div className="space-y-3 rounded-xl border border-amber-200 bg-status-amberBg p-4">
                <div className="flex items-center gap-2 text-xs font-bold uppercase text-amber-900">
                  <FlaskConical className="h-4 w-4 text-status-amber" />
                  Online Sandbox Payment Flow
                </div>
                <QRCodeCard
                  kind="payment"
                  payload={sandboxPayInfo.qrPayload}
                  referenceLabel={`Ref: ${sandboxPayInfo.paymentReference}`}
                  statusLabel={`Amount: ${formatCurrencyINR(sandboxPayInfo.amount)}`}
                />
                <Button
                  variant="teal"
                  className="w-full"
                  isLoading={submitting}
                  onClick={() => void handleConfirmSandboxPayment()}
                >
                  <CreditCard className="h-4 w-4" />
                  Complete Sandbox Payment
                </Button>
              </div>
            ) : (
              <QRCodeCard
                kind="payment"
                payload={
                  activeBooking.payment_qr_payload ||
                  `PAY:${activeBooking.id}:${activeBooking.payment_status}`
                }
                referenceLabel={`Payment: ${activeBooking.payment_method.replace(/_/g, ' ')}`}
                statusLabel={`Payment Status: ${activeBooking.payment_status}`}
              />
            )}
          </CardContent>
        </Card>
      )}

      {/* Appointment History */}
      <div className="space-y-3">
        <h2 className="text-lg font-bold text-navy-900">Appointment History</h2>
        {loading && <LoadingState label="Loading appointments..." />}
        {!loading && appointments.length === 0 && (
          <EmptyState
            title="No appointments booked"
            description="Your confirmed appointments and check-in QRs will appear here."
          />
        )}
        <div className="grid gap-4 md:grid-cols-2">
          {appointments.map((appt) => (
            <Card key={appt.id}>
              <CardContent className="space-y-3 p-4">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-bold text-navy-900">{appt.doctor_name}</h3>
                    <p className="text-xs text-slate-600">
                      {appt.department} • {formatDateTime(appt.slot_time)}
                    </p>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <GenericStatusBadge status={appt.status} />
                    <Badge variant="outline">Pay: {appt.payment_status}</Badge>
                  </div>
                </div>
                <div className="flex items-center justify-between border-t border-slate-100 pt-2 text-xs text-slate-600">
                  <span>Fee: {formatCurrencyINR(appt.amount)}</span>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => setActiveBooking(appt)}
                  >
                    Show QRs
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}
