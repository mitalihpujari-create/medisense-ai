import { Building2, HeartPulse, Pill, Stethoscope } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/Card';

const SERVICES = [
  {
    icon: HeartPulse,
    title: 'Preliminary Triage & Symptom Guidance',
    desc: 'Rapid urgency stratification (GREEN, YELLOW, RED) to direct patients to self-care, outpatient clinics, or emergency departments.',
  },
  {
    icon: Stethoscope,
    title: 'Specialist Appointments & Tele/In-Clinic Care',
    desc: 'Department-based doctor discovery, real-time slot booking, and structured doctor-patient consultation notes.',
  },
  {
    icon: Building2,
    title: 'Hospital Reception & Queue Coordination',
    desc: 'QR-verified patient check-in, billing & report status tracking, and seamless AI-to-human receptionist handoff.',
  },
  {
    icon: Pill,
    title: 'Connected Pharmacy Fulfillment',
    desc: 'Prescription review, order confirmation, preparation tracking, and pickup or doorstep delivery status updates.',
  },
];

export function ServicesPage() {
  return (
    <div className="section-shell py-14 space-y-10">
      <div className="max-w-2xl">
        <span className="text-xs font-bold uppercase tracking-widest text-teal-700">
          Healthcare Services
        </span>
        <h1 className="mt-2 text-3xl font-extrabold text-navy-900 sm:text-4xl">
          Integrated Clinical &amp; Operational Services
        </h1>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {SERVICES.map((svc) => {
          const Icon = svc.icon;
          return (
            <Card key={svc.title}>
              <CardContent className="flex gap-4 p-6">
                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                  <Icon className="h-6 w-6" />
                </div>
                <div>
                  <h2 className="text-lg font-bold text-navy-900">{svc.title}</h2>
                  <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{svc.desc}</p>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
