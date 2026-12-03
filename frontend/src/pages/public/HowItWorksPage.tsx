import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/Button';

const WORKFLOW = [
  {
    step: '1',
    title: 'Authenticate with Role-Based JWT',
    desc: 'Patients, doctors, receptionists, pharmacy staff, and admins sign into isolated, backend-verified routes.',
  },
  {
    step: '2',
    title: 'Screen Symptoms or Analyze Lab Reports',
    desc: 'Complete a guided symptom assessment or upload diagnostic reports for OCR extraction and plain-language summaries.',
  },
  {
    step: '3',
    title: 'Locate Care & Book Confirmed Slots',
    desc: 'Find nearby hospitals on Leaflet maps, book a specialist, choose Pay at Hospital or Online Sandbox, and get an Appointment QR.',
  },
  {
    step: '4',
    title: 'Check In, Consult & Fulfill Prescriptions',
    desc: 'Receptionists check patients in, doctors review consented records and write clinical notes, and pharmacies track order delivery.',
  },
];

export function HowItWorksPage() {
  return (
    <div className="section-shell py-14 space-y-10">
      <div className="max-w-2xl">
        <span className="text-xs font-bold uppercase tracking-widest text-teal-700">
          How It Works
        </span>
        <h1 className="mt-2 text-3xl font-extrabold text-navy-900 sm:text-4xl">
          Four Connected Stages From Intake to Recovery
        </h1>
      </div>

      <div className="space-y-4">
        {WORKFLOW.map((item) => (
          <div
            key={item.step}
            className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 sm:flex-row sm:items-center"
          >
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-navy-800 text-lg font-extrabold text-teal-300">
              {item.step}
            </div>
            <div>
              <h2 className="text-lg font-bold text-navy-900">{item.title}</h2>
              <p className="mt-1 text-sm text-slate-600">{item.desc}</p>
            </div>
          </div>
        ))}
      </div>

      <Link to="/register">
        <Button variant="teal" size="lg">
          Start Your Care Journey
        </Button>
      </Link>
    </div>
  );
}
