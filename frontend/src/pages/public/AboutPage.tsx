import { ShieldCheck, Users, Cpu } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/Card';

export function AboutPage() {
  return (
    <div className="section-shell py-14 space-y-12">
      <div className="max-w-3xl space-y-4">
        <span className="text-xs font-bold uppercase tracking-widest text-teal-700">
          About MediSense AI
        </span>
        <h1 className="text-3xl font-extrabold text-navy-900 sm:text-4xl">
          Built by Team Nexora to Bridge Pre-Clinical Triage and Hospital Delivery
        </h1>
        <p className="text-base leading-relaxed text-slate-600">
          Healthcare journeys often fracture between symptom uncertainty, unread diagnostic PDFs,
          long reception queues, and disconnected pharmacies. MediSense AI unifies these steps
          into one secure, role-separated platform.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        {[
          {
            icon: ShieldCheck,
            title: 'Backend-Enforced Privacy & Consent',
            desc: 'Patient medical records and triage summaries are shared with doctors only upon explicit consent and verified JWT permissions.',
          },
          {
            icon: Cpu,
            title: 'Responsible Clinical AI',
            desc: 'Geeni AI and Smart Triage connect directly to backend models with clear urgency tiers and zero fabricated responses when offline.',
          },
          {
            icon: Users,
            title: 'Multi-Role Operational Clarity',
            desc: 'Dedicated portals empower patients, doctors, hospital receptionists, pharmacy teams, and platform administrators.',
          },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <Card key={item.title}>
              <CardContent className="space-y-3 p-6">
                <Icon className="h-6 w-6 text-teal-600" />
                <h2 className="text-lg font-bold text-navy-900">{item.title}</h2>
                <p className="text-sm text-slate-600">{item.desc}</p>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
