import {
  Activity,
  Bell,
  Bot,
  CreditCard,
  FileBarChart2,
  MapPin,
  QrCode,
  Shield,
} from 'lucide-react';
import { Card, CardContent } from '@/components/ui/Card';

const FEATURE_LIST = [
  {
    icon: Bot,
    title: 'Geeni Multilingual Voice & Chat',
    desc: 'Supports English, Hindi, and Kannada with microphone input, voice playback, suggested actions, and explicit fallback states.',
  },
  {
    icon: Activity,
    title: 'Backend-Powered Smart Triage',
    desc: 'Structured symptom duration, severity, and follow-up questionnaires scored into GREEN, YELLOW, or RED urgency.',
  },
  {
    icon: FileBarChart2,
    title: 'Medical Report OCR & AI Explanation',
    desc: 'Upload PDF, JPG, JPEG, or PNG files with upload progress, biomarker extraction, report comparison, and doctor-ready summaries.',
  },
  {
    icon: MapPin,
    title: 'Hospital & Pharmacy Discovery',
    desc: 'Leaflet + OpenStreetMap discovery by GPS or manual city/PIN/landmark search with distance and directions.',
  },
  {
    icon: QrCode,
    title: 'Separated Appointment & Payment QRs',
    desc: 'Check-in tokens remain distinct from sandbox payment receipts for clear reception and billing reconciliation.',
  },
  {
    icon: CreditCard,
    title: 'Emergency Health Card',
    desc: 'Printable and QR-ready summary of blood group, allergies, chronic conditions, and emergency contacts.',
  },
  {
    icon: Bell,
    title: 'Reminders & Offline Drafts',
    desc: 'Notification center for appointments and pharmacy orders plus offline local draft preservation.',
  },
  {
    icon: Shield,
    title: 'Admin Governance Without Record Exposure',
    desc: 'Admins manage facilities, staff accounts, feedback, analytics, and audit logs without unrestricted medical record access.',
  },
];

export function FeaturesPage() {
  return (
    <div className="section-shell py-14 space-y-10">
      <div className="max-w-2xl">
        <span className="text-xs font-bold uppercase tracking-widest text-teal-700">
          Platform Capabilities
        </span>
        <h1 className="mt-2 text-3xl font-extrabold text-navy-900 sm:text-4xl">
          Designed for Clinical Accuracy &amp; Everyday Usability
        </h1>
      </div>

      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        {FEATURE_LIST.map((f) => {
          const Icon = f.icon;
          return (
            <Card key={f.title} className="clinical-card-hover">
              <CardContent className="space-y-2.5 p-5">
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-navy-50 text-navy-800">
                  <Icon className="h-5 w-5" />
                </div>
                <h2 className="text-base font-bold text-navy-900">{f.title}</h2>
                <p className="text-sm text-slate-600">{f.desc}</p>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
