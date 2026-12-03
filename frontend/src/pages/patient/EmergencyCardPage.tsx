import { useEffect, useState } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { HeartHandshake, Printer, ShieldAlert } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { useAuth } from '@/contexts/AuthContext';
import { patientService } from '@/services/patientService';
import type { PatientProfile } from '@/types/api';

export function EmergencyCardPage() {
  const { user, isSandboxSession } = useAuth();
  const [profile, setProfile] = useState<PatientProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    if (isSandboxSession) {
      setProfile({
        user_id: user?.id || 'sandbox-patient',
        full_name: user?.full_name || 'Sandbox Patient',
        blood_group: 'Not synced (Sandbox)',
        allergies: [],
        chronic_conditions: [],
        current_medications: [],
        preferred_language: 'en',
      });
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      setProfile(await patientService.getProfile());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load emergency health card.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  const qrPayload = profile
    ? JSON.stringify({
        type: 'medisense_emergency_card',
        patient: profile.full_name,
        blood_group: profile.blood_group || 'Unknown',
        allergies: profile.allergies,
        ice_phone: profile.emergency_contact_phone || 'Unlisted',
      })
    : '';

  return (
    <div className="space-y-6">
      <div className="no-print flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Emergency Health Card</h1>
          <p className="text-sm text-slate-600">
            Critical allergies, blood group, and emergency contact details ready for responders.
          </p>
        </div>
        <Button variant="primary" onClick={() => window.print()}>
          <Printer className="h-4 w-4" />
          Print Emergency Card
        </Button>
      </div>

      {loading && <LoadingState label="Loading emergency card..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}

      {profile && (
        <Card className="print-only-card overflow-hidden border-2 border-red-200">
          <div className="flex items-center justify-between bg-status-red px-6 py-4 text-white">
            <div className="flex items-center gap-2.5">
              <ShieldAlert className="h-6 w-6" />
              <div>
                <h2 className="text-lg font-extrabold">MEDISENSE EMERGENCY CARD</h2>
                <p className="text-xs text-red-100">Critical Responder Summary</p>
              </div>
            </div>
            <div className="rounded-lg bg-white/15 px-3 py-1 text-right">
              <span className="block text-[10px] uppercase">Blood Group</span>
              <span className="text-lg font-extrabold">{profile.blood_group || 'Unset'}</span>
            </div>
          </div>

          <CardContent className="grid gap-6 p-6 md:grid-cols-12">
            <div className="space-y-4 md:col-span-8">
              <div>
                <span className="text-xs font-bold uppercase text-slate-500">Patient Name</span>
                <p className="text-lg font-bold text-navy-900">{profile.full_name}</p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                  <span className="text-xs font-bold uppercase text-status-red">Allergies</span>
                  <p className="mt-1 text-sm font-medium text-navy-900">
                    {profile.allergies.length > 0 ? profile.allergies.join(', ') : 'None recorded'}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                  <span className="text-xs font-bold uppercase text-navy-700">
                    Chronic Conditions
                  </span>
                  <p className="mt-1 text-sm font-medium text-navy-900">
                    {profile.chronic_conditions.length > 0
                      ? profile.chronic_conditions.join(', ')
                      : 'None recorded'}
                  </p>
                </div>
              </div>

              <div className="rounded-xl border border-teal-200 bg-teal-50/50 p-4">
                <div className="flex items-center gap-2 text-xs font-bold uppercase text-teal-800">
                  <HeartHandshake className="h-4 w-4" />
                  In Case of Emergency (ICE)
                </div>
                <p className="mt-1 text-sm font-bold text-navy-900">
                  {profile.emergency_contact_name || 'No ICE contact set'}{' '}
                  {profile.emergency_contact_relation ? `(${profile.emergency_contact_relation})` : ''}
                </p>
                <p className="text-sm text-slate-700">
                  {profile.emergency_contact_phone || 'Update in Profile & Settings'}
                </p>
              </div>
            </div>

            <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-slate-50 p-4 md:col-span-4">
              <QRCodeSVG value={qrPayload} size={150} level="M" fgColor="#0D213D" />
              <p className="mt-2 text-center text-xs text-slate-500">
                Responder Quick-Scan Summary
              </p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
